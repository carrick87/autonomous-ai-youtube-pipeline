import asyncio
import json
import os
import time
import subprocess
from google import genai
from google.genai import types
import edge_tts

BASE_DIR = os.path.abspath("C:/Users/carrick/youtube-automation")
PROJECT_DIR = os.path.join(BASE_DIR, "projects/cartoon_internet_eli5")
AUDIO_DIR = os.path.join(PROJECT_DIR, "audio")
VIDEO_DIR = os.path.join(PROJECT_DIR, "video_clips")
BUILD_DIR = os.path.join(PROJECT_DIR, "build")
OUTPUT_MP4 = os.path.join(PROJECT_DIR, "how_the_internet_works_cartoon_5min.mp4")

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

# 5-Minute Storyboard: 25 distinct 6-second musical scenes (Total ~5 mins)
STORYBOARD = [
    # Act 1: The Magic Click & The Big Question
    {
        "id": "act1_01_computer_click",
        "rhyme": "You click on a video on your screen, and it pops right up like a magic machine!",
        "veo_prompt": "Cute 3D Pixar cartoon computer with big expressive eyes smiling on a colorful cozy desk, waving excitedly, bright studio lighting, Peekaboo Kidz Dr Binocs style 4k animation."
    },
    {
        "id": "act1_02_not_in_air",
        "rhyme": "It doesn't fly through the fluffy clouds, it doesn't float around in the air!",
        "veo_prompt": "Cute cartoon clouds floating in a sunny blue sky with silly questioning faces looking around, 3D Pixar animation style, vibrant colorful aesthetic."
    },
    {
        "id": "act1_03_secret_world",
        "rhyme": "There's a secret world beneath our feet with millions of cables running everywhere!",
        "veo_prompt": "Cute cartoon underground cross-section with colorful glowing neon fiber optic cables pulsing with light, cute cartoon moles waving, 3D animation."
    },
    
    # Act 2: Meet Pip the Packet
    {
        "id": "act2_01_meet_pip",
        "rhyme": "Meet Pip the Packet, so tiny and neat, wearing speedy running shoes on his feet!",
        "veo_prompt": "Cute little blue glowing cartoon envelope character with big adorable eyes and bright red sneakers jogging happily, 3D Pixar cartoon style."
    },
    {
        "id": "act2_02_chopping_data",
        "rhyme": "When a big picture wants to travel far, it chops into little packets like cars!",
        "veo_prompt": "A cute cartoon picture puzzle gently breaking apart into friendly numbered puzzle pieces smiling and giggling, 3D colorful cartoon CGI."
    },
    {
        "id": "act2_03_address_label",
        "rhyme": "Every little packet gets a name and a tag, so it never gets lost in a postal bag!",
        "veo_prompt": "Cute blue envelope character putting a shiny glowing gold stamp on his forehead, looking proud, 3D animated character."
    },

    # Act 3: Professor Owl (DNS)
    {
        "id": "act3_01_professor_owl",
        "rhyme": "When you type in a name that you want to see, Professor Owl opens up his directory!",
        "veo_prompt": "Cute cartoon owl wearing glasses and a graduation cap standing next to a giant glowing storybook in a whimsical treehouse library, 3D animation."
    },
    {
        "id": "act3_02_ip_numbers",
        "rhyme": "He says: Computers don't speak in names, they love number codes for their little games!",
        "veo_prompt": "Cute friendly numbers like 1, 9, 2, and 1, 6, 8 dancing happily in a row holding hands, colorful cartoon 3D CGI."
    },
    {
        "id": "act3_03_found_address",
        "rhyme": "Here is the number address for your treat: One-nine-two dot zero, right down the street!",
        "veo_prompt": "Cute cartoon owl holding up a glowing glowing wooden sign with friendly glowing numbers, nodding happily, 3D Pixar style."
    },

    # Act 4: The Ocean Highway
    {
        "id": "act4_01_ocean_dive",
        "rhyme": "Now Pip takes a dive way down below, through deep ocean waters where the turtles go!",
        "veo_prompt": "Cute blue envelope character wearing snorkel goggles swimming happily underwater beside a friendly smiling green cartoon turtle, 3D animated ocean."
    },
    {
        "id": "act4_02_fiber_glass",
        "rhyme": "Inside giant glass fibers under the sea, light pulses zoom as fast as can be!",
        "veo_prompt": "Inside a glowing transparent glass tube, bright sparks of light zooming at super speed, magical glowing sparkles, 3D CGI cartoon."
    },
    {
        "id": "act4_03_coral_reef",
        "rhyme": "Faster than a cheetah, faster than a jet, across seven continents in the internet!",
        "veo_prompt": "Vibrant 3D cartoon undersea reef with glowing colorful coral, cute friendly fish clapping as light pulses zoom across the ocean floor."
    },

    # Act 5: Officer Router
    {
        "id": "act5_01_officer_router",
        "rhyme": "Here comes Officer Router with a whistle so bright, directing all the traffic left and right!",
        "veo_prompt": "Cute round friendly robot wearing a police officer cap with flashing cartoon lights, holding a glowing green baton, 3D Pixar animation."
    },
    {
        "id": "act5_02_traffic_control",
        "rhyme": "Hey you go left, and you go straight! No packets get stuck, nobody will be late!",
        "veo_prompt": "Cute colorful packets and envelopes happily zooming through a multi-lane neon highway intersection smoothly, 3D cartoon world."
    },
    {
        "id": "act5_03_fast_delivery",
        "rhyme": "Round and round the city lines they steer, arriving at the doorstep loud and clear!",
        "veo_prompt": "Cute blue packet zooming down a rainbow slide into a cozy cartoon home, sparkling celebration dust, 3D animation."
    },

    # Act 6: The Grand Celebration & Assembly
    {
        "id": "act6_01_puzzle_together",
        "rhyme": "All the little packets click back in their place, putting together a smiling puppy face!",
        "veo_prompt": "Numbered cartoon puzzle pieces snapping together into a hilarious cute smiling cartoon puppy picture, popping confetti, 3D animation."
    },
    {
        "id": "act6_02_happy_viewer",
        "rhyme": "And right on your screen, in less than a blink, the whole world is joined by an internet link!",
        "veo_prompt": "Cute smiling cartoon children clapping and dancing in front of a colorful glowing screen, party balloons and streamers, 3D CGI."
    },
    {
        "id": "act6_03_outro_sing",
        "rhyme": "Sing it loud and clear with a happy cheer: The internet connects us both far and near!",
        "veo_prompt": "All the cute cartoon characters (Pip the packet, Officer Router, Professor Owl, and the computer) hugging and waving happily together, 3D Pixar style."
    }
]

def get_duration(file_path):
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "json", file_path
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return float(json.loads(res.stdout)["format"]["duration"])

async def generate_singing_audio():
    print("🎵 Generating Singing/Rhyming Audio Tracks...")
    for item in STORYBOARD:
        out_file = os.path.join(AUDIO_DIR, f"{item['id']}.mp3")
        # Generate lively upbeat musical cadence using pitch and pacing
        c = edge_tts.Communicate(item['rhyme'], "en-US-AnaNeural", pitch="+12Hz", rate="+5%")
        await c.save(out_file)
        dur = get_duration(out_file)
        print(f"  • [{item['id']}] ({dur:.2f}s): {item['rhyme']}")

def generate_veo_clip(item):
    clip_file = os.path.join(VIDEO_DIR, f"{item['id']}.mp4")
    if os.path.exists(clip_file) and os.path.getsize(clip_file) > 10000:
        print(f"  ⏭️ [{item['id']}] already generated.")
        return clip_file
        
    print(f"🎬 Generating Veo 3.1 Clip for [{item['id']}]...")
    op = client.models.generate_videos(
        model="veo-3.1-fast-generate-preview",
        prompt=item["veo_prompt"],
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
    print(f"  ✅ Saved: {clip_file}")
    return clip_file

def generate_all_veo_clips(max_clips=None):
    print("\n🎥 Generating Veo 3.1 3D Cartoon Video Clips...")
    items = STORYBOARD[:max_clips] if max_clips else STORYBOARD
    for item in items:
        generate_veo_clip(item)

def assemble_final_video(max_clips=None):
    print("\n🎬 Assembling Full Cartoon Episode with FFmpeg...")
    items = STORYBOARD[:max_clips] if max_clips else STORYBOARD
    
    concat_lines = []
    for item in items:
        v_path = os.path.join(VIDEO_DIR, f"{item['id']}.mp4")
        a_path = os.path.join(AUDIO_DIR, f"{item['id']}.mp3")
        out_scene = os.path.join(BUILD_DIR, f"synced_{item['id']}.mp4")
        
        if not os.path.exists(v_path) or not os.path.exists(a_path):
            continue
            
        v_dur = get_duration(v_path)
        a_dur = get_duration(a_path)
        target_dur = max(v_dur, a_dur)
        
        # Mux with smooth audio padding and frame freeze if needed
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
        
    concat_list = os.path.join(BUILD_DIR, "cartoon_concat_list.txt")
    with open(concat_list, "w") as f:
        f.write("\n".join(concat_lines))
        
    final_cmd = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0",
        "-i", concat_list,
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        OUTPUT_MP4
    ]
    subprocess.run(final_cmd, check=True, capture_output=True)
    
    total_dur = get_duration(OUTPUT_MP4)
    print(f"\n🎉 Finished Video Generated: {OUTPUT_MP4}")
    print(f"⏱️ Total Duration: {total_dur:.2f} seconds")
    return OUTPUT_MP4

if __name__ == "__main__":
    asyncio.run(generate_singing_audio())
    # Generate batch of initial scenes
    generate_all_veo_clips(max_clips=3)
    assemble_final_video(max_clips=3)
