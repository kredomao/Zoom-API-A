"""
Zoom API Server-to-Server OAuth を使用した会議作成ツール
"""
import os
import base64
import time
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import requests


ZOOM_OAUTH_TOKEN_URL = "https://zoom.us/oauth/token"
ZOOM_API_BASE = "https://api.zoom.us/v2"


class ZoomAPIClient:
    """Zoom API クライアント（Server-to-Server OAuth）"""
    
    def __init__(self, client_id: str, client_secret: str, account_id: str):
        self.client_id = client_id
        self.client_secret = client_secret
        self.account_id = account_id
        self.access_token: Optional[str] = None
        self.token_expires_at: float = 0
    
    def get_access_token(self) -> str:
        """
        アクセストークンを取得（キャッシュ機能付き）
        トークンが期限切れの場合のみ再取得する
        """
        current_time = time.time()
        
        # トークンがまだ有効な場合はキャッシュを返す（5分のバッファを持たせる）
        if self.access_token and current_time < (self.token_expires_at - 300):
            return self.access_token
        
        # 新しいトークンを取得
        basic_auth = base64.b64encode(
            f"{self.client_id}:{self.client_secret}".encode()
        ).decode()
        
        headers = {
            "Authorization": f"Basic {basic_auth}"
            # Content-Typeはform形式なので指定しない（requestsが自動設定）
        }
        
        payload = {
            "grant_type": "account_credentials",
            "account_id": self.account_id
        }
        
        try:
            # 重要：form形式で送信（jsonではなくdataを使用）
            response = requests.post(
                ZOOM_OAUTH_TOKEN_URL,
                data=payload,  # jsonではなくdataを使用
                headers=headers,
                timeout=10
            )
            
            response.raise_for_status()
            token_data = response.json()
            
            self.access_token = token_data["access_token"]
            expires_in = token_data.get("expires_in", 3600)
            self.token_expires_at = current_time + expires_in
            
            print(f"✓ アクセストークンを取得しました（有効期限: {expires_in}秒）")
            return self.access_token
            
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"トークン取得エラー: {e}")
    
    def create_meeting(
        self,
        user_id: str = "me",
        topic: str = "API作成会議",
        start_time: Optional[str] = None,
        duration_minutes: int = 60,
        timezone: str = "Asia/Tokyo",
        password: Optional[str] = None,
        **settings
    ) -> Dict[str, Any]:
        """
        Zoom会議を作成する
        
        Args:
            user_id: ユーザーID（email or "me"）
            topic: 会議のトピック
            start_time: 開始時刻（ISO8601形式、例: "2025-10-25T15:00:00Z"）
            duration_minutes: 会議の長さ（分）
            timezone: タイムゾーン
            password: 会議パスワード（省略可）
            **settings: その他の会議設定
        
        Returns:
            会議情報（id, password, join_url等を含む辞書）
        """
        access_token = self.get_access_token()
        
        url = f"{ZOOM_API_BASE}/users/{user_id}/meetings"
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }
        
        # デフォルト設定
        default_settings = {
            "join_before_host": False,
            "mute_upon_entry": True,
            "approval_type": 2,  # 登録不要
            "auto_recording": "none",
            "waiting_room": True
        }
        default_settings.update(settings)
        
        payload = {
            "topic": topic,
            "type": 2,  # スケジュール会議
            "duration": duration_minutes,
            "timezone": timezone,
            "settings": default_settings
        }
        
        # start_timeが指定されている場合のみ追加
        if start_time:
            payload["start_time"] = start_time
        
        # パスワードが指定されている場合のみ追加
        if password:
            payload["password"] = password
        
        try:
            response = requests.post(url, json=payload, headers=headers, timeout=10)
            response.raise_for_status()
            meeting_data = response.json()
            
            print(f"\n✓ 会議を作成しました")
            print(f"  トピック: {meeting_data.get('topic')}")
            print(f"  Meeting ID: {meeting_data.get('id')}")
            print(f"  パスワード: {meeting_data.get('password')}")
            print(f"  参加URL: {meeting_data.get('join_url')}")
            
            return meeting_data
            
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"会議作成エラー: {e}")
    
    def list_meetings(
        self,
        user_id: str = "me",
        meeting_type: str = "scheduled",
        page_size: int = 30
    ) -> Dict[str, Any]:
        """
        ユーザーの会議一覧を取得
        
        Args:
            user_id: ユーザーID
            meeting_type: 会議タイプ（scheduled, live, upcoming等）
            page_size: 1ページあたりの件数
        
        Returns:
            会議一覧データ
        """
        access_token = self.get_access_token()
        
        url = f"{ZOOM_API_BASE}/users/{user_id}/meetings"
        headers = {
            "Authorization": f"Bearer {access_token}"
        }
        params = {
            "type": meeting_type,
            "page_size": page_size
        }
        
        try:
            response = requests.get(url, headers=headers, params=params, timeout=10)
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"会議一覧取得エラー: {e}")
    
    def get_meeting_details(self, meeting_id: int) -> Dict[str, Any]:
        """
        特定の会議の詳細を取得
        
        Args:
            meeting_id: 会議ID
        
        Returns:
            会議詳細データ
        """
        access_token = self.get_access_token()
        
        url = f"{ZOOM_API_BASE}/meetings/{meeting_id}"
        headers = {
            "Authorization": f"Bearer {access_token}"
        }
        
        try:
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"会議詳細取得エラー: {e}")
    
    def delete_meeting(self, meeting_id: int) -> bool:
        """
        会議を削除
        
        Args:
            meeting_id: 会議ID
        
        Returns:
            削除成功時True
        """
        access_token = self.get_access_token()
        
        url = f"{ZOOM_API_BASE}/meetings/{meeting_id}"
        headers = {
            "Authorization": f"Bearer {access_token}"
        }
        
        try:
            response = requests.delete(url, headers=headers, timeout=10)
            response.raise_for_status()
            print(f"✓ 会議 {meeting_id} を削除しました")
            return True
            
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"会議削除エラー: {e}")


def main():
    """メイン実行関数"""
    # 環境変数から認証情報を取得
    CLIENT_ID = os.getenv("ZOOM_CLIENT_ID")
    CLIENT_SECRET = os.getenv("ZOOM_CLIENT_SECRET")
    ACCOUNT_ID = os.getenv("ZOOM_ACCOUNT_ID")
    USER_ID = os.getenv("ZOOM_USER_ID", "me")
    
    if not all([CLIENT_ID, CLIENT_SECRET, ACCOUNT_ID]):
        raise RuntimeError(
            "環境変数を設定してください:\n"
            "ZOOM_CLIENT_ID, ZOOM_CLIENT_SECRET, ZOOM_ACCOUNT_ID"
        )
    
    # クライアント初期化
    client = ZoomAPIClient(CLIENT_ID, CLIENT_SECRET, ACCOUNT_ID)
    
    # 会議を作成（例：1時間後に開始する60分間の会議）
    start_time = (datetime.utcnow() + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    
    meeting = client.create_meeting(
        user_id=USER_ID,
        topic="Pythonで作成したテスト会議",
        start_time=start_time,
        duration_minutes=60,
        timezone="Asia/Tokyo"
    )
    
    # 会議情報を返す
    return {
        "meeting_id": meeting.get("id"),
        "password": meeting.get("password"),
        "join_url": meeting.get("join_url"),
        "start_time": meeting.get("start_time")
    }


if __name__ == "__main__":
    try:
        result = main()
        print("\n" + "="*60)
        print("会議作成完了!")
        print("="*60)
        
    except Exception as e:
        print(f"\n❌ エラー: {e}")
        exit(1)

