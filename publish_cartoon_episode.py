import os
import time
import subprocess
import upload_to_youtube

BASE_DIR = os.path.abspath("C:/Users/carrick/youtube-automation")
PROJECT_DIR = os.path.join(BASE_DIR, "projects/cartoon_internet_eli5")
VIDEO_FILE = os.path.join(PROJECT_DIR, "how_the_internet_works_cartoon_5min.mp4")
THUMB_FILE = os.path.join(PROJECT_DIR, "cartoon_thumbnail.png")

def wait_and_publish():
    print("⏳ Monitoring render completion...")
    # Wait until the video file is assembled and stable
    while not os.path.exists(VIDEO_FILE):
        time.sleep(5)
        
    last_size = -1
    stable_count = 0
    while stable_count < 3:
        current_size = os.path.getsize(VIDEO_FILE)
        if current_size == last_size and current_size > 1000000:
            stable_count += 1
        else:
            stable_count = 0
            last_size = current_size
        time.sleep(4)
        
    print(f"✅ Video ready ({os.path.getsize(VIDEO_FILE)} bytes). Generating thumbnail...")
    
    # Extract high quality frame
    thumb_cmd = [
        "ffmpeg", "-y",
        "-ss", "00:00:18",
        "-i", VIDEO_FILE,
        "-vframes", "1",
        "-q:v", "2",
        "-update", "1",
        THUMB_FILE
    ]
    subprocess.run(thumb_cmd, check=True)
    
    title = "How The Internet Works? 🌐 (Sing Along Cartoon for Kids & Beginners!)"
    description = """Have you ever wondered how a video pops up on your screen in less than a second? 🌟

Join Pip the Packet, Professor Owl, and Officer Router on a magical animated journey across undersea cables, light-speed glass fibers, and global router highways to discover how the Internet actually works!

🎵 CHAPTERS & RHYMES:
00:00 - The Magic Click & Secret World
00:18 - Meet Pip the Packet (Data Envelopes)
00:36 - Professor Owl & The DNS Phonebook (IP Addresses)
00:54 - The Deep Ocean Highway (Fiber Optic Cables)
01:12 - Officer Router Directing Traffic
01:30 - Putting the Puzzle Back Together!

🔔 Subscribe for more fun animated science & computer songs!

#howtheinternetworks #computerscience #kidslearning #scienceforkids #drbinocs #storybots #cartoon #animation #stem #education #eli5
"""
    tags = [
        "how the internet works", "what is internet", "dr binocs", "peekaboo kidz",
        "storybots", "kids learning video", "computer science for kids", "eli5",
        "animation", "cartoon", "science for kids", "education", "stem", "networking"
    ]
    
    print("\n🚀 Publishing cartoon episode to YouTube...")
    upload_to_youtube.upload_video(
        file_path=VIDEO_FILE,
        title=title,
        description=description,
        tags=tags,
        thumbnail_path=THUMB_FILE,
        category_id="27", # Education
        privacy_status="public"
    )

if __name__ == "__main__":
    wait_and_publish()
