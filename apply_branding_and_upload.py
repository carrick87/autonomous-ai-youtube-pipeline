import os
import sys
import subprocess
import json
import upload_to_youtube

BASE_DIR = os.path.abspath("C:/Users/carrick/youtube-automation")
PROJECT_DIR = os.path.join(BASE_DIR, "projects/learn_colors_bella_bunny_3min")
BUILD_DIR = os.path.join(PROJECT_DIR, "build")
BRAND_INTRO = os.path.join(BASE_DIR, "assets/branding/brand_intro.mp4")
BRAND_OUTRO = os.path.join(BASE_DIR, "assets/branding/brand_outro.mp4")
OUTPUT_MP4 = os.path.join(PROJECT_DIR, "learn_colors_bella_bunny_3min_master.mp4")
THUMB_PATH = os.path.join(PROJECT_DIR, "learn_colors_bella_bunny_3min_thumb.png")

BGM_PATH = os.path.join(PROJECT_DIR, "lyria_kids_bgm.mp3")
ASS_PATH = os.path.join(BUILD_DIR, "kids_captions.ass")
TEMP_VIDEO = os.path.join(BUILD_DIR, "temp_video_concat.mp4")
TEMP_BODY = os.path.join(BUILD_DIR, "temp_body_muxed.mp4")

# 1. Get Lyria track duration
cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", BGM_PATH]
dur = float(json.loads(subprocess.run(cmd, capture_output=True, text=True, check=True).stdout)["format"]["duration"])
print(f"Lyria audio duration: {dur:.2f}s")

# 2. Burn in captions and mux Lyria audio onto main body
ass_filter_path = ASS_PATH.replace("\\", "/").replace(":", "\\:")
burn_cmd = [
    "ffmpeg", "-y",
    "-i", TEMP_VIDEO,
    "-i", BGM_PATH,
    "-filter_complex", f"[0:v]ass='{ass_filter_path}'[vout];[1:a]volume=1.0,atrim=0:{dur:.2f},afade=t=in:st=0:d=0.8,afade=t=out:st={dur-1.5:.2f}:d=1.5,aformat=sample_fmts=fltp:sample_rates=44100:channel_layouts=stereo[aout]",
    "-map", "[vout]",
    "-map", "[aout]",
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "24",
    "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "256k",
    "-t", f"{dur:.2f}",
    TEMP_BODY
]
print("Muxing main episode body with captions & Lyria music...")
subprocess.run(burn_cmd, check=True)

# 3. Concatenate Intro + Body + Outro
final_concat_list = os.path.join(BUILD_DIR, "final_concat_list.txt")
with open(final_concat_list, "w", encoding="utf-8") as f:
    f.write(f"file '{BRAND_INTRO.replace(os.sep, '/')}'\n")
    f.write(f"file '{TEMP_BODY.replace(os.sep, '/')}'\n")
    f.write(f"file '{BRAND_OUTRO.replace(os.sep, '/')}'\n")

print("Stitching Brand Intro + Main Body + Brand Outro...")
subprocess.run([
    "ffmpeg", "-y",
    "-f", "concat", "-safe", "0",
    "-i", final_concat_list,
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "24",
    "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "256k",
    OUTPUT_MP4
], check=True)

# 4. Generate Thumbnail
print("Extracting bright thumbnail...")
subprocess.run([
    "ffmpeg", "-y",
    "-ss", "00:00:10",
    "-i", OUTPUT_MP4,
    "-vframes", "1",
    "-q:v", "2",
    "-update", "1",
    THUMB_PATH
], check=True)

cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", OUTPUT_MP4]
final_dur = float(json.loads(subprocess.run(cmd, capture_output=True, text=True, check=True).stdout)["format"]["duration"])
print(f"🎉 Complete Branded Master Video Ready: {OUTPUT_MP4} ({final_dur:.2f}s / {final_dur/60:.2f} mins)")

# 5. Upload to YouTube
print("\n🚀 Uploading Branded Episode to YouTube...")
title = "Learn Colors with Bella Bunny! 🎨🐰 3-Minute Rainbow Sing-Along Adventure for Kids"
description = """Welcome to ToodleToons Kids! 🎨🐰

Join Bella Bunny on a magical 3-minute rainbow musical adventure to learn all your favorite colors! 🌈✨

Sing along, dance, and play the color quiz game as we explore sunny yellow meadows, strawberry red orchards, deep blue oceans, emerald green forests, purple grape castles, and bright orange safaris!

⏱️ CHAPTER BREAKDOWN & SONGS:
00:00 - ToodleToons Animated Brand Intro 🌟
00:05 - Welcome Bella Bunny & Rainbow Gate 🐰🌈
00:25 - Sunny Yellow Sunshine & Dandelions ☀️🌼
00:45 - Sweet Red Strawberries & Red Apples 🍓🍎
01:05 - Ocean Blue Waves & Jumping Dolphins 🌊🐬
01:25 - Emerald Green Forest & Bouncing Frogs 🌳🐸
01:45 - Purple Balloon Magic & Grapes 🍇🎈
02:05 - Sweet Pink Flowers & Cotton Candy 🌸🍭
02:25 - Bright Orange Tiger & Juicy Oranges 🐯🍊
02:45 - Interactive Color Quiz Game! 🔍⭐
03:05 - Grand Rainbow Sing-Along & ToodleToons Outro! 🎉🔔

🔔 Subscribe to ToodleToons Kids for new daily sing-along songs, nursery rhymes, and cartoon adventures for kids and toddlers!

#learncolors #kidssongs #nurseryrhymes #preschool #animation #cartoon #cocomelon #drbinocs #storybots #kidsvideo #singalong #3danimation #educational #toodletoons"""

tags = ["learn colors", "colors song", "kids song", "preschool learning", "nursery rhymes", "bella bunny", "toodletoons", "cartoon for kids", "sing along", "3d animation", "cocomelon", "storybots"]

res = upload_to_youtube.upload_video(
    file_path=OUTPUT_MP4,
    title=title,
    description=description,
    tags=tags,
    thumbnail_path=THUMB_PATH,
    category_id="27",
    privacy_status="public",
    made_for_kids=True
)

if res and "id" in res:
    v_id = res["id"]
    print(f"\n✨ Video Published Successfully!")
    print(f"🆔 Video ID: {v_id}")
    print(f"🔗 Watch URL: https://youtu.be/{v_id}")
