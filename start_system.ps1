# Google Calendar + Zoom + Slack 自動連携システム PowerShell起動スクリプト
# Windows環境での文字エンコーディング問題を解決

# 文字エンコーディングをUTF-8に設定
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8

# Python環境変数を設定
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUTF8 = "1"

# Zoom API環境変数を設定（.envファイルから読み込み）
# $env:ZOOM_CLIENT_ID = "your_zoom_client_id"
# $env:ZOOM_CLIENT_SECRET = "your_zoom_client_secret"
# $env:ZOOM_ACCOUNT_ID = "your_zoom_account_id"
# $env:ZOOM_USER_ID = "me"

# Google Calendar環境変数を設定
# $env:GOOGLE_SERVICE_ACCOUNT_JSON = "service_account.json"
# $env:GOOGLE_CALENDAR_ID = "your_email@gmail.com"

# Slack環境変数を設定
# $env:SLACK_WEBHOOK_URL = "your_slack_webhook_url"

# システム環境変数を設定
$env:DATABASE_URL = "sqlite:///zoom_sync.db"
$env:POLL_INTERVAL_SECONDS = "60"
$env:PORT = "5000"

Write-Host "Google Calendar + Zoom + Slack 自動連携システムを起動しています..." -ForegroundColor Green
Write-Host ""

# メインアプリケーションを起動
python calendar_zoom_sync.py

