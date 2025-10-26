"""
Zoom API Server-to-Server OAuth - Flask マイクロサービス
トークン自動管理、エラーハンドリング、ログ出力付きの実用的なWebサービス
"""
import os
import time
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from flask import Flask, request, jsonify, render_template_string
from dotenv import load_dotenv
from zoom_meeting_creator import ZoomAPIClient

# 環境変数を読み込み
load_dotenv()

# Flask アプリ初期化
app = Flask(__name__)

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Zoom API クライアント（シングルトン）
zoom_client: Optional[ZoomAPIClient] = None


def get_zoom_client() -> ZoomAPIClient:
    """Zoom API クライアントを取得（シングルトン）"""
    global zoom_client
    if zoom_client is None:
        client_id = os.getenv("ZOOM_CLIENT_ID")
        client_secret = os.getenv("ZOOM_CLIENT_SECRET")
        account_id = os.getenv("ZOOM_ACCOUNT_ID")
        
        if not all([client_id, client_secret, account_id]):
            raise RuntimeError("Zoom認証情報が設定されていません")
        
        zoom_client = ZoomAPIClient(client_id, client_secret, account_id)
        logger.info("Zoom API クライアントを初期化しました")
    
    return zoom_client


# HTML テンプレート
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Zoom 会議作成サービス</title>
    <style>
        body { font-family: Arial, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; }
        .container { background: #f5f5f5; padding: 20px; border-radius: 8px; margin: 20px 0; }
        .form-group { margin: 15px 0; }
        label { display: block; margin-bottom: 5px; font-weight: bold; }
        input, textarea, select { width: 100%; padding: 8px; border: 1px solid #ddd; border-radius: 4px; }
        button { background: #007bff; color: white; padding: 10px 20px; border: none; border-radius: 4px; cursor: pointer; }
        button:hover { background: #0056b3; }
        .result { background: #d4edda; border: 1px solid #c3e6cb; padding: 15px; border-radius: 4px; margin: 10px 0; }
        .error { background: #f8d7da; border: 1px solid #f5c6cb; color: #721c24; }
        .meeting-info { background: #e2e3e5; padding: 15px; border-radius: 4px; margin: 10px 0; }
        .copy-btn { background: #28a745; font-size: 12px; padding: 5px 10px; margin-left: 10px; }
    </style>
</head>
<body>
    <h1>🎥 Zoom 会議作成サービス</h1>
    
    <div class="container">
        <h2>即時会議を作成</h2>
        <form id="instantForm">
            <div class="form-group">
                <label for="topic">会議のトピック:</label>
                <input type="text" id="topic" name="topic" value="API作成会議" required>
            </div>
            <div class="form-group">
                <label for="duration">会議時間（分）:</label>
                <input type="number" id="duration" name="duration" value="60" min="1" max="1440">
            </div>
            <div class="form-group">
                <label for="timezone">タイムゾーン:</label>
                <select id="timezone" name="timezone">
                    <option value="Asia/Tokyo">Asia/Tokyo (日本)</option>
                    <option value="UTC">UTC</option>
                    <option value="America/New_York">America/New_York (EST)</option>
                    <option value="Europe/London">Europe/London (GMT)</option>
                </select>
            </div>
            <button type="submit">即時会議を作成</button>
        </form>
    </div>
    
    <div class="container">
        <h2>スケジュール会議を作成</h2>
        <form id="scheduledForm">
            <div class="form-group">
                <label for="scheduled_topic">会議のトピック:</label>
                <input type="text" id="scheduled_topic" name="topic" value="スケジュール会議" required>
            </div>
            <div class="form-group">
                <label for="start_time">開始時刻:</label>
                <input type="datetime-local" id="start_time" name="start_time" required>
            </div>
            <div class="form-group">
                <label for="scheduled_duration">会議時間（分）:</label>
                <input type="number" id="scheduled_duration" name="duration" value="90" min="1" max="1440">
            </div>
            <div class="form-group">
                <label for="password">パスワード（オプション）:</label>
                <input type="text" id="password" name="password" placeholder="空欄で自動生成">
            </div>
            <button type="submit">スケジュール会議を作成</button>
        </form>
    </div>
    
    <div id="result"></div>
    
    <script>
        function copyToClipboard(text) {
            navigator.clipboard.writeText(text).then(() => {
                alert('クリップボードにコピーしました！');
            });
        }
        
        function showResult(data, isError = false) {
            const resultDiv = document.getElementById('result');
            if (isError) {
                resultDiv.innerHTML = `<div class="result error">エラー: ${data}</div>`;
            } else {
                resultDiv.innerHTML = `
                    <div class="result">
                        <h3>✅ 会議が作成されました！</h3>
                        <div class="meeting-info">
                            <p><strong>Meeting ID:</strong> ${data.meeting_id} 
                                <button class="copy-btn" onclick="copyToClipboard('${data.meeting_id}')">コピー</button>
                            </p>
                            <p><strong>パスワード:</strong> ${data.password} 
                                <button class="copy-btn" onclick="copyToClipboard('${data.password}')">コピー</button>
                            </p>
                            <p><strong>参加URL:</strong><br>
                                <textarea readonly style="width: 100%; height: 60px;">${data.join_url}</textarea>
                                <button class="copy-btn" onclick="copyToClipboard('${data.join_url}')">URLをコピー</button>
                            </p>
                        </div>
                    </div>
                `;
            }
        }
        
        document.getElementById('instantForm').addEventListener('submit', async (e) => {
            e.preventDefault();
            const formData = new FormData(e.target);
            const data = Object.fromEntries(formData);
            
            try {
                const response = await fetch('/api/create-meeting', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(data)
                });
                const result = await response.json();
                
                if (response.ok) {
                    showResult(result);
                } else {
                    showResult(result.error || '不明なエラーが発生しました', true);
                }
            } catch (error) {
                showResult('ネットワークエラー: ' + error.message, true);
            }
        });
        
        document.getElementById('scheduledForm').addEventListener('submit', async (e) => {
            e.preventDefault();
            const formData = new FormData(e.target);
            const data = Object.fromEntries(formData);
            
            // 日時をISO8601形式に変換
            const startTime = new Date(data.start_time);
            data.start_time = startTime.toISOString();
            
            try {
                const response = await fetch('/api/create-meeting', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(data)
                });
                const result = await response.json();
                
                if (response.ok) {
                    showResult(result);
                } else {
                    showResult(result.error || '不明なエラーが発生しました', true);
                }
            } catch (error) {
                showResult('ネットワークエラー: ' + error.message, true);
            }
        });
        
        // デフォルトの開始時刻を1時間後に設定
        const now = new Date();
        now.setHours(now.getHours() + 1);
        document.getElementById('start_time').value = now.toISOString().slice(0, 16);
    </script>
</body>
</html>
"""


@app.route('/')
def index():
    """メインページ"""
    return render_template_string(HTML_TEMPLATE)


@app.route('/api/create-meeting', methods=['POST'])
def create_meeting():
    """会議作成API"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "リクエストデータがありません"}), 400
        
        # パラメータを取得
        topic = data.get('topic', 'API作成会議')
        duration = int(data.get('duration', 60))
        timezone = data.get('timezone', 'Asia/Tokyo')
        start_time = data.get('start_time')  # ISO8601形式
        password = data.get('password')
        
        # Zoom クライアントを取得
        client = get_zoom_client()
        
        # 会議を作成
        meeting_data = client.create_meeting(
            topic=topic,
            duration_minutes=duration,
            timezone=timezone,
            start_time=start_time,
            password=password
        )
        
        # レスポンスを整形
        result = {
            "meeting_id": meeting_data.get('id'),
            "password": meeting_data.get('password'),
            "join_url": meeting_data.get('join_url'),
            "topic": meeting_data.get('topic'),
            "start_time": meeting_data.get('start_time'),
            "duration": meeting_data.get('duration')
        }
        
        logger.info(f"会議を作成しました: {result['meeting_id']} - {topic}")
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"会議作成エラー: {e}")
        return jsonify({"error": str(e)}), 500


@app.route('/api/meetings', methods=['GET'])
def list_meetings():
    """会議一覧取得API"""
    try:
        meeting_type = request.args.get('type', 'upcoming')
        page_size = int(request.args.get('page_size', 30))
        
        client = get_zoom_client()
        meetings_data = client.list_meetings(
            meeting_type=meeting_type,
            page_size=page_size
        )
        
        logger.info(f"会議一覧を取得しました: {len(meetings_data.get('meetings', []))}件")
        return jsonify(meetings_data)
        
    except Exception as e:
        logger.error(f"会議一覧取得エラー: {e}")
        return jsonify({"error": str(e)}), 500


@app.route('/api/meeting/<int:meeting_id>', methods=['GET'])
def get_meeting(meeting_id):
    """会議詳細取得API"""
    try:
        client = get_zoom_client()
        meeting_data = client.get_meeting_details(meeting_id)
        
        logger.info(f"会議詳細を取得しました: {meeting_id}")
        return jsonify(meeting_data)
        
    except Exception as e:
        logger.error(f"会議詳細取得エラー: {e}")
        return jsonify({"error": str(e)}), 500


@app.route('/api/meeting/<int:meeting_id>', methods=['DELETE'])
def delete_meeting(meeting_id):
    """会議削除API"""
    try:
        client = get_zoom_client()
        success = client.delete_meeting(meeting_id)
        
        if success:
            logger.info(f"会議を削除しました: {meeting_id}")
            return jsonify({"message": "会議を削除しました"})
        else:
            return jsonify({"error": "会議の削除に失敗しました"}), 500
            
    except Exception as e:
        logger.error(f"会議削除エラー: {e}")
        return jsonify({"error": str(e)}), 500


@app.route('/api/health', methods=['GET'])
def health_check():
    """ヘルスチェックAPI"""
    try:
        # Zoom API接続テスト
        client = get_zoom_client()
        client.get_access_token()  # トークン取得テスト
        
        return jsonify({
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "zoom_api": "connected"
        })
    except Exception as e:
        logger.error(f"ヘルスチェックエラー: {e}")
        return jsonify({
            "status": "unhealthy",
            "timestamp": datetime.utcnow().isoformat(),
            "error": str(e)
        }), 500


if __name__ == '__main__':
    # 環境変数チェック
    required_vars = ['ZOOM_CLIENT_ID', 'ZOOM_CLIENT_SECRET', 'ZOOM_ACCOUNT_ID']
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        logger.error(f"必要な環境変数が設定されていません: {missing_vars}")
        exit(1)
    
    logger.info("Zoom API Flask サービスを開始します...")
    logger.info("アクセス: http://localhost:5000")
    
    # 開発サーバーで実行
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=True
    )

