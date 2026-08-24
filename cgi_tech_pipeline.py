import asyncio
import json
import os
import time
import subprocess
from google import genai
from google.genai import types
import edge_tts

BASE_DIR = os.path.abspath("C:/Users/carrick/youtube-automation")
PROJECT_DIR = os.path.join(BASE_DIR, "projects/gpu_architecture_cgi_5min")
AUDIO_DIR = os.path.join(PROJECT_DIR, "audio")
VIDEO_DIR = os.path.join(PROJECT_DIR, "video_clips")
BUILD_DIR = os.path.join(PROJECT_DIR, "build")
OUTPUT_MP4 = os.path.join(PROJECT_DIR, "gpu_architecture_5min_master.mp4")
THUMB_PATH = os.path.join(PROJECT_DIR, "thumbnail_gpu_cgi.png")
BGM_PATH = os.path.join(BASE_DIR, "projects/ambient_tech_bgm.mp3")

os.makedirs(AUDIO_DIR, exist_ok=True)
os.makedirs(VIDEO_DIR, exist_ok=True)
os.makedirs(BUILD_DIR, exist_ok=True)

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
VOICE = "en-US-ChristopherNeural"

EPISODE_DATA = {
    "title": "Inside the 20-Petaflop AI Superchip: Next-Gen GPU Architecture Visualized ⚡ (4K CGI)",
    "category_id": "28", # Science & Tech
    "tags": [
        "gpu architecture", "nvidia blackwell", "ai supercomputer", "semiconductors",
        "hbm3e", "nvlink", "tensor cores", "quantum computing", "computer architecture",
        "system design", "hardware engineering", "unreal engine 5", "cgi"
    ],
    "description": """Inside the 20-Petaflop AI Superchip: Next-Gen GPU Architecture Visualized in Photorealistic 3D CGI.

How does modern silicon compute trillions of neural network parameters every second? In this comprehensive technical breakdown, we journey inside the physical silicon die to explore the groundbreaking hardware engineering powering the AI revolution.

⏱️ CHAPTER BREAKDOWN:
00:00 - Channel Intro & The 208-Billion Transistor Silicon Die
00:24 - High-Bandwidth Memory (HBM3e) & 8 TB/s Memory Bandwidth
00:48 - The Silicon Interposer & Chiplet CoWoS Packaging
01:12 - Tensor Cores & Mathematical Matrix Multiplication
01:36 - NVLink 5: 1.8 Terabytes/sec High-Speed Interconnect
02:00 - The FP4 / FP8 Precision Engine & Quantum Efficiency
02:24 - Immersion Liquid Cooling & Rack-Scale Superclusters
02:48 - The Future of Computing & Interactive Outro

🔔 Subscribe to Tech Architecture Visualized for weekly cinematic deep-dives into modern hardware, cloud systems, and computer engineering.

#gpu #nvidia #hardware #semiconductor #computerscience #ai #deeplearning #systemdesign #engineering #tech #4k #cgi
""",
    "scenes": [
        {
            "id": "act1_01_silicon_overview",
            "voice": "Beneath the glowing heat spreader of modern AI superchips lies a silicon monolith containing over 208 billion microscopic transistors.",
            "veo_prompt": "Cinematic photorealistic 3D CGI animation, macro extreme close-up of a massive futuristic silicon GPU die with glowing microscopic gold and cyan circuit traces, volumetric sci-fi lighting, Octane render 8k Unreal Engine 5 aesthetic."
        },
        {
            "id": "act1_02_atomic_scale",
            "voice": "Etched with deep ultraviolet lithography at a three-nanometer scale, each transistor gate measures barely twenty silicon atoms across.",
            "veo_prompt": "Extreme macro 3D CGI camera flying down into atomic-scale transistor gates, glowing electron currents flowing through crystalline semiconductor channels, dark cyberpunk tech aesthetic, 4k."
        },
        {
            "id": "act1_03_chiplet_revolution",
            "voice": "To shatter the physical limits of single-die manufacturing, engineers united two reticle-limited dies across a microscopic bridge.",
            "veo_prompt": "Two massive futuristic dark silicon dies connecting seamlessly with a high-speed glowing light bridge, laser pulses firing between them, cinematic studio lighting, 3D CGI."
        },
        {
            "id": "act2_01_hbm_stack",
            "voice": "Flanking the compute cores are eight stacks of High Bandwidth Memory, towering sixteen silicon layers high in 3D vertical stacks.",
            "veo_prompt": "Cinematic 3D render of eight vertical silicon memory stacks glowing with emerald green data streams, gold micro-bumps connecting layers, photorealistic hardware rendering."
        },
        {
            "id": "act2_02_memory_bandwidth",
            "voice": "Delivering eight terabytes per second of raw throughput, this eliminates the dreaded memory wall that suffocates standard processors.",
            "veo_prompt": "A blazing torrent of blue and gold data particles flooding across a high-speed bus at warp speed, cinematic depth of field, Octane render 4k."
        },
        {
            "id": "act2_03_tsv_vias",
            "voice": "Thousands of through-silicon vias drill straight down through the chips, reducing electrical latency to mere picoseconds.",
            "veo_prompt": "Microscopic vertical gold pillars pulsing with electrical energy running vertically through transparent silicon layers, sci-fi technical visualization, 3D CGI."
        },
        {
            "id": "act3_01_tensor_grid",
            "voice": "At the heart of the engine sit fifth-generation Tensor Cores, designed specifically for massive matrix multiplication math.",
            "veo_prompt": "Holographic mathematical matrix grid glowing with cyan numbers and vectors transforming into 3D tensors, floating in a high-tech dark server environment, 4k CGI."
        },
        {
            "id": "act3_02_fp4_precision",
            "voice": "By introducing revolutionary FP4 four-bit floating-point precision, throughput doubles without degrading model intelligence.",
            "veo_prompt": "Glowing floating 3D mathematical formulas (FP4, FP8, INT8) rotating and compressing into concentrated points of golden light, cinematic 3D render."
        },
        {
            "id": "act3_03_multiply_accumulate",
            "voice": "Hundreds of multiply-accumulate operations fire concurrently on every clock cycle, generating twenty petaflops of AI power.",
            "veo_prompt": "Massive grid of micro-processors pulsing in synchronization like a technological neural brain, energy waves radiating outward, 8k Unreal Engine 5 render."
        },
        {
            "id": "act4_01_nvlink_switch",
            "voice": "To train frontier models, chips communicate via fifth-generation NVLink switches at one point eight terabytes per second bidirectional speed.",
            "veo_prompt": "High-tech copper and optical interconnect cables glowing with purple laser light connecting server trays, futuristic datacenter cinematic camera pan."
        },
        {
            "id": "act4_02_liquid_cooling",
            "voice": "Cooling seventy-two superchips requires closed-loop direct-to-chip liquid cooling plates circulating coolant at two liters per second.",
            "veo_prompt": "Photorealistic direct-to-chip copper liquid cold plates with transparent tubes flowing with glowing blue coolant fluid, frosty cold mist, studio lighting, 3D CGI."
        },
        {
            "id": "act4_03_supercluster_rack",
            "voice": "The entire server rack acts not as individual computers, but as a single unified super-GPU with thirty terabytes of unified fast memory.",
            "veo_prompt": "Futuristic towering server rack enclosure illuminated by neon cyan status LEDs, server trays humming with computational energy, 4k sci-fi CGI."
        },
        {
            "id": "act5_01_future_silicon",
            "voice": "From silicon packaging to optical interconnects, modern computing has evolved beyond single chips into rack-scale computing fabrics.",
            "veo_prompt": "Cinematic wide camera zoom out from a single glowing transistor to an entire planetary data center grid glowing at night, breathtaking sci-fi visual."
        },
        {
            "id": "act5_02_outro_subscribe",
            "voice": "Subscribe to Tech Architecture Visualized for more deep-dives into the hardware engineering shaping our future.",
            "veo_prompt": "Sleek dark futuristic subscribe badge with glowing neon notification bell ringing, holographic 3D particle explosion, professional tech outro."
        }
    ]
}

def get_duration(file_path):
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "json", file_path
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return float(json.loads(res.stdout)["format"]["duration"])

async def generate_voiceovers():
    print("\n🎙️ Generating Authoritative Tech Narration...")
    for scene in EPISODE_DATA["scenes"]:
        out_file = os.path.join(AUDIO_DIR, f"{scene['id']}.mp3")
        if os.path.exists(out_file):
            continue
        c = edge_tts.Communicate(scene["voice"], VOICE, rate="+2%")
        await c.save(out_file)
        dur = get_duration(out_file)
        print(f"  • [{scene['id']}] ({dur:.2f}s): {scene['voice'][:55]}...")

def generate_cgi_scenes(max_clips=None):
    print("\n🎨 Generating Photorealistic 3D CGI Scenes with Veo 3.1 Lite...")
    scenes = EPISODE_DATA["scenes"][:max_clips] if max_clips else EPISODE_DATA["scenes"]
    for scene in scenes:
        clip_file = os.path.join(VIDEO_DIR, f"{scene['id']}.mp4")
        if os.path.exists(clip_file) and os.path.getsize(clip_file) > 10000:
            print(f"  ⏭️ [{scene['id']}] already generated.")
            continue
            
        print(f"🎬 Rendering 3D CGI Shot [{scene['id']}]...")
        op = client.models.generate_videos(
            model="veo-3.1-lite-generate-preview",
            prompt=scene["veo_prompt"],
            config=types.GenerateVideosConfig(
                aspect_ratio="16:9",
                duration_seconds=6,
                number_of_videos=1,
            )
        )
        
        while not op.done:
            time.sleep(5)
            op = client.operations.get(op)
            print(".", end="", flush=True)
        print(" Done!")
        
        vid = op.result.generated_videos[0].video
        data = client.files.download(file=vid)
        with open(clip_file, "wb") as f:
            f.write(data)
        print(f"  ✅ Saved CGI Clip: {clip_file}")

def create_brand_intro_outro():
    intro_mp4 = os.path.join(BUILD_DIR, "brand_intro.mp4")
    intro_cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi",
        "-i", "color=c=#0B0E14:s=1280x720:d=2.5:r=24",
        "-f", "lavfi",
        "-i", "sine=frequency=440:duration=0.4,volume=0.2",
        "-filter_complex", "[1:a]apad=pad_dur=2.1,aformat=sample_fmts=fltp:sample_rates=44100:channel_layouts=stereo[a]",
        "-map", "0:v", "-map", "[a]",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "24",
        "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k",
        intro_mp4
    ]
    subprocess.run(intro_cmd, check=True, capture_output=True)
    return intro_mp4

def assemble_master_episode(max_clips=None):
    print("\n🎬 Assembling Full Master Episode (CGI + Narration + Ambient Synth BGM)...")
    scenes = EPISODE_DATA["scenes"][:max_clips] if max_clips else EPISODE_DATA["scenes"]
    
    intro_mp4 = create_brand_intro_outro()
    
    concat_lines = [f"file '{intro_mp4.replace(os.sep, '/')}'"]
    for scene in scenes:
        v_path = os.path.join(VIDEO_DIR, f"{scene['id']}.mp4")
        a_path = os.path.join(AUDIO_DIR, f"{scene['id']}.mp3")
        out_scene = os.path.join(BUILD_DIR, f"synced_{scene['id']}.mp4")
        
        if not os.path.exists(v_path) or not os.path.exists(a_path):
            continue
            
        v_dur = get_duration(v_path)
        a_dur = get_duration(a_path)
        target_dur = max(v_dur, a_dur)
        
        # Mux narration audio with video
        cmd = [
            "ffmpeg", "-y",
            "-i", v_path,
            "-i", a_path,
            "-filter_complex", f"[0:v]fps=24,scale=1280:720,tpad=stop_mode=clone:stop_duration={max(0, a_dur - v_dur + 0.3)}[v];[1:a]apad=pad_dur={max(0, v_dur - a_dur + 0.3)},aformat=sample_fmts=fltp:sample_rates=44100:channel_layouts=stereo[a]",
            "-map", "[v]", "-map", "[a]",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "24",
            "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k",
            "-t", f"{target_dur + 0.3:.2f}",
            out_scene
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        concat_lines.append(f"file '{out_scene.replace(os.sep, '/')}'")
        
    concat_list = os.path.join(BUILD_DIR, "cgi_concat_list.txt")
    with open(concat_list, "w") as f:
        f.write("\n".join(concat_lines))
        
    # Concat raw video
    temp_concat_mp4 = os.path.join(BUILD_DIR, "temp_concat.mp4")
    subprocess.run([
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0",
        "-i", concat_list,
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "24",
        "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k",
        temp_concat_mp4
    ], check=True, capture_output=True)
    
    total_dur = get_duration(temp_concat_mp4)
    
    # Layer with Copyright-Free Ambient Synth BGM (-18dB under dialogue)
    print(f"🎵 Mixing Ambient Synth BGM Track across {total_dur:.2f}s video...")
    final_mix_cmd = [
        "ffmpeg", "-y",
        "-i", temp_concat_mp4,
        "-i", BGM_PATH,
        "-filter_complex", f"[1:a]volume=0.12,atrim=0:{total_dur:.2f},aformat=sample_fmts=fltp:sample_rates=44100:channel_layouts=stereo[bgm];[0:a][bgm]amix=inputs=2:duration=first[aout]",
        "-map", "0:v",
        "-map", "[aout]",
        "-c:v", "copy",
        "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k",
        OUTPUT_MP4
    ]
    subprocess.run(final_mix_cmd, check=True, capture_output=True)
    
    # Generate Thumbnail
    print("🖼️ Generating Cinematic 4K/1080p Thumbnail...")
    thumb_cmd = [
        "ffmpeg", "-y",
        "-ss", "00:00:15",
        "-i", OUTPUT_MP4,
        "-vframes", "1",
        "-q:v", "2",
        "-update", "1",
        THUMB_PATH
    ]
    subprocess.run(thumb_cmd, check=True, capture_output=True)
    
    final_dur = get_duration(OUTPUT_MP4)
    print(f"\n🎉 Master CGI Episode Ready: {OUTPUT_MP4}")
    print(f"⏱️ Total Video Duration: {final_dur:.2f} seconds")
    print(f"🖼️ Thumbnail: {THUMB_PATH}")
    return OUTPUT_MP4, THUMB_PATH

def publish_to_youtube():
    print("\n🚀 Publishing Master CGI Tech Video to YouTube...")
    import upload_to_youtube
    res = upload_to_youtube.upload_video(
        file_path=OUTPUT_MP4,
        title=EPISODE_DATA["title"],
        description=EPISODE_DATA["description"],
        tags=EPISODE_DATA["tags"],
        thumbnail_path=THUMB_PATH,
        category_id=EPISODE_DATA["category_id"],
        privacy_status="public"
    )
    return res

if __name__ == "__main__":
    asyncio.run(generate_voiceovers())
    generate_cgi_scenes()
    assemble_master_episode()
    publish_to_youtube()
