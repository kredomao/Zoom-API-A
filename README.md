# Google Calendar + Zoom + Slack 自動連携システム

Google カレンダーに予定が作成されたら自動で Zoom ミーティングを作成し、Slack にリマインダー通知を送るシステムです。

## 🚀 機能

- **自動 Zoom ミーティング作成**: Google カレンダーに新しい予定が作成されると、自動で Zoom ミーティングを作成
- **カレンダー情報更新**: 作成した Zoom の参加URL、Meeting ID、パスコードを Google カレンダーの該当イベントに自動追記
- **Slack リマインダー**: 会議開始 5 分前に Slack チャンネルにリマインダー通知を送信
- **ポーリング方式**: 1分ごとに Google カレンダーをチェックして新しいイベントを検出
- **重複処理防止**: SQLite データベースで処理済みイベントを管理

## ⚠️ 重要: セキュリティ

**このシステムは機密情報（APIキー、認証情報）を扱います。以下の点に注意してください：**

- `.env`ファイルや`service_account.json`を**絶対に**GitHubにコミットしない
- 既にGitHubに公開した認証情報は**即座に無効化**する必要があります
- 新しい認証情報を作成したら、すぐにローカルの設定ファイルを更新する
- リポジトリのクローン後は、必ず`.env`と`service_account.json`を自分で設定する

## 📋 前提条件

- Python 3.8 以上
- Google Cloud プロジェクト（Calendar API 有効化済み）
- Zoom Server-to-Server OAuth アプリ
- Slack ワークスペース（Incoming Webhook 作成権限）

## 🛠️ セットアップ手順

### 1. 依存関係のインストール

```bash
# 仮想環境を作成（推奨）
python -m venv venv

# 仮想環境をアクティベート
# Windows:
.\venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# 依存関係をインストール
pip install -r requirements.txt
```

### 2. Google Cloud 設定

#### 2.1 Google Cloud Console でプロジェクトを作成
1. [Google Cloud Console](https://console.cloud.google.com/) にアクセス
2. 新しいプロジェクトを作成（例: `zoom-calendar-integration`）

#### 2.2 Google Calendar API を有効化
1. 「APIとサービス」→「ライブラリ」
2. 「Google Calendar API」を検索して有効化

#### 2.3 サービスアカウントを作成
1. 「IAMと管理」→「サービスアカウント」
2. 「サービスアカウントを作成」
3. 名前: `zoom-scheduler-bot`
4. 役割: 「プロジェクト → 編集者」
5. 「キー」タブで「鍵を追加」→「新しい鍵を作成」→「JSON」形式でダウンロード
6. ダウンロードしたファイルを `service_account.json` としてプロジェクトルートに保存

#### 2.4 Google カレンダーをサービスアカウントと共有
1. [Google カレンダー](https://calendar.google.com/) にアクセス
2. 対象のカレンダー設定 →「特定のユーザーと共有」
3. サービスアカウントのメールアドレス（例: `zoom-scheduler-bot@project-id.iam.gserviceaccount.com`）を追加
4. 権限: 「予定の変更権限を付与」または「すべての予定の変更」

### 3. Zoom API 設定

#### 3.1 Server-to-Server OAuth アプリを作成
1. [Zoom Marketplace](https://marketplace.zoom.us/) にアクセス
2. 「Develop」→「Build App」
3. 「Server-to-Server OAuth」を選択
4. アプリ名: `Calendar Integration Bot`
5. 必要なスコープを選択:
   - `meeting:write:admin`
   - `user:read:admin`
6. アプリを作成後、以下の情報を取得:
   - Client ID
   - Client Secret
   - Account ID

### 4. Slack 設定

#### 4.1 Incoming Webhook を作成
1. [Slack API](https://api.slack.com/apps) にアクセス
2. 「Create New App」→「From scratch」
3. アプリ名: `Calendar Reminder Bot`
4. ワークスペースを選択
5. 「Incoming Webhooks」を有効化
6. 「Add New Webhook to Workspace」
7. 通知先チャンネルを選択
8. Webhook URL をコピー

### 5. 環境変数設定

`env_example.txt` を `.env` としてコピーし、実際の値を設定:

```bash
# Windows
copy env_example.txt .env

# macOS/Linux
cp env_example.txt .env
```

`.env` ファイルを編集:

```env
# Zoom API 設定
ZOOM_CLIENT_ID=your_actual_client_id
ZOOM_CLIENT_SECRET=your_actual_client_secret
ZOOM_ACCOUNT_ID=your_actual_account_id
ZOOM_USER_ID=me

# Google Calendar 設定
GOOGLE_SERVICE_ACCOUNT_JSON=service_account.json
GOOGLE_CALENDAR_ID=your_email@gmail.com

# Slack 設定
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/ACTUAL/WEBHOOK_URL

# システム設定
DATABASE_URL=sqlite:///zoom_sync.db
POLL_INTERVAL_SECONDS=60
PORT=5000
```

## 🚀 実行方法

### Windows環境での実行（推奨）

#### 方法1: バッチファイルを使用
```cmd
# ダブルクリックまたはコマンドプロンプトで実行
start_system.bat
```

#### 方法2: PowerShellスクリプトを使用
```powershell
# PowerShellで実行
.\start_system.ps1
```

#### 方法3: テスト実行
```cmd
# テスト用バッチファイル
test_system.bat
```

### 開発環境での実行

```bash
python calendar_zoom_sync.py
```

### 本番環境での実行（推奨）

```bash
# バックグラウンドで実行
nohup python calendar_zoom_sync.py > app.log 2>&1 &

# または systemd サービスとして設定
```

## 🔧 文字エンコーディング問題の解決

Windows環境で日本語文字が正しく表示されない場合は、以下の方法で解決できます：

### 自動解決（推奨）
- `start_system.bat` または `start_system.ps1` を使用
- これらのスクリプトは文字エンコーディングを自動設定

### 手動解決
```cmd
# コマンドプロンプト
chcp 65001
set PYTHONIOENCODING=utf-8
python calendar_zoom_sync.py
```

```powershell
# PowerShell
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$env:PYTHONIOENCODING = "utf-8"
python calendar_zoom_sync.py
```

## 📊 監視とデバッグ

### ヘルスチェック
```bash
curl http://localhost:5000/health
```

### 統計情報
```bash
curl http://localhost:5000/stats
```

### 処理済みイベント一覧
```bash
curl http://localhost:5000/events
```

### 手動でポーリング実行
```bash
curl -X POST http://localhost:5000/trigger
```

## 🧪 テスト方法

1. **Google カレンダーでテストイベントを作成**
   - 開始時刻: 現在時刻から 10 分後
   - 終了時刻: 開始時刻から 60 分後
   - タイトル: 「テスト会議」

2. **システムの動作確認**
   - 1分以内にログでイベント検出を確認
   - Zoom ミーティング作成を確認
   - Google カレンダーイベントに Zoom 情報が追記されることを確認
   - 5分後に Slack 通知が送信されることを確認

## 🔧 トラブルシューティング

### よくあるエラー

#### Google API エラー
- **403: User does not have permission**
  - カレンダーの共有設定を確認
  - サービスアカウントに編集権限が付与されているか確認

#### Zoom API エラー
- **401/403: Unauthorized**
  - Client ID、Client Secret、Account ID が正しいか確認
  - アプリのスコープ設定を確認

#### Slack 通知エラー
- **Webhook URL が無効**
  - Webhook URL が正しいか確認
  - Webhook が無効化されていないか確認

### ログの確認

```bash
# リアルタイムでログを確認
tail -f app.log

# エラーログのみを確認
grep ERROR app.log
```

## 📁 ファイル構成

```
project/
├── calendar_zoom_sync.py    # メインアプリケーション
├── service_account.json      # Google サービスアカウント認証情報（作成が必要）
├── requirements.txt          # Python 依存関係
├── env_example.txt          # 環境変数設定例
├── .env                     # 実際の環境変数（.env_example.txtをコピーして作成）
├── instance/zoom_sync.db   # SQLite データベース（自動生成）
├── start_system.bat        # Windows起動スクリプト
├── start_system.ps1         # Windows PowerShell起動スクリプト
├── test_system.bat          # テスト用バッチファイル
├── test_system.py           # テストスクリプト
├── setup_windows_service.bat  # Windows自動起動設定
├── README.md                # このファイル
└── README_WINDOWS_SERVICE.md  # Windows本番運用ガイド
```

## 🔄 改良案

- **Webhook 方式への移行**: Google Calendar Watch API を使用してリアルタイム通知
- **複数カレンダー対応**: 複数の Google カレンダーを監視
- **リッチな Slack 通知**: Block Kit を使用した美しい通知
- **エラー通知**: システムエラーを管理者に Slack で通知
- **監査ログ**: 詳細な操作ログとダッシュボード

## 📞 サポート

問題が発生した場合は、ログファイルを確認し、エラーメッセージを記録してください。

---

**注意**: このシステムは本番環境での使用を想定しています。適切なセキュリティ設定とバックアップを実施してください。