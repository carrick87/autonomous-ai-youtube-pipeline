import os
import sys
import pickle
import google_auth_oauthlib.flow
import googleapiclient.discovery
import googleapiclient.errors
from googleapiclient.http import MediaFileUpload
from google.auth.transport.requests import Request

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube"
]
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
CLIENT_SECRETS_FILE = os.path.join(BASE_DIR, "client_secrets.json")
TOKEN_PICKLE_FILE = os.path.join(BASE_DIR, "youtube_token.pickle")

def get_authenticated_service():
    credentials = None
    if os.path.exists(TOKEN_PICKLE_FILE):
        try:
            with open(TOKEN_PICKLE_FILE, 'rb') as token:
                credentials = pickle.load(token)
        except Exception as e:
            print(f"Error loading saved token: {e}")
            credentials = None
            
    if not credentials or not credentials.valid:
        if credentials and credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())
        else:
            if not os.path.exists(CLIENT_SECRETS_FILE):
                print(f"❌ Error: {CLIENT_SECRETS_FILE} not found!")
                return None
                
            flow = google_auth_oauthlib.flow.InstalledAppFlow.from_client_secrets_file(
                CLIENT_SECRETS_FILE, SCOPES
            )
            # Use run_local_server without hardcoded port to avoid conflict
            credentials = flow.run_local_server(port=0, prompt='consent')
            
        with open(TOKEN_PICKLE_FILE, 'wb') as token:
            pickle.dump(credentials, token)
            
    return googleapiclient.discovery.build("youtube", "v3", credentials=credentials)

def upload_video(file_path, title, description, tags, thumbnail_path=None, category_id="27", privacy_status="public", made_for_kids=True):
    youtube = get_authenticated_service()
    if not youtube:
        return False
        
    body = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": tags,
            "categoryId": category_id
        },
        "status": {
            "privacyStatus": privacy_status,
            "selfDeclaredMadeForKids": made_for_kids
        }
    }
    
    media = MediaFileUpload(file_path, chunksize=-1, resumable=True, mimetype="video/mp4")
    
    request = youtube.videos().insert(
        part="snippet,status",
        body=body,
        media_body=media
    )
    
    print(f"\n🚀 Uploading video '{title}'...")
    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"Upload progress: {int(status.progress() * 100)}%")
            
    video_id = response.get('id')
    print(f"\n✅ Video successfully published!")
    print(f"🆔 Video ID: {video_id}")
    print(f"🔗 Video URL: https://youtu.be/{video_id}")
    
    # Upload thumbnail if provided
    if thumbnail_path and os.path.exists(thumbnail_path):
        try:
            print(f"🖼️ Uploading custom thumbnail: {thumbnail_path}...")
            thumb_media = MediaFileUpload(thumbnail_path, mimetype="image/png")
            youtube.thumbnails().set(
                videoId=video_id,
                media_body=thumb_media
            ).execute()
            print("✅ Custom thumbnail attached successfully!")
        except Exception as e:
            print(f"⚠️ Note on thumbnail: {e}")
            
    return response

if __name__ == "__main__":
    video_file = "projects/binary_search/binary_search_visualized.mp4"
    thumb_file = "projects/binary_search/thumbnail.png"
    
    title = "How Binary Search Finds 1 in 1,000,000,000 in 30 Steps ⚡ #Shorts"
    description = """How fast can you search through one billion items?
If you check them one by one (Linear Search), it could take a billion steps.

Binary Search eliminates half of the remaining universe of data with every single comparison:
• Step 1: 500,000,000 items left
• Step 2: 250,000,000 items left
• Step 3: 125,000,000 items left
...
• Step 30: Exactly 1 item left!

Because 2^30 ≈ 1.07 Billion, it only ever takes 30 operations to search 1,000,000,000 items. That is the power of O(log n) logarithmic complexity.

🔔 Subscribe for more high-yield algorithms and system design concepts animated with Manim.

#computerscience #programming #algorithms #datastructures #coding #developer #softwareengineer #manim #tech #shorts
"""
    tags = [
        "binary search", "algorithms", "data structures", "computer science",
        "coding", "programming", "big o notation", "math animation", "manim",
        "python", "software engineering", "logarithmic time", "shorts"
    ]
    
    if os.path.exists(video_file):
        upload_video(video_file, title, description, tags, thumbnail_path=thumb_file, privacy_status="public")
    else:
        print(f"Video file {video_file} not found.")
