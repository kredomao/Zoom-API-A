"""
Zoom User ID 取得スクリプト
Server-to-Server OAuth を使用してユーザー情報を取得し、User ID を確認します
"""
import os
import base64
import requests
from dotenv import load_dotenv

load_dotenv()

# 環境変数から認証情報を取得
ZOOM_CLIENT_ID = os.getenv("ZOOM_CLIENT_ID")
ZOOM_CLIENT_SECRET = os.getenv("ZOOM_CLIENT_SECRET")
ZOOM_ACCOUNT_ID = os.getenv("ZOOM_ACCOUNT_ID")

if not all([ZOOM_CLIENT_ID, ZOOM_CLIENT_SECRET, ZOOM_ACCOUNT_ID]):
    print("NG Environment variables not set")
    print("Please set ZOOM_CLIENT_ID, ZOOM_CLIENT_SECRET, ZOOM_ACCOUNT_ID")
    exit(1)

def get_access_token():
    """Zoom Server-to-Server OAuth トークンを取得"""
    basic = base64.b64encode(f"{ZOOM_CLIENT_ID}:{ZOOM_CLIENT_SECRET}".encode()).decode()
    headers = {"Authorization": f"Basic {basic}"}
    data = {"grant_type": "account_credentials", "account_id": ZOOM_ACCOUNT_ID}
    
    try:
        response = requests.post("https://zoom.us/oauth/token", data=data, headers=headers, timeout=10)
        response.raise_for_status()
        return response.json()["access_token"]
    except Exception as e:
        print(f"NG Token error: {e}")
        return None

def get_user_info(access_token):
    """ユーザー情報を取得"""
    headers = {"Authorization": f"Bearer {access_token}"}
    
    try:
        # 現在のユーザー情報を取得
        response = requests.get("https://api.zoom.us/v2/users/me", headers=headers, timeout=10)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"NG User info error: {e}")
        return None

def list_users(access_token):
    """ユーザー一覧を取得"""
    headers = {"Authorization": f"Bearer {access_token}"}
    
    try:
        response = requests.get("https://api.zoom.us/v2/users", headers=headers, timeout=10)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"NG Users list error: {e}")
        return None

def main():
    print("Getting Zoom User ID...")
    print("=" * 50)
    
    # アクセストークンを取得
    access_token = get_access_token()
    if not access_token:
        return
    
    print("OK Access token obtained")
    
    # 現在のユーザー情報を取得
    print("\nCurrent user information:")
    user_info = get_user_info(access_token)
    if user_info:
        print(f"  User ID: {user_info.get('id')}")
        print(f"  Email: {user_info.get('email')}")
        print(f"  First Name: {user_info.get('first_name')}")
        print(f"  Last Name: {user_info.get('last_name')}")
        print(f"  Display Name: {user_info.get('display_name')}")
        print(f"  Account Type: {user_info.get('type')}")
    
    # ユーザー一覧を取得
    print("\nAccount users list:")
    users_data = list_users(access_token)
    if users_data and 'users' in users_data:
        for i, user in enumerate(users_data['users'][:5]):  # 最初の5人まで表示
            print(f"  {i+1}. {user.get('display_name')} ({user.get('email')}) - ID: {user.get('id')}")
    
    print("\n" + "=" * 50)
    print("Set this value in .env file ZOOM_USER_ID:")
    if user_info:
        print(f"   ZOOM_USER_ID={user_info.get('id')}")
        print("   or")
        print(f"   ZOOM_USER_ID={user_info.get('email')}")
        print("   or")
        print("   ZOOM_USER_ID=me  (refers to current user)")
    else:
        print("   Could not get user information")

if __name__ == "__main__":
    main()
