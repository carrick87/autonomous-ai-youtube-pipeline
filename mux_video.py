import os
import subprocess
import json

SCENES = [
    ("Scene1_Intro", "scene1_intro"),
    ("Scene2_Divide", "scene2_divide"),
    ("Scene3_Exponential", "scene3_exponential"),
    ("Scene4_Conclusion", "scene4_conclusion")
]

BASE_DIR = os.path.abspath("C:/Users/carrick/youtube-automation")
VIDEO_DIR = os.path.join(BASE_DIR, "media/videos/scene/1080p60")
AUDIO_DIR = os.path.join(BASE_DIR, "projects/binary_search/audio")
BUILD_DIR = os.path.join(BASE_DIR, "projects/binary_search/build")
OUTPUT_FILE = os.path.join(BASE_DIR, "projects/binary_search/binary_search_visualized.mp4")

os.makedirs(BUILD_DIR, exist_ok=True)

def get_duration(file_path):
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "json", file_path
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return float(json.loads(res.stdout)["format"]["duration"])

# 1. Combine each scene video with its audio
concat_lines = []
for v_name, a_name in SCENES:
    v_path = os.path.join(VIDEO_DIR, f"{v_name}.mp4")
    a_path = os.path.join(AUDIO_DIR, f"{a_name}.mp3")
    out_scene = os.path.join(BUILD_DIR, f"synced_{v_name}.mp4")
    
    v_dur = get_duration(v_path)
    a_dur = get_duration(a_path)
    print(f"[{v_name}] Video: {v_dur:.2f}s | Audio: {a_dur:.2f}s")
    
    # Pad audio or video to whichever is longer, ensuring no cutoff
    target_dur = max(v_dur, a_dur)
    
    # Mux using apad/apad filter or tpad to match lengths exactly
    cmd = [
        "ffmpeg", "-y",
        "-i", v_path,
        "-i", a_path,
        "-filter_complex", f"[0:v]tpad=stop_mode=clone:stop_duration={max(0, a_dur - v_dur + 0.2)}[v];[1:a]apad=pad_dur={max(0, v_dur - a_dur + 0.2)}[a]",
        "-map", "[v]",
        "-map", "[a]",
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-t", f"{target_dur + 0.2:.2f}",
        out_scene
    ]
    subprocess.run(cmd, check=True)
    concat_lines.append(f"file '{out_scene.replace(os.sep, '/')}'")

# 2. Write concat list
concat_list_file = os.path.join(BUILD_DIR, "concat_list.txt")
with open(concat_list_file, "w") as f:
    f.write("\n".join(concat_lines))

# 3. Final Concat & re-encode for frame-accurate stitching
final_cmd = [
    "ffmpeg", "-y",
    "-f", "concat", "-safe", "0",
    "-i", concat_list_file,
    "-c:v", "libx264", "-pix_fmt", "yuv420p",
    "-c:a", "aac", "-b:a", "192k",
    OUTPUT_FILE
]
print("Concatenating into final MP4...")
subprocess.run(final_cmd, check=True)

final_dur = get_duration(OUTPUT_FILE)
print(f"\n✅ Total Video Duration: {final_dur:.2f}s")

# 4. Generate Thumbnail image from scene 4
thumb_file = os.path.join(BASE_DIR, "projects/binary_search/thumbnail.png")
thumb_cmd = [
    "ffmpeg", "-y",
    "-ss", f"{final_dur - 4.0:.2f}",
    "-i", OUTPUT_FILE,
    "-vframes", "1",
    "-q:v", "2",
    "-update", "1",
    thumb_file
]
print("Generating thumbnail...")
subprocess.run(thumb_cmd, check=True)

print(f"✅ Video successfully generated: {OUTPUT_FILE}")
print(f"✅ Thumbnail generated: {thumb_file}")
