import asyncio
import os
import edge_tts
import subprocess
import json

VOICE = "en-US-ChristopherNeural"
ASSETS_AUDIO_DIR = "assets/audio"
os.makedirs(ASSETS_AUDIO_DIR, exist_ok=True)

async def generate_branding_audio():
    # 1. Intro audio
    intro_file = os.path.join(ASSETS_AUDIO_DIR, "brand_intro.mp3")
    comm_intro = edge_tts.Communicate("AlgoVisual.", VOICE, rate="+5%", pitch="+2Hz")
    await comm_intro.save(intro_file)
    
    # 2. Outro audio
    outro_file = os.path.join(ASSETS_AUDIO_DIR, "brand_outro.mp3")
    comm_outro = edge_tts.Communicate("Subscribe to AlgoVisual for daily algorithms and system design visualized.", VOICE, rate="+4%")
    await comm_outro.save(outro_file)
    
    # Measure durations
    durations = {}
    for name, fpath in [("brand_intro", intro_file), ("brand_outro", outro_file)]:
        cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", fpath]
        res = subprocess.run(cmd, capture_output=True, text=True, check=True)
        dur = float(json.loads(res.stdout)["format"]["duration"])
        durations[name] = dur
        print(f"Branding audio {name}: {dur:.2f}s")
        
    with open(os.path.join(ASSETS_AUDIO_DIR, "branding_durations.json"), "w") as f:
        json.dump(durations, f, indent=2)

if __name__ == "__main__":
    asyncio.run(generate_branding_audio())
