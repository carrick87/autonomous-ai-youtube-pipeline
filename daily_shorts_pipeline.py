import os
import sys
import json
import time
import subprocess
from google import genai
from google.genai import types
import upload_to_youtube

BASE_DIR = os.path.abspath("C:/Users/carrick/youtube-automation")
TOPICS_FILE = os.path.join(BASE_DIR, "shorts_topics.json")
def _load_api_key():
    k = os.environ.get("GEMINI_API_KEY")
    if not k:
        env_f = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
        if os.path.exists(env_f):
            with open(env_f, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip().startswith("GEMINI_API_KEY="):
                        return line.strip().split("=", 1)[1].strip(""'")
    return k or ""

API_KEY = _load_api_key()
client = genai.Client(api_key=API_KEY)

def get_duration(file_path):
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "json", file_path
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return float(json.loads(res.stdout)["format"]["duration"])

def format_ass_time(seconds):
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    cs = int((seconds - int(seconds)) * 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"

def get_next_topic():
    if not os.path.exists(TOPICS_FILE):
        raise FileNotFoundError(f"Topics file not found: {TOPICS_FILE}")
    with open(TOPICS_FILE, "r", encoding="utf-8") as f:
        topics = json.load(f)
    for topic in topics:
        if topic.get("status") in ["ready", "queued"]:
            return topic
    return topics[0] if topics else None

def mark_topic_published(topic_id, video_id):
    if not os.path.exists(TOPICS_FILE):
        return
    with open(TOPICS_FILE, "r", encoding="utf-8") as f:
        topics = json.load(f)
    for topic in topics:
        if topic.get("id") == topic_id:
            topic["status"] = "published"
            topic["published_video_id"] = video_id
            topic["published_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    with open(TOPICS_FILE, "w", encoding="utf-8") as f:
        json.dump(topics, f, indent=2)

def generate_lyra_pro_song(topic, project_dir):
    audio_dir = os.path.join(project_dir, "audio")
    os.makedirs(audio_dir, exist_ok=True)
    song_file = os.path.join(audio_dir, "lyra_pro_children_song.mp3")
    lyrics_txt = os.path.join(audio_dir, "song_lyrics.txt")
    
    if os.path.exists(song_file) and os.path.getsize(song_file) > 100000:
        dur = get_duration(song_file)
        print(f"  ⏭️ Lyra Pro Song already generated: {song_file} ({dur:.2f}s)")
        return song_file, dur
        
    print(f"\n🎵 [Step 4] Generating Original Song with Gemini Lyra Pro (`models/lyria-3-pro-preview`)...")
    print(f"  Topic: {topic['title']}")
    print(f"  Style: {topic['style']}")
    
    resp = client.models.generate_content(
        model="lyria-3-pro-preview",
        contents=topic["lyra_prompt"]
    )
    
    audio_data = None
    lyrics_resp = ""
    for part in resp.candidates[0].content.parts:
        if getattr(part, "text", None):
            lyrics_resp += part.text
        if getattr(part, "inline_data", None) and part.inline_data.data:
            audio_data = part.inline_data.data
            
    if not audio_data:
        raise RuntimeError("Lyra Pro did not return audio data.")
        
    with open(song_file, "wb") as f:
        f.write(audio_data)
    with open(lyrics_txt, "w", encoding="utf-8") as f:
        f.write(lyrics_resp if lyrics_resp else topic.get("lyrics_structure", ""))
        
    dur = get_duration(song_file)
    print(f"  ✅ Generated Lyra Pro Children's Song ({len(audio_data)} bytes, {dur:.2f}s)!")
    return song_file, dur

def generate_veo_clip(scene, video_dir):
    clip_file = os.path.join(video_dir, f"{scene['scene_id']}.mp4")
    if os.path.exists(clip_file) and os.path.getsize(clip_file) > 10000:
        print(f"  ⏭️ [{scene['scene_id']}] already generated.")
        return clip_file
        
    duration = scene.get("veo_duration", 6)
    for attempt in range(1, 4):
        print(f"\n🎬 [Step 6] Generating VEO Lite 9:16 Vertical Clip ({duration}s) for [{scene['scene_id']}] (Attempt {attempt}/3)...")
        try:
            op = client.models.generate_videos(
                model="veo-3.1-lite-generate-preview",
                prompt=scene["veo_prompt"],
                config=types.GenerateVideosConfig(
                    aspect_ratio="9:16",
                    duration_seconds=duration,
                    number_of_videos=1,
                )
            )
            start_t = time.time()
            while not op.done:
                time.sleep(4)
                op = client.operations.get(op)
                sys.stdout.write(".")
                sys.stdout.flush()
            print(f" Done in {time.time() - start_t:.1f}s!")
            
            if op.result and op.result.generated_videos and len(op.result.generated_videos) > 0:
                vid = op.result.generated_videos[0].video
                data = client.files.download(file=vid)
                with open(clip_file, "wb") as f:
                    f.write(data)
                print(f"  ✅ Saved 9:16 Video Clip: {clip_file} ({os.path.getsize(clip_file)} bytes)")
                return clip_file
            else:
                print("  ⚠️ Empty response from VEO, retrying...")
                time.sleep(3)
        except Exception as e:
            print(f"  ⚠️ Error generating clip: {e}, retrying...")
            time.sleep(3)
            
    raise RuntimeError(f"Failed to generate {scene['scene_id']} after 3 attempts.")

def assemble_and_publish_daily_short():
    topic = get_next_topic()
    if not topic:
        print("❌ No topic found in queue.")
        return False
        
    print("================================================================")
    print(f"🎬 Executing Daily YouTube Short Production Run: {topic['title']}")
    print(f"📅 Category: {topic['category']} | Status: {topic['status']}")
    print("================================================================")
    
    project_dir = os.path.join(BASE_DIR, f"projects/daily_short_{topic['id']}")
    video_dir = os.path.join(project_dir, "clips")
    build_dir = os.path.join(project_dir, "build")
    output_mp4 = os.path.join(project_dir, f"{topic['id']}_master.mp4")
    thumb_path = os.path.join(project_dir, f"{topic['id']}_thumb.png")
    report_path = os.path.join(project_dir, "DAILY_SHORTS_REPORT.md")
    
    os.makedirs(video_dir, exist_ok=True)
    os.makedirs(build_dir, exist_ok=True)
    
    # 1. Generate Lyra Pro Song
    song_file, total_dur = generate_lyra_pro_song(topic, project_dir)
    
    # 2. Plan synced scenes
    scenes = topic["scenes"]
    num_scenes = len(scenes)
    for s in scenes:
        pct = s.get("target_duration_pct", 1.0 / num_scenes)
        s["target_duration"] = round(total_dur * pct, 2)
        s["veo_duration"] = 8 if s["target_duration"] > 6 else 6
        
    # 3. Generate VEO Lite clips
    for s in scenes:
        generate_veo_clip(s, video_dir)
        
    # 4. Assemble Short with zero-freeze transitions
    print("\n🎨 [Step 7] Assembling 9:16 Vertical Master Short with Zero-Freeze Transitions...")
    scene_files = []
    current_time = 0.0
    caption_events = []
    
    for s in scenes:
        v_path = os.path.join(video_dir, f"{s['scene_id']}.mp4")
        scene_out = os.path.join(build_dir, f"trimmed_{s['scene_id']}.mp4")
        v_dur = get_duration(v_path)
        target_dur = s["target_duration"]
        
        if v_dur >= target_dur:
            v_filter = f"scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black,trim=0:{target_dur:.2f},setpts=PTS-STARTPTS"
        else:
            speed_factor = target_dur / v_dur
            v_filter = f"scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black,setpts={speed_factor:.4f}*PTS,trim=0:{target_dur:.2f},setpts=PTS-STARTPTS"
            
        cmd = [
            "ffmpeg", "-y",
            "-i", v_path,
            "-vf", v_filter,
            "-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p", "-r", "30",
            "-an",
            "-t", f"{target_dur:.2f}",
            scene_out
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        scene_files.append(scene_out)
        
        start_fmt = format_ass_time(current_time)
        end_fmt = format_ass_time(current_time + target_dur - 0.1)
        caption_events.append(f"Dialogue: 0,{start_fmt},{end_fmt},Default,,0,0,0,,{s.get('lyric_display', '')}")
        current_time += target_dur
        
    concat_list = os.path.join(build_dir, "scenes_concat_list.txt")
    with open(concat_list, "w", encoding="utf-8") as f:
        for sf in scene_files:
            f.write(f"file '{sf.replace(os.sep, '/')}'\n")
            
    concat_raw = os.path.join(build_dir, "concat_visuals_only.mp4")
    subprocess.run([
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0",
        "-i", concat_list,
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-an",
        concat_raw
    ], check=True, capture_output=True)
    
    # Burn captions & mux song
    ass_file = os.path.join(build_dir, "lyric_singalong_captions.ass")
    ass_content = f"""[Script Info]
Title: ToodleToons Lyric Sing-Along Captions
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,64,&H0000FFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,6,4,2,60,60,340,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(caption_events) + "\n"

    with open(ass_file, "w", encoding="utf-8") as f:
        f.write(ass_content)
        
    ass_escaped = ass_file.replace("\\", "/").replace(":", "\\:")
    burn_cmd = [
        "ffmpeg", "-y",
        "-i", concat_raw,
        "-i", song_file,
        "-filter_complex", f"[0:v]ass='{ass_escaped}'[vout];[1:a]volume=1.0,afade=t=in:st=0:d=0.3,afade=t=out:st={total_dur-0.8:.2f}:d=0.8,aformat=sample_fmts=fltp:sample_rates=44100:channel_layouts=stereo[aout]",
        "-map", "[vout]",
        "-map", "[aout]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", "30",
        "-c:a", "aac", "-b:a", "256k",
        "-t", f"{total_dur:.2f}",
        output_mp4
    ]
    subprocess.run(burn_cmd, check=True)
    
    subprocess.run([
        "ffmpeg", "-y",
        "-ss", "00:00:03",
        "-i", output_mp4,
        "-vframes", "1",
        "-q:v", "2",
        thumb_path
    ], check=True)
    
    final_dur = get_duration(output_mp4)
    print(f"\n🎉 Master Video Ready: {output_mp4} ({final_dur:.2f}s / 9:16 Vertical 1080x1920)")
    
    # 5. MANDATORY PRE-UPLOAD VIDEO QA
    import video_qa_engine
    print("\n🔍 Executing Pre-Upload QA Verification on Shorts Master...")
    with open(os.path.join(project_dir, "audio/song_lyrics.txt"), "r", encoding="utf-8") as f:
        short_lyrics = f.read()
    qa_result = video_qa_engine.evaluate_video_quality(output_mp4, short_lyrics, topic["title"], scenes)
    if not qa_result["passed"]:
        print(f"\n❌ SHORTS QA FAILED (Score: {qa_result['total_score']}/100). Upload permanently blocked.")
        return False
        
    # 6. Upload to YouTube (Only after QA passes)
    print(f"\n🚀 Uploading '{topic['title']}' to YouTube...")
    desc = f"""Sing along with {topic.get('characters', 'ToodleToons')} in this original animated cartoon song! 🎵✨

👉 Watch the FULL 3-Minute Rainbow Sing-Along Adventure:
https://youtu.be/{topic.get('funnel_target_id', 'H35xKrvLQEw')}

🔔 Subscribe to ToodleToons Kids for daily animated sing-along songs and cartoon adventures!

#Shorts #KidsSongs #SingAlong #KidsShorts #NurseryRhymes #ToodleToons #ToddlerLearning #Animation"""

    tags = ["Shorts", "kids songs", "sing along", "nursery rhymes", "toodletoons", "childrens song", "animation"]
    
    res = upload_to_youtube.upload_video(
        file_path=output_mp4,
        title=topic["title"],
        description=desc,
        tags=tags,
        thumbnail_path=thumb_path,
        category_id="27",
        privacy_status="public",
        made_for_kids=True
    )
    
    video_id = res.get("id") if res else "UPLOADED"
    mark_topic_published(topic["id"], video_id)
    
    report_content = f"""# DAILY KIDS YOUTUBE SHORTS PRODUCTION REPORT

**DATE:** {time.strftime('%Y-%m-%d')}
**SHORT TITLE:** {topic['title']}
**CATEGORY:** {topic['category']}
**CHARACTERS:** {topic.get('characters', '')}
**DURATION:** {final_dur:.2f} seconds
**PUBLISHED VIDEO ID:** {video_id}
**VIDEO URL:** https://youtu.be/{video_id}
**MUSIC MODEL:** Gemini Lyra Pro (`models/lyria-3-pro-preview`)
**VIDEO MODEL:** VEO Lite (`veo-3.1-lite-generate-preview`) in 9:16 Vertical (1080x1920)
**STATUS:** Published Successfully & Live on YouTube!
"""
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report_content)
        
    print(f"\n✅ Published Successfully: https://youtu.be/{video_id}")
    return True

if __name__ == "__main__":
    assemble_and_publish_daily_short()
