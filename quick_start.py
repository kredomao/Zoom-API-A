"""
クイックスタート - 最小限のコードでZoom会議を作成

環境変数を設定してから実行してください:
  Windows (PowerShell):
    $env:ZOOM_ACCOUNT_ID="your_account_id"
    $env:ZOOM_CLIENT_ID="your_client_id"
    $env:ZOOM_CLIENT_SECRET="your_client_secret"
    
  macOS/Linux:
    export ZOOM_ACCOUNT_ID="your_account_id"
    export ZOOM_CLIENT_ID="your_client_id"
    export ZOOM_CLIENT_SECRET="your_client_secret"
"""
import os
import sys
from zoom_meeting_creator import ZoomAPIClient

# Windowsでの文字エンコーディング問題を解決
if sys.platform == "win32":
    import codecs
    sys.stdout = codecs.getwriter("utf-8")(sys.stdout.detach())
    sys.stderr = codecs.getwriter("utf-8")(sys.stderr.detach())


def quick_create_meeting():
    """最短コードで会議を作成"""
    
    # 認証情報（環境変数から取得）
    ACCOUNT_ID = os.getenv("ZOOM_ACCOUNT_ID")
    CLIENT_ID = os.getenv("ZOOM_CLIENT_ID")
    CLIENT_SECRET = os.getenv("ZOOM_CLIENT_SECRET")
    
    if not ACCOUNT_ID or not CLIENT_ID or not CLIENT_SECRET:
        print("エラー: 環境変数が設定されていません")
        print("以下の環境変数を設定してください:")
        print("  - ZOOM_ACCOUNT_ID")
        print("  - ZOOM_CLIENT_ID")
        print("  - ZOOM_CLIENT_SECRET")
        return
    
    print("認証情報を確認中...")
    print(f"Account ID: {ACCOUNT_ID[:10]}...")
    print(f"Client ID: {CLIENT_ID[:10]}...")
    print(f"Client Secret: {CLIENT_SECRET[:10]}...")
    
    # クライアント作成
    client = ZoomAPIClient(CLIENT_ID, CLIENT_SECRET, ACCOUNT_ID)
    
    # 会議作成（最小限のパラメータ）
    meeting = client.create_meeting(
        topic="テスト会議",
        duration_minutes=60
    )
    
    # 重要な情報を表示
    print("\n" + "="*60)
    print("会議が作成されました！")
    print("="*60)
    print(f"\nMeeting ID: {meeting['id']}")
    print(f"パスワード: {meeting['password']}")
    print(f"参加URL:\n   {meeting['join_url']}")
    print("\n" + "="*60)
    
    return meeting


if __name__ == "__main__":
    try:
        quick_create_meeting()
    except Exception as e:
        print(f"\nエラーが発生しました: {e}")
        print("\nヒント:")
        print("  1. 環境変数が正しく設定されているか確認してください")
        print("  2. Zoom Marketplaceでアプリが Activated されているか確認してください")
        print("  3. 必要なスコープ (meeting:write:admin) が付与されているか確認してください")

