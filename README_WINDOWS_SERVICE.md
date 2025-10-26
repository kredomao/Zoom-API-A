# Windows環境での本番運用設定

## 🚀 自動起動設定

### 方法1: Windows タスクスケジューラー（推奨）

**手順：**
1. `setup_windows_service.bat`をダブルクリックで実行
2. 管理者権限が必要な場合、右クリック→「管理者として実行」

**動作：**
- PC起動時に自動的にシステムが起動
- バックグラウンドで常に動作
- PC再起動後も自動的に再開

**管理コマンド：**
```powershell
# タスクの確認
schtasks /query /tn "Calendar Zoom Sync"

# タスクの手動実行
schtasks /run /tn "Calendar Zoom Sync"

# タスクの停止
schtasks /end /tn "Calendar Zoom Sync"

# タスクの削除
schtasks /delete /tn "Calendar Zoom Sync" /f
```

---

### 方法2: 手動で常時起動（開発・テスト用）

**方法A: バックグラウンド実行**
```powershell
# PowerShellで実行
Start-Process python -ArgumentList "calendar_zoom_sync.py" -WindowStyle Hidden
```

**方法B: スタートアップフォルダに追加**
1. Windowsキー + R → `shell:startup` を入力
2. `start_system.bat`のショートカットを作成してフォルダに配置

---

### 方法3: systemd（Linux環境の場合）

`/etc/systemd/system/zoom-sync.service`を作成：

```ini
[Unit]
Description=Google Calendar Zoom Sync Service
After=network.target

[Service]
Type=simple
User=your_username
WorkingDirectory=/path/to/project
ExecStart=/usr/bin/python3 calendar_zoom_sync.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

設定後：
```bash
sudo systemctl enable zoom-sync
sudo systemctl start zoom-sync
```

---

## 📊 運用監視

### ヘルスチェック
```bash
curl http://localhost:5000/health
```

### 統計情報の確認
```bash
curl http://localhost:5000/stats
```

### ログの確認（Windows）
```powershell
# イベントビューアーで確認
# または、ログファイルを確認（設定している場合）
```

---

## 🔧 トラブルシューティング

### システムが停止する
1. タスクスケジューラーでプロセスを確認
2. Pythonプロセスが実行中か確認
3. 必要に応じて手動再起動

```powershell
# Pythonプロセスの確認
tasklist | findstr python

# 強制終了
taskkill /f /im python.exe

# 再起動
schtasks /run /tn "Calendar Zoom Sync"
```

---

## ⚠️ 注意事項

1. **PCを常時起動**しておく必要があります
2. **電源管理**を「スリープしない」に設定推奨
3. **ログファイル**のサイズ管理（設定推奨）
4. **セキュリティ**: 機密情報（認証情報）は安全に保管

---

## 🎯 次のステップ

1. **Windows タスクスケジューラー**で自動起動設定
2. PC再起動して自動起動を確認
3. テストイベント作成して動作確認
4. 24時間監視して安定性を確認
