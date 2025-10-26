@echo off
REM Google Calendar + Zoom + Slack 自動連携システム 起動スクリプト
REM Windows環境での文字エンコーディング問題を解決

REM 文字エンコーディングをUTF-8に設定
chcp 65001 > nul

REM Python環境変数を設定
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1

REM Zoom API環境変数を設定（.envファイルから読み込み）
REM ZOOM_CLIENT_ID=your_zoom_client_id
REM ZOOM_CLIENT_SECRET=your_zoom_client_secret
REM ZOOM_ACCOUNT_ID=your_zoom_account_id
REM ZOOM_USER_ID=me

REM Google Calendar環境変数を設定
REM GOOGLE_SERVICE_ACCOUNT_JSON=service_account.json
REM GOOGLE_CALENDAR_ID=your_email@gmail.com

REM Slack環境変数を設定
REM SLACK_WEBHOOK_URL=your_slack_webhook_url

REM システム環境変数を設定
set DATABASE_URL=sqlite:///zoom_sync.db
set POLL_INTERVAL_SECONDS=60
set PORT=5000

echo Google Calendar + Zoom + Slack 自動連携システムを起動しています...
echo.

REM メインアプリケーションを起動
python calendar_zoom_sync.py

pause
