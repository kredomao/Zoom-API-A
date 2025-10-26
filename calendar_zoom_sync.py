# -*- coding: utf-8 -*-
"""
Google Calendar + Zoom + Slack 自動連携システム
- Google カレンダーに予定が作成されたら自動で Zoom ミーティングを作成
- Zoom の情報を Google カレンダーの該当イベントに追記
- 会議開始 5 分前に Slack にリマインダー通知を送る
"""
import os
import sys
import json
import base64
import time
from datetime import datetime, timedelta
from dateutil import parser as dtparse
from dateutil import tz
import pytz
import logging

# Windows環境での文字エンコーディング問題を解決
if sys.platform == "win32":
    import codecs
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except AttributeError:
        # Python 3.7以下対応
        sys.stdout = codecs.getwriter("utf-8")(sys.stdout.detach())
        sys.stderr = codecs.getwriter("utf-8")(sys.stderr.detach())

from flask import Flask, jsonify, request
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func
import requests
from apscheduler.schedulers.background import BackgroundScheduler
from dotenv import load_dotenv

# Google client
from google.oauth2 import service_account
from googleapiclient.discovery import build

load_dotenv()

# ---------------- Config (env vars) ----------------
ZOOM_CLIENT_ID = os.getenv("ZOOM_CLIENT_ID")
ZOOM_CLIENT_SECRET = os.getenv("ZOOM_CLIENT_SECRET")
ZOOM_ACCOUNT_ID = os.getenv("ZOOM_ACCOUNT_ID")
ZOOM_USER_ID = os.getenv("ZOOM_USER_ID", "me")

GOOGLE_SERVICE_ACCOUNT_JSON = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON", "service_account.json")
GOOGLE_CALENDAR_ID = os.getenv("GOOGLE_CALENDAR_ID", "").strip()
SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL")

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///zoom_sync.db")
POLL_INTERVAL_SECONDS = int(os.getenv("POLL_INTERVAL_SECONDS", "60"))

# 必須環境変数のチェック
required_vars = {
    "ZOOM_CLIENT_ID": ZOOM_CLIENT_ID,
    "ZOOM_CLIENT_SECRET": ZOOM_CLIENT_SECRET,
    "ZOOM_ACCOUNT_ID": ZOOM_ACCOUNT_ID,
    "GOOGLE_CALENDAR_ID": GOOGLE_CALENDAR_ID,
    "SLACK_WEBHOOK_URL": SLACK_WEBHOOK_URL
}

missing_vars = [var for var, value in required_vars.items() if not value]
if missing_vars:
    raise RuntimeError(f"以下の環境変数を設定してください: {', '.join(missing_vars)}")

# ---------------- Basic setup ----------------
app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = DATABASE_URL
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ---------------- DB models ----------------
class ProcessedEvent(db.Model):
    __tablename__ = "processed_events"
    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.String, unique=True, nullable=False)
    created_at = db.Column(db.DateTime, server_default=func.now())
    zoom_meeting_id = db.Column(db.String, nullable=True)
    zoom_password = db.Column(db.String, nullable=True)
    zoom_join_url = db.Column(db.String, nullable=True)
    start_time = db.Column(db.DateTime, nullable=True)  # stored as UTC naive
    title = db.Column(db.String, nullable=True)
    status = db.Column(db.String, default="processed")  # processed, failed, skipped

with app.app_context():
    db.create_all()

# ---------------- Zoom S2S token (cache) ----------------
ZOOM_OAUTH_TOKEN_URL = "https://zoom.us/oauth/token"
ZOOM_API_BASE = "https://api.zoom.us/v2"
_token_cache = {"access_token": None, "expires_at": 0}

def get_s2s_token():
    """Zoom Server-to-Server OAuth トークンを取得（キャッシュ機能付き）"""
    now = time.time()
    if _token_cache["access_token"] and _token_cache["expires_at"] - 30 > now:
        return _token_cache["access_token"]
    
    basic = base64.b64encode(f"{ZOOM_CLIENT_ID}:{ZOOM_CLIENT_SECRET}".encode()).decode()
    headers = {"Authorization": f"Basic {basic}"}
    data = {"grant_type": "account_credentials", "account_id": ZOOM_ACCOUNT_ID}
    
    try:
        r = requests.post(ZOOM_OAUTH_TOKEN_URL, data=data, headers=headers, timeout=10)
        logger.info("Zoom token request status: %s, response: %s", r.status_code, r.text[:200])
        r.raise_for_status()
        js = r.json()
        _token_cache["access_token"] = js["access_token"]
        _token_cache["expires_at"] = now + js.get("expires_in", 3600)
        logger.info("Zoom S2S トークンを取得しました, expires_in=%s", js.get("expires_in"))
        return _token_cache["access_token"]
    except Exception as e:
        logger.error(f"Zoom トークン取得エラー: {e}, response: {r.text if 'r' in locals() else 'N/A'}")
        raise

def create_zoom_meeting(topic: str, start_time_iso: str, duration_minutes: int = 60, timezone: str = "UTC"):
    """Zoom ミーティングを作成"""
    token = get_s2s_token()
    url = f"{ZOOM_API_BASE}/users/{ZOOM_USER_ID}/meetings"
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    
    payload = {
        "topic": topic,
        "type": 2,  # scheduled meeting
        "start_time": start_time_iso,
        "duration": duration_minutes,
        "timezone": timezone,
        "settings": {
            "join_before_host": False,
            "mute_upon_entry": True,
            "approval_type": 2,  # 登録不要
            "auto_recording": "none",
            "waiting_room": True
        }
    }
    
    try:
        r = requests.post(url, json=payload, headers=headers, timeout=10)
        r.raise_for_status()
        meeting_data = r.json()
        logger.info(f"Zoom ミーティングを作成しました: {meeting_data.get('id')} - {topic}")
        return meeting_data
    except Exception as e:
        logger.error(f"Zoom ミーティング作成エラー: {e}")
        raise

# ---------------- Google Calendar client ----------------
SCOPES = ["https://www.googleapis.com/auth/calendar"]

# タイムゾーン設定（ユーザーのタイムゾーンに合わせて変更してください）
# 日本の場合: 'Asia/Tokyo'
# GMT+11の場合: 'Pacific/Pohnpei' または 'Etc/GMT-11'
USER_TIMEZONE = pytz.timezone('Etc/GMT-11')  # GMT+11

try:
    credentials = service_account.Credentials.from_service_account_file(
        GOOGLE_SERVICE_ACCOUNT_JSON, scopes=SCOPES
    )
    calendar_service = build("calendar", "v3", credentials=credentials, cache_discovery=False)
    logger.info("Google Calendar API クライアントを初期化しました")
except Exception as e:
    logger.error(f"Google Calendar API 初期化エラー: {e}")
    raise

# ---------------- Slack notifier ----------------
def notify_slack_message(text: str):
    """Slack にメッセージを送信"""
    payload = {"text": text}
    try:
        r = requests.post(SLACK_WEBHOOK_URL, json=payload, timeout=10)
        r.raise_for_status()
        logger.info("Slack 通知を送信しました")
        return r
    except Exception as e:
        logger.error(f"Slack 通知エラー: {e}")
        raise

def schedule_slack_reminder(event_id: str, title: str, start_dt_user: datetime, join_url: str, password: str):
    """
    会議開始 5 分前に Slack リマインダーをスケジュール（ユーザータイムゾーン）
    """
    run_at = start_dt_user - timedelta(minutes=5)
    now_user = datetime.now(USER_TIMEZONE).replace(tzinfo=None)
    if run_at < now_user:
        logger.info("リマインダー時刻が既に過ぎているため、即座に Slack 通知を送信します: %s", event_id)
        send_slack_reminder(event_id, title, start_dt_user, join_url, password)
        return

    job_id = f"remind_{event_id}"
    scheduler.add_job(
        send_slack_reminder,
        "date",
        run_date=run_at,
        args=[event_id, title, start_dt_user, join_url, password],
        id=job_id,
        replace_existing=True
    )
    logger.info("Slack リマインダーをスケジュールしました: %s at %s %s", job_id, run_at.isoformat(), USER_TIMEZONE)

def send_slack_reminder(event_id: str, title: str, start_dt_user: datetime, join_url: str, password: str):
    """Slack リマインダーメッセージを送信（ユーザータイムゾーン）"""
    start_text = start_dt_user.strftime(f"%Y-%m-%d %H:%M {USER_TIMEZONE}")
    text = (
        f":bell: *リマインダー*: セミナー「{title}」が 5 分後に始まります\n"
        f"*開始*: {start_text}\n"
        f"*参加URL*: {join_url}\n"
        f"*パスコード*: `{password}`\n"
    )
    try:
        notify_slack_message(text)
        logger.info("Slack リマインダーを送信しました: %s", event_id)
    except Exception as e:
        logger.exception("Slack リマインダー送信エラー: %s", e)

# ---------------- Helper: parse Google event start -> User timezone datetime ----------------
def google_event_start_to_user_tz_dt(event):
    """Google カレンダーイベントの開始時刻をユーザータイムゾーン datetime に変換"""
    st = event.get("start", {})
    dt_str = st.get("dateTime") or st.get("date")
    if not dt_str:
        return None

    dt = dtparse.parse(dt_str)
    if dt.tzinfo is None:
        # タイムゾーン情報がない場合はユーザータイムゾーンと仮定
        dt = USER_TIMEZONE.localize(dt)

    return dt.astimezone(USER_TIMEZONE).replace(tzinfo=None)

# ---------------- Polling: find new events ----------------
def poll_calendar_for_new_events():
    """
    Google カレンダーをポーリングして新しいイベントを検出
    戦略:
      - 過去1日〜未来30日の範囲でイベントを取得
      - 各イベントについて、event.id が DB に存在しない場合のみ処理
      - start.dateTime があるイベントのみ処理（終日イベントは除外）
    """
    with app.app_context():
        try:
            now = datetime.utcnow()
            time_min = (now - timedelta(days=1)).isoformat() + "Z"
            time_max = (now + timedelta(days=30)).isoformat() + "Z"
            
            events_result = calendar_service.events().list(
                calendarId=GOOGLE_CALENDAR_ID,
                timeMin=time_min,
                timeMax=time_max,
                singleEvents=True,
                orderBy="startTime",
                maxResults=250
            ).execute()
            
            events = events_result.get("items", [])
            logger.info("カレンダーをポーリングしました: イベント数=%d", len(events))
            
            for ev in events:
                event_id = ev["id"]
                
                # 終日イベント（dateTime がない）はスキップ
                if "dateTime" not in ev.get("start", {}):
                    logger.info("終日イベントをスキップしました: %s", event_id)
                    continue
                
                # 既に処理済みのイベントはスキップ
                exists = ProcessedEvent.query.filter_by(event_id=event_id).first()
                if exists:
                    continue
                
                # 開始時刻を取得
                start_dt = google_event_start_to_user_tz_dt(ev)
                if start_dt is None:
                    logger.warning("開始時刻を取得できませんでした: %s", event_id)
                    continue
                
                # 過去のイベント（10分以上前）はスキップ
                now_user_tz = datetime.now(USER_TIMEZONE).replace(tzinfo=None)
                logger.info("Checking event: start_dt=%s, now_user_tz=%s, diff=%s minutes", start_dt.isoformat(), now_user_tz.isoformat(), (start_dt - now_user_tz).total_seconds() / 60)
                if start_dt < now_user_tz - timedelta(minutes=10):
                    logger.info("過去のイベントをスキップしました: %s start=%s", event_id, start_dt.isoformat())
                    pe = ProcessedEvent(event_id=event_id, start_time=start_dt, status="skipped")
                    db.session.add(pe)
                    db.session.commit()
                    continue

                # 新しいイベントを処理
                try:
                    title = ev.get("summary", "セミナー")
                    
                    # 会議時間を計算（デフォルト60分）
                    duration_minutes = 60
                    if "end" in ev and "dateTime" in ev["end"]:
                        end_dt = dtparse.parse(ev["end"]["dateTime"])
                        if end_dt.tzinfo is None:
                            end_dt = USER_TIMEZONE.localize(end_dt)
                        end_dt_user = end_dt.astimezone(USER_TIMEZONE).replace(tzinfo=None)
                        dur = (end_dt_user - start_dt).total_seconds() / 60.0
                        duration_minutes = max(30, int(dur))

                    # Zoom 用の開始時刻（ISO8601 UTC形式）
                    start_iso = start_dt.replace(tzinfo=USER_TIMEZONE).strftime("%Y-%m-%dT%H:%M:%SZ")
                    
                    # DB レコードを先に作成（重複処理を防ぐ）
                    pe = ProcessedEvent(event_id=event_id, start_time=start_dt, title=title)
                    db.session.add(pe)
                    db.session.commit()

                    # Zoom ミーティングを作成
                    meeting = create_zoom_meeting(title, start_iso, duration_minutes, "UTC")
                    zoom_id = str(meeting.get("id") or meeting.get("uuid"))
                    zoom_pw = meeting.get("password")
                    zoom_join = meeting.get("join_url")

                    # DB を更新
                    pe.zoom_meeting_id = zoom_id
                    pe.zoom_password = zoom_pw
                    pe.zoom_join_url = zoom_join
                    db.session.commit()

                    # Google カレンダーイベントを更新（Zoom 情報を追加）
                    desc = ev.get("description", "")
                    add_text = f"\n\n---\n🎥 Zoom ミーティング情報\n- 参加URL: {zoom_join}\n- Meeting ID: {zoom_id}\n- パスコード: {zoom_pw}\n"
                    new_desc = desc + add_text
                    updated_event = {
                        "description": new_desc,
                        "location": zoom_join
                    }
                    calendar_service.events().patch(
                        calendarId=GOOGLE_CALENDAR_ID, 
                        eventId=event_id, 
                        body=updated_event
                    ).execute()
                    logger.info("Google カレンダーイベントを更新しました: %s", event_id)

                    # Slack リマインダーをスケジュール（5分前）
                    schedule_slack_reminder(event_id, title, start_dt, zoom_join, zoom_pw)

                except Exception as e:
                    logger.exception("イベント処理エラー: %s - %s", ev.get("id"), e)
                    # 失敗した場合も DB エントリを作成（無限リトライを防ぐ）
                    if not ProcessedEvent.query.filter_by(event_id=event_id).first():
                        pe = ProcessedEvent(event_id=event_id, start_time=start_dt, status="failed")
                        db.session.add(pe)
                        db.session.commit()
                        
        except Exception as e:
            logger.exception("カレンダーポーリングエラー: %s", e)

# ---------------- APScheduler ----------------
scheduler = BackgroundScheduler()
scheduler.start()
scheduler.add_job(
    poll_calendar_for_new_events, 
    "interval", 
    seconds=POLL_INTERVAL_SECONDS, 
    id="poll_calendar", 
    replace_existing=True
)
logger.info("スケジューラーを開始しました: ポーリング間隔=%s秒", POLL_INTERVAL_SECONDS)

# ---------------- HTTP endpoints ----------------
@app.route("/health", methods=["GET"])
def health():
    """ヘルスチェック"""
    return jsonify({
        "status": "ok", 
        "time": datetime.utcnow().isoformat(),
        "poll_interval": POLL_INTERVAL_SECONDS
    })

@app.route("/trigger", methods=["POST"])
def trigger():
    """手動でポーリングを実行"""
    scheduler.add_job(
        poll_calendar_for_new_events, 
        id=f"manual_poll_{time.time()}", 
        replace_existing=False
    )
    return jsonify({"triggered": True, "time": datetime.utcnow().isoformat()})

@app.route("/events", methods=["GET"])
def list_processed_events():
    """処理済みイベント一覧を取得"""
    with app.app_context():
        events = ProcessedEvent.query.order_by(ProcessedEvent.created_at.desc()).limit(50).all()
        return jsonify([{
            "event_id": e.event_id,
            "title": e.title,
            "start_time": e.start_time.isoformat() if e.start_time else None,
            "zoom_meeting_id": e.zoom_meeting_id,
            "zoom_password": e.zoom_password,
            "zoom_join_url": e.zoom_join_url,
            "status": e.status,
            "created_at": e.created_at.isoformat()
        } for e in events])

@app.route("/stats", methods=["GET"])
def stats():
    """統計情報を取得"""
    with app.app_context():
        total = ProcessedEvent.query.count()
        processed = ProcessedEvent.query.filter_by(status="processed").count()
        failed = ProcessedEvent.query.filter_by(status="failed").count()
        skipped = ProcessedEvent.query.filter_by(status="skipped").count()
        
        return jsonify({
            "total_events": total,
            "processed": processed,
            "failed": failed,
            "skipped": skipped,
            "success_rate": round(processed / total * 100, 2) if total > 0 else 0
        })

# ---------------- run ----------------
if __name__ == "__main__":
    logger.info("Google Calendar + Zoom + Slack 自動連携システムを開始します...")
    logger.info("アクセス: http://localhost:5000")
    logger.info("ヘルスチェック: http://localhost:5000/health")
    logger.info("統計情報: http://localhost:5000/stats")
    
    app.run(port=int(os.getenv("PORT", 5000)), debug=False)
