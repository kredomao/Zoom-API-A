"""
Zoom API 使用例
"""
import os
from datetime import datetime, timedelta
from dotenv import load_dotenv
from zoom_meeting_creator import ZoomAPIClient


# .envファイルから環境変数を読み込む
load_dotenv()


def example_create_instant_meeting():
    """即時会議を作成する例"""
    client = ZoomAPIClient(
        client_id=os.getenv("ZOOM_CLIENT_ID"),
        client_secret=os.getenv("ZOOM_CLIENT_SECRET"),
        account_id=os.getenv("ZOOM_ACCOUNT_ID")
    )
    
    meeting = client.create_meeting(
        topic="即時テスト会議",
        duration_minutes=30,
        timezone="Asia/Tokyo"
    )
    
    return meeting


def example_create_scheduled_meeting():
    """スケジュール会議を作成する例"""
    client = ZoomAPIClient(
        client_id=os.getenv("ZOOM_CLIENT_ID"),
        client_secret=os.getenv("ZOOM_CLIENT_SECRET"),
        account_id=os.getenv("ZOOM_ACCOUNT_ID")
    )
    
    # 明日の14:00に会議を設定
    tomorrow_2pm = datetime.utcnow() + timedelta(days=1)
    tomorrow_2pm = tomorrow_2pm.replace(hour=5, minute=0, second=0, microsecond=0)  # UTC 5:00 = JST 14:00
    start_time_str = tomorrow_2pm.strftime("%Y-%m-%dT%H:%M:%SZ")
    
    meeting = client.create_meeting(
        topic="重要なオンライン会議",
        start_time=start_time_str,
        duration_minutes=90,
        timezone="Asia/Tokyo",
        password="meeting123",
        join_before_host=True,
        waiting_room=True,
        mute_upon_entry=True
    )
    
    return meeting


def example_list_meetings():
    """会議一覧を取得する例"""
    client = ZoomAPIClient(
        client_id=os.getenv("ZOOM_CLIENT_ID"),
        client_secret=os.getenv("ZOOM_CLIENT_SECRET"),
        account_id=os.getenv("ZOOM_ACCOUNT_ID")
    )
    
    meetings_data = client.list_meetings(
        user_id=os.getenv("ZOOM_USER_ID", "me"),
        meeting_type="upcoming"
    )
    
    print("\n予定されている会議:")
    print("="*60)
    for meeting in meetings_data.get("meetings", []):
        print(f"  ID: {meeting.get('id')}")
        print(f"  トピック: {meeting.get('topic')}")
        print(f"  開始時刻: {meeting.get('start_time')}")
        print(f"  参加URL: {meeting.get('join_url')}")
        print("-"*60)
    
    return meetings_data


def example_with_custom_settings():
    """カスタム設定で会議を作成する例"""
    client = ZoomAPIClient(
        client_id=os.getenv("ZOOM_CLIENT_ID"),
        client_secret=os.getenv("ZOOM_CLIENT_SECRET"),
        account_id=os.getenv("ZOOM_ACCOUNT_ID")
    )
    
    meeting = client.create_meeting(
        topic="高セキュリティ会議",
        duration_minutes=120,
        timezone="Asia/Tokyo",
        password="SecurePass123",
        # カスタム設定
        waiting_room=True,
        join_before_host=False,
        mute_upon_entry=True,
        auto_recording="cloud",  # クラウドレコーディング（プランによる）
        host_video=True,
        participant_video=False
    )
    
    return meeting


if __name__ == "__main__":
    print("="*60)
    print("Zoom API 使用例")
    print("="*60)
    
    # 例1: 即時会議を作成
    print("\n[例1] 即時会議を作成")
    try:
        meeting = example_create_instant_meeting()
        print(f"✓ 作成成功 - Meeting ID: {meeting.get('id')}")
    except Exception as e:
        print(f"❌ エラー: {e}")
    
    # 例2: スケジュール会議を作成
    print("\n[例2] スケジュール会議を作成")
    try:
        meeting = example_create_scheduled_meeting()
        print(f"✓ 作成成功 - Meeting ID: {meeting.get('id')}")
    except Exception as e:
        print(f"❌ エラー: {e}")
    
    # 例3: 会議一覧を取得
    print("\n[例3] 会議一覧を取得")
    try:
        example_list_meetings()
    except Exception as e:
        print(f"❌ エラー: {e}")
    
    # 例4: カスタム設定で会議を作成
    print("\n[例4] カスタム設定で会議を作成")
    try:
        meeting = example_with_custom_settings()
        print(f"✓ 作成成功 - Meeting ID: {meeting.get('id')}")
    except Exception as e:
        print(f"❌ エラー: {e}")

