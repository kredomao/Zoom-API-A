@echo off
REM Windows タスクスケジューラーに設定して自動起動するスクリプト

echo ========================================
echo Google Calendar + Zoom + Slack 自動連携システム
echo Windows自動起動設定
echo ========================================
echo.

REM タスクスケジューラーに登録するタスクの作成
schtasks /create /tn "Calendar Zoom Sync" /tr "%CD%\start_system.bat" /sc onstart /rl highest /f

echo.
echo ========================================
echo 設定完了！
echo.
echo システムは以下で自動起動します：
echo - PC起動時に自動起動
echo - 常にバックグラウンドで動作
echo - PCが再起動しても自動的に再開
echo.
echo タスクの停止: schtasks /end /tn "Calendar Zoom Sync"
echo タスクの削除: schtasks /delete /tn "Calendar Zoom Sync" /f
echo ========================================
pause
