import asyncio
import glob
import json
import os
import subprocess
import sys
import edge_tts

BASE_DIR = os.path.abspath("C:/Users/carrick/youtube-automation")
TOPICS_FILE = os.path.join(BASE_DIR, "topics.json")
BRANDING_DIR = os.path.join(BASE_DIR, "assets/audio")
VOICE = "en-US-ChristopherNeural"

def get_duration(file_path):
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "json", file_path
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return float(json.loads(res.stdout)["format"]["duration"])

async def ensure_branding_audio():
    os.makedirs(BRANDING_DIR, exist_ok=True)
    intro_audio = os.path.join(BRANDING_DIR, "brand_intro.mp3")
    outro_audio = os.path.join(BRANDING_DIR, "brand_outro.mp3")
    
    if not os.path.exists(intro_audio):
        comm_intro = edge_tts.Communicate("AlgoVisual.", VOICE, rate="+5%", pitch="+2Hz")
        await comm_intro.save(intro_audio)
    if not os.path.exists(outro_audio):
        comm_outro = edge_tts.Communicate("Subscribe to AlgoVisual for daily algorithms and system design visualized.", VOICE, rate="+4%")
        await comm_outro.save(outro_audio)
        
    return intro_audio, outro_audio

def render_branding_scenes():
    intro_mp4 = os.path.join(BASE_DIR, "media/videos/branding/1080p60/BrandIntro.mp4")
    outro_mp4 = os.path.join(BASE_DIR, "media/videos/branding/1080p60/BrandOutro.mp4")
    
    if not os.path.exists(intro_mp4) or not os.path.exists(outro_mp4):
        print("\n🎨 Rendering Brand Intro & Outro scenes...")
        cmd = [
            os.path.join(BASE_DIR, ".venv/Scripts/python.exe"),
            "-m", "manim", "-qh", "components/branding.py", "BrandIntro", "BrandOutro"
        ]
        env = os.environ.copy()
        env.pop("PYTHONPATH", None)
        subprocess.run(cmd, cwd=BASE_DIR, env=env, check=True)
        
    return intro_mp4, outro_mp4

async def generate_topic_audio(topic_id, voice_script):
    audio_dir = os.path.join(BASE_DIR, f"projects/{topic_id}/audio")
    os.makedirs(audio_dir, exist_ok=True)
    durations = {}
    
    print(f"\n🎙️ Generating Neural Voiceovers for '{topic_id}'...")
    for scene in voice_script:
        out_file = os.path.join(audio_dir, f"{scene['name']}.mp3")
        communicate = edge_tts.Communicate(scene['text'], VOICE, rate="+3%")
        await communicate.save(out_file)
        dur = get_duration(out_file)
        durations[scene['name']] = dur
        print(f"  • {scene['name']}: {dur:.2f}s")
        
    durations_path = os.path.join(audio_dir, "durations.json")
    with open(durations_path, "w") as f:
        json.dump(durations, f, indent=2)
    return durations

def render_manim_scenes(topic_id, scene_file, scene_names):
    print(f"\n🎨 Rendering Manim 1080p60 Scenes for '{topic_id}'...")
    cmd = [
        os.path.join(BASE_DIR, ".venv/Scripts/python.exe"),
        "-m", "manim", "-qh", scene_file
    ] + scene_names
    
    env = os.environ.copy()
    env.pop("PYTHONPATH", None)
    
    subprocess.run(cmd, cwd=BASE_DIR, env=env, check=True)
    print("✅ Content scenes rendered successfully.")

def mux_scenes_with_branding(topic_id, scene_mappings):
    print(f"\n🎬 Muxing Branded Video (Intro + Content + Outro) for '{topic_id}'...")
    project_dir = os.path.join(BASE_DIR, f"projects/{topic_id}")
    audio_dir = os.path.join(project_dir, "audio")
    video_dir = os.path.join(BASE_DIR, "media/videos/scene/1080p60")
    build_dir = os.path.join(project_dir, "build")
    output_mp4 = os.path.join(project_dir, f"{topic_id}_visualized.mp4")
    os.makedirs(build_dir, exist_ok=True)
    
    # 1. Prepare Brand Intro
    intro_v = os.path.join(BASE_DIR, "media/videos/branding/1080p60/BrandIntro.mp4")
    intro_a = os.path.join(BRANDING_DIR, "brand_intro.mp3")
    synced_intro = os.path.join(build_dir, "00_synced_intro.mp4")
    
    cmd_intro = [
        "ffmpeg", "-y", "-i", intro_v, "-i", intro_a,
        "-filter_complex", "[0:v]tpad=stop_mode=clone:stop_duration=0.3[v];[1:a]apad=pad_dur=0.3[a]",
        "-map", "[v]", "-map", "[a]",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
        "-t", "2.8",
        synced_intro
    ]
    subprocess.run(cmd_intro, check=True, capture_output=True)
    
    concat_lines = [f"file '{synced_intro.replace(os.sep, '/')}'"]
    
    # 2. Prepare Content Scenes
    for idx, (v_name, a_name) in enumerate(scene_mappings, 1):
        v_path = os.path.join(video_dir, f"{v_name}.mp4")
        a_path = os.path.join(audio_dir, f"{a_name}.mp3")
        out_scene = os.path.join(build_dir, f"{idx:02d}_synced_{v_name}.mp4")
        
        v_dur = get_duration(v_path)
        a_dur = get_duration(a_path)
        target_dur = max(v_dur, a_dur)
        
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
        subprocess.run(cmd, check=True, capture_output=True)
        concat_lines.append(f"file '{out_scene.replace(os.sep, '/')}'")
        
    # 3. Prepare Brand Outro
    outro_v = os.path.join(BASE_DIR, "media/videos/branding/1080p60/BrandOutro.mp4")
    outro_a = os.path.join(BRANDING_DIR, "brand_outro.mp3")
    synced_outro = os.path.join(build_dir, "99_synced_outro.mp4")
    
    cmd_outro = [
        "ffmpeg", "-y", "-i", outro_v, "-i", outro_a,
        "-filter_complex", "[0:v]tpad=stop_mode=clone:stop_duration=0.3[v];[1:a]apad=pad_dur=0.3[a]",
        "-map", "[v]", "-map", "[a]",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
        "-t", "5.8",
        synced_outro
    ]
    subprocess.run(cmd_outro, check=True, capture_output=True)
    concat_lines.append(f"file '{synced_outro.replace(os.sep, '/')}'")
    
    # 4. Final Concat
    concat_list_file = os.path.join(build_dir, "concat_list.txt")
    with open(concat_list_file, "w") as f:
        f.write("\n".join(concat_lines))
        
    final_cmd = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0",
        "-i", concat_list_file,
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        output_mp4
    ]
    subprocess.run(final_cmd, check=True, capture_output=True)
    
    total_dur = get_duration(output_mp4)
    print(f"✅ Polished Branded Video created: {output_mp4} (Duration: {total_dur:.2f}s)")
    
    # Extract high-impact thumbnail
    thumb_path = os.path.join(project_dir, "thumbnail.png")
    thumb_cmd = [
        "ffmpeg", "-y",
        "-ss", f"{total_dur - 8.5:.2f}",
        "-i", output_mp4,
        "-vframes", "1",
        "-q:v", "2",
        "-update", "1",
        thumb_path
    ]
    subprocess.run(thumb_cmd, check=True, capture_output=True)
    print(f"✅ Thumbnail updated: {thumb_path}")
    return output_mp4, thumb_path

def upload_to_yt(video_path, thumb_path, title, description, tags):
    print(f"\n🚀 Initiating YouTube Upload for '{title}'...")
    import upload_to_youtube
    response = upload_to_youtube.upload_video(
        file_path=video_path,
        title=title,
        description=description,
        tags=tags,
        thumbnail_path=thumb_path,
        privacy_status="public"
    )
    return response

async def rebuild_video(topic_id, upload=True):
    await ensure_branding_audio()
    render_branding_scenes()
    
    with open(TOPICS_FILE, "r") as f:
        topics = json.load(f)
        
    topic = next((t for t in topics if t["id"] == topic_id), None)
    if not topic:
        print(f"Topic {topic_id} not found.")
        return
        
    if topic_id == "binary_search":
        scene_mappings = [
            ("Scene1_Intro", "scene1_intro"),
            ("Scene2_Divide", "scene2_divide"),
            ("Scene3_Exponential", "scene3_exponential"),
            ("Scene4_Conclusion", "scene4_conclusion")
        ]
        scene_file = "projects/binary_search/scene.py"
    elif topic_id == "hash_maps":
        scene_mappings = [
            ("Scene1_Intro", "scene1_intro"),
            ("Scene2_HashFunc", "scene2_hash_func"),
            ("Scene3_Collision", "scene3_collision"),
            ("Scene4_Complexity", "scene4_complexity")
        ]
        scene_file = "projects/hash_maps/scene.py"
    else:
        return
        
    # Render scene file
    render_manim_scenes(topic_id, scene_file, [m[0] for m in scene_mappings])
    
    # Mux with Intro and Outro
    output_mp4, thumb_path = mux_scenes_with_branding(topic_id, scene_mappings)
    
    if upload:
        branded_title = f"{topic['title']} | AlgoVisual"
        res = upload_to_yt(output_mp4, thumb_path, branded_title, topic["description"], topic["tags"])
        if res and "id" in res:
            topic["video_id"] = res["id"]
            topic["url"] = f"https://youtu.be/{res['id']}"
            topic["status"] = "published"
            with open(TOPICS_FILE, "w") as f:
                json.dump(topics, f, indent=2)
            print(f"🎉 Updated Upload: {topic['url']}")

async def main():
    await rebuild_video("binary_search", upload=True)
    await rebuild_video("hash_maps", upload=True)

if __name__ == "__main__":
    asyncio.run(main())
