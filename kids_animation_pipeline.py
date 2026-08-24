import asyncio
import json
import os
import re
import sys
import time
import subprocess
from concurrent.futures import ThreadPoolExecutor
from google import genai
from google.genai import types

import upload_to_youtube
import video_qa_engine
import song_storyboard_planner

BASE_DIR = os.path.abspath("C:/Users/carrick/youtube-automation")
TOPICS_FILE = os.path.join(BASE_DIR, "topics.json")
BRAND_INTRO = os.path.join(BASE_DIR, "assets/branding/brand_intro.mp4")
BRAND_OUTRO = os.path.join(BASE_DIR, "assets/branding/brand_outro.mp4")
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

def get_current_topic():
    if not os.path.exists(TOPICS_FILE):
        raise FileNotFoundError(f"Topics file not found: {TOPICS_FILE}")
    with open(TOPICS_FILE, "r", encoding="utf-8") as f:
        topics = json.load(f)
    for topic in topics:
        if topic.get("status") in ["ready", "queued_for_tomorrow_7am", "queued", "published"]:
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

def generate_lyria_bgm_and_lyrics(topic, project_dir):
    bgm_path = os.path.join(project_dir, "lyria_kids_bgm.mp3")
    lyrics_path = os.path.join(project_dir, "lyria_lyrics.txt")
    
    if os.path.exists(bgm_path) and os.path.exists(lyrics_path) and os.path.getsize(bgm_path) > 100000:
        with open(lyrics_path, "r", encoding="utf-8") as f:
            lyria_text = f.read()
        dur = get_duration(bgm_path)
        print(f"  ⏭️ Gemini Lyria Track & Lyrics already exist ({os.path.getsize(bgm_path)} bytes, {dur:.2f}s).")
        return bgm_path, lyria_text, dur
        
    print(f"\n🎵 Generating 2-3 Minute Kids Song & Lyrics with Gemini Lyria Pro (`models/lyria-3-pro-preview`)...")
    lyrics_prompt = f"""
Write and sing a cheerful 2-3 minute kids nursery rhyme song about '{topic.get('title', 'learning and fun')}'.
Target duration: ~130 to 160 seconds.
Genre: Upbeat acoustic ukulele, cheerful whistling, glockenspiel bells, bouncy bass, clapping, happy sing-along for kids cartoon.

Please write and sing the complete song with lyrics and timestamps:
[Verse 1]
[Chorus]
[Verse 2]
[Chorus]
[Verse 3]
[Grand Finale Chorus & Outro]
"""
    try:
        resp = client.models.generate_content(
            model="lyria-3-pro-preview",
            contents=lyrics_prompt
        )
        lyria_text = ""
        lyria_audio = b""
        for part in resp.candidates[0].content.parts:
            if hasattr(part, "text") and part.text:
                lyria_text += part.text
            if hasattr(part, "inline_data") and part.inline_data and part.inline_data.data:
                lyria_audio += part.inline_data.data
                
        with open(lyrics_path, "w", encoding="utf-8") as f:
            f.write(lyria_text)
        with open(bgm_path, "wb") as f:
            f.write(lyria_audio)
            
        dur = get_duration(bgm_path)
        print(f"  ✅ Generated Gemini Lyria AI Song ({len(lyria_audio)} bytes, {dur:.2f}s)!")
        return bgm_path, lyria_text, dur
    except Exception as e:
        print(f"⚠️ Lyria generation fallback: {e}")
        local_fallback = os.path.join(BASE_DIR, "assets/audio/kids_playful_ukulele_bgm.mp3")
        dur = get_duration(local_fallback)
        return local_fallback, "", dur

def parse_lyria_subtitles(lyria_text, total_duration, time_offset=0.0):
    lines = lyria_text.strip().split("\n")
    anchors = []
    for line in lines:
        line = line.strip()
        if not line or line.startswith("[["):
            continue
        m = re.match(r"^\[(\d+(?:\.\d+)?):\]\s*(.*)$", line)
        if m:
            t = float(m.group(1))
            txt = m.group(2).strip()
            anchors.append({"time": t, "lines": [txt] if txt else []})
        elif line.startswith("[:]") or line.startswith("["):
            txt = re.sub(r"^\[.*?\]\s*", "", line).strip()
            if anchors and txt:
                anchors[-1]["lines"].append(txt)
        else:
            if anchors and line:
                anchors[-1]["lines"].append(line)
                
    subtitles = []
    for i, anchor in enumerate(anchors):
        start_t = anchor["time"]
        end_t = anchors[i+1]["time"] if i+1 < len(anchors) else total_duration
        num_lines = len(anchor["lines"])
        if num_lines == 0:
            continue
        line_dur = (end_t - start_t) / num_lines
        for j, l in enumerate(anchor["lines"]):
            l_start = start_t + j * line_dur + time_offset
            l_end = start_t + (j + 1) * line_dur + time_offset
            clean_text = l.replace("(", "").replace(")", "")
            subtitles.append((l_start, l_end, clean_text))
            
    return subtitles

def create_ass_subtitles_from_lyria(lyria_text, total_duration, ass_path, time_offset=0.0):
    header = """[Script Info]
Title: Kids Sing-Along Captions
ScriptType: v4.00+
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: None
PlayResX: 1280
PlayResY: 720

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,40,&H0000FFFF,&H000000FF,&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,4.0,2.5,2,40,40,48,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    subs = parse_lyria_subtitles(lyria_text, total_duration, time_offset)
    for s_start, s_end, text in subs:
        start_str = format_ass_time(s_start)
        end_str = format_ass_time(s_end)
        events.append(f"Dialogue: 0,{start_str},{end_str},Default,,0,0,0,,{text}")
        
    with open(ass_path, "w", encoding="utf-8") as f:
        f.write(header + "\n".join(events))
    print(f"  ✅ ASS Subtitle file created with {len(events)} synchronized lines matching Lyria audio (Offset: +{time_offset}s)!")

def render_single_veo_clip(scene, video_dir, force_regenerate=False):
    clip_file = os.path.join(video_dir, f"{scene['id']}.mp4")
    if not force_regenerate and os.path.exists(clip_file) and os.path.getsize(clip_file) > 100000:
        print(f"  ⏭️ [{scene['id']}] already rendered ({os.path.getsize(clip_file)} bytes).")
        return clip_file
        
    prompt = scene.get("veo_prompt", "Cute 3D Pixar cartoon animals on a farm, 4k CGI animation.")
    max_attempts = 3
    for attempt in range(1, max_attempts + 1):
        print(f"🎬 [Veo 3.1] Generating [{scene['id']}] (Attempt {attempt}/{max_attempts}) -> {scene.get('animal_or_subject', 'scene')}...")
        try:
            op = client.models.generate_videos(
                model="veo-3.1-lite-generate-preview",
                prompt=prompt,
                config=types.GenerateVideosConfig(
                    aspect_ratio="16:9",
                    duration_seconds=6,
                    number_of_videos=1,
                )
            )
            while not op.done:
                time.sleep(3)
                op = client.operations.get(op)
                
            if op.result and op.result.generated_videos:
                vid = op.result.generated_videos[0].video
                data = client.files.download(file=vid)
                with open(clip_file, "wb") as f:
                    f.write(data)
                print(f"  ✅ Saved [{scene['id']}]: ({len(data)} bytes)")
                return clip_file
            else:
                print(f"  ⚠️ Veo attempt {attempt} returned empty result. Retrying...")
                time.sleep(5)
        except Exception as e:
            print(f"  ⚠️ Error generating clip for {scene['id']} (Attempt {attempt}): {e}")
            time.sleep(5)
            
    # If all 3 attempts fail, create procedural animated color background with motion
    print(f"  ⚠️ Using procedural animated clip for {scene['id']} after {max_attempts} attempts.")
    fallback_cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi",
        "-i", "color=c=#4A90E2:s=1280x720:d=6:r=24",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "24",
        clip_file
    ]
    subprocess.run(fallback_cmd, check=True, capture_output=True)
    return clip_file

def generate_all_veo_clips_parallel(scenes, video_dir, max_workers=5, force_regenerate_ids=None):
    if force_regenerate_ids is None:
        force_regenerate_ids = set()
    print(f"\n🎥 Concurrently Rendering {len(scenes)} 3D Cartoon Scenes with Veo 3.1 (Workers={max_workers})...")
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [
            executor.submit(render_single_veo_clip, s, video_dir, s['id'] in force_regenerate_ids)
            for s in scenes
        ]
        for f in futures:
            f.result()
    print("✅ All Veo clips rendered!")

def assemble_kids_master_video(topic, project_dir, bgm_path, lyria_text, target_duration, scenes):
    video_dir = os.path.join(project_dir, "video_clips")
    build_dir = os.path.join(project_dir, "build")
    output_mp4 = os.path.join(project_dir, f"{topic['id']}_master.mp4")
    thumb_path = os.path.join(project_dir, f"{topic['id']}_thumb.png")
    ass_path = os.path.join(build_dir, "kids_captions.ass")
    
    os.makedirs(build_dir, exist_ok=True)
    
    intro_dur = get_duration(BRAND_INTRO) if os.path.exists(BRAND_INTRO) else 0.0
    outro_dur = get_duration(BRAND_OUTRO) if os.path.exists(BRAND_OUTRO) else 0.0
    
    print(f"\n🎬 Assembling Episode with Animated Branding Intro ({intro_dur:.1f}s) and Outro ({outro_dur:.1f}s)...")
    
    # 1. Normalize all scenes to exact standard 24fps 1280x720
    concat_lines = []
    total_scenes_dur = 0.0
    
    for scene in scenes:
        v_path = os.path.join(video_dir, f"{scene['id']}.mp4")
        if not os.path.exists(v_path):
            continue
            
        scene_dur = get_duration(v_path)
        out_scene = os.path.join(build_dir, f"norm_{scene['id']}.mp4")
        cmd = [
            "ffmpeg", "-y",
            "-i", v_path,
            "-vf", "fps=24,scale=1280:720",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "24",
            "-an",
            out_scene
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        concat_lines.append(f"file '{out_scene.replace(os.sep, '/')}'")
        total_scenes_dur += scene_dur
        
    print(f"  Total Video Content Duration from {len(concat_lines)} scenes: {total_scenes_dur:.2f}s (Audio Target: {target_duration:.2f}s)")
    
    concat_list = os.path.join(build_dir, "concat_list.txt")
    with open(concat_list, "w") as f:
        f.write("\n".join(concat_lines))
        
    temp_body_video = os.path.join(build_dir, "temp_body_video.mp4")
    subprocess.run([
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0",
        "-i", concat_list,
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "24",
        "-an",
        temp_body_video
    ], check=True, capture_output=True)
    
    # 2. Synchronized Captions
    create_ass_subtitles_from_lyria(lyria_text, target_duration, ass_path, time_offset=0.0)
    
    # 3. Burn captions and mix Lyria audio onto the body
    temp_body_muxed = os.path.join(build_dir, "temp_body_muxed.mp4")
    ass_filter_path = ass_path.replace("\\", "/").replace(":", "\\:")
    
    burn_cmd = [
        "ffmpeg", "-y",
        "-i", temp_body_video,
        "-i", bgm_path,
        "-filter_complex", f"[0:v]ass='{ass_filter_path}'[vout];[1:a]volume=1.0,atrim=0:{target_duration:.2f},afade=t=in:st=0:d=0.8,afade=t=out:st={target_duration-1.5:.2f}:d=1.5,aformat=sample_fmts=fltp:sample_rates=44100:channel_layouts=stereo[aout]",
        "-map", "[vout]",
        "-map", "[aout]",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "24",
        "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "256k",
        "-t", f"{target_duration:.2f}",
        temp_body_muxed
    ]
    subprocess.run(burn_cmd, check=True, capture_output=True)
    
    # 4. Prepend Brand Intro & append Brand Outro
    final_concat_list = os.path.join(build_dir, "final_concat_list.txt")
    final_segments = []
    if os.path.exists(BRAND_INTRO):
        final_segments.append(f"file '{BRAND_INTRO.replace(os.sep, '/')}'")
    final_segments.append(f"file '{temp_body_muxed.replace(os.sep, '/')}'")
    if os.path.exists(BRAND_OUTRO):
        final_segments.append(f"file '{BRAND_OUTRO.replace(os.sep, '/')}'")
        
    with open(final_concat_list, "w") as f:
        f.write("\n".join(final_segments))
        
    subprocess.run([
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0",
        "-i", final_concat_list,
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "24",
        "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "256k",
        output_mp4
    ], check=True, capture_output=True)
    
    # Generate high-contrast bright thumbnail
    thumb_cmd = [
        "ffmpeg", "-y",
        "-ss", "00:00:15",
        "-i", output_mp4,
        "-vframes", "1",
        "-q:v", "2",
        "-update", "1",
        thumb_path
    ]
    subprocess.run(thumb_cmd, check=True, capture_output=True)
    
    final_dur = get_duration(output_mp4)
    print(f"\n🎉 Master Branded Kids Video Rendered: {output_mp4}")
    print(f"⏱️ Total Video Duration: {final_dur:.2f} seconds ({final_dur/60:.2f} minutes)")
    print(f"🖼️ Thumbnail: {thumb_path}")
    return output_mp4, thumb_path

def run_production_pipeline_with_qa():
    topic = get_current_topic()
    if not topic:
        print("❌ No topic available in queue.")
        return
        
    project_dir = os.path.join(BASE_DIR, f"projects/{topic['id']}")
    video_dir = os.path.join(project_dir, "video_clips")
    os.makedirs(video_dir, exist_ok=True)
    
    print(f"🚀 Starting ToodleToons Kids Production Pipeline for: '{topic['title']}'")
    
    # 1. Generate Gemini Lyria AI Song & Timestamped Lyrics (~2-3 mins)
    bgm_path, lyria_text, target_duration = generate_lyria_bgm_and_lyrics(topic, project_dir)
    
    # 2. Dynamic Storyboard Planning based on Song Timeline & Lyrics
    storyboard_file = os.path.join(project_dir, "storyboard.json")
    if os.path.exists(storyboard_file):
        with open(storyboard_file, "r", encoding="utf-8") as f:
            scenes = json.load(f)
        print(f"  ⏭️ Loaded existing music-aligned storyboard ({len(scenes)} scenes).")
    else:
        scenes = song_storyboard_planner.plan_scenes_for_song(topic, lyria_text, target_duration)
        with open(storyboard_file, "w", encoding="utf-8") as f:
            json.dump(scenes, f, indent=2)
            
    # Update topic with the time-aligned scenes
    topic["scenes"] = scenes
    
    # 3. Parallel Veo 3.1 3D Cartoon Scene Rendering
    generate_all_veo_clips_parallel(scenes, video_dir, max_workers=5)
    
    # 4. Assemble Master Video
    output_mp4, thumb_path = assemble_kids_master_video(topic, project_dir, bgm_path, lyria_text, target_duration, scenes)
    
    # 5. MANDATORY FULL VIDEO QA SUITE
    max_repair_attempts = 3
    for attempt in range(1, max_repair_attempts + 1):
        print(f"\n🔍 [QA Gate - Attempt {attempt}/{max_repair_attempts}] Executing Strict Video Verification...")
        qa_result = video_qa_engine.evaluate_video_quality(
            output_mp4,
            lyria_text,
            topic["title"],
            scenes
        )
        
        # Save QA Report to project directory
        qa_report_path = os.path.join(project_dir, f"qa_report_attempt_{attempt}.json")
        with open(qa_report_path, "w", encoding="utf-8") as f:
            json.dump(qa_result, f, indent=2)
            
        if qa_result["passed"]:
            print(f"\n🎉 QA PASSED (Score: {qa_result['total_score']}/100) on Attempt {attempt}!")
            break
            
        print(f"\n⚠️ QA FAILED on Attempt {attempt} (Score: {qa_result['total_score']}/100, Hard Failures: {len(qa_result['hard_failure_reasons'])}).")
        if attempt < max_repair_attempts:
            print(f"🔧 Initiating automated repair and re-render...")
            # Check if scenes need regeneration
            scenes_to_regen = set()
            # If freeze detected, force re-render of scenes near freeze timestamps
            for f in qa_result.get("ffmpeg_freezes", []):
                freeze_time = f["start"]
                for s in scenes:
                    if s["start_time"] <= freeze_time <= s["end_time"] + 2.0:
                        scenes_to_regen.add(s["id"])
                        
            if not scenes_to_regen:
                # If specific mismatches flagged in AI scene analysis
                for sa in qa_result.get("scene_analysis", []):
                    if sa.get("sync_status") in ["MISMATCH", "FROZEN", "DEFECTIVE"]:
                        time_range = sa.get("time_range", "0-6")
                        try:
                            start_t = float(time_range.split("-")[0].strip())
                            for s in scenes:
                                if abs(s["start_time"] - start_t) < 4.0:
                                    scenes_to_regen.add(s["id"])
                        except Exception:
                            pass
                            
            print(f"  Regenerating {len(scenes_to_regen)} affected scene clips: {list(scenes_to_regen)}")
            generate_all_veo_clips_parallel(scenes, video_dir, max_workers=5, force_regenerate_ids=scenes_to_regen)
            output_mp4, thumb_path = assemble_kids_master_video(topic, project_dir, bgm_path, lyria_text, target_duration, scenes)
        else:
            print("\n❌ CRITICAL: Video failed all QA repair attempts. Publishing is permanently BLOCKED.")
            return False
            
    # 6. YOUTUBE UPLOAD (Accessible ONLY after QA passes)
    print("\n🚀 Publishing QA-Certified Episode to YouTube (Made For Kids = True)...")
    res = upload_to_youtube.upload_video(
        file_path=output_mp4,
        title=topic["title"],
        description=topic["description"],
        tags=topic.get("tags", ["kids", "cartoon", "animation"]),
        thumbnail_path=thumb_path,
        category_id=topic.get("category_id", "27"),
        privacy_status="public",
        made_for_kids=True
    )
    
    if res and "id" in res:
        video_id = res["id"]
        mark_topic_published(topic["id"], video_id)
        print(f"\n✨ Successfully published branded kids episode '{topic['title']}'!")
        print(f"📺 Watch URL: https://youtu.be/{video_id}")
        return True
    else:
        print("⚠️ Video generation complete, pending upload verification.")
        return False

if __name__ == "__main__":
    run_production_pipeline_with_qa()
