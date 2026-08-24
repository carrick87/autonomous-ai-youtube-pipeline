import asyncio
import os
import edge_tts
import subprocess
import json

SCENES = [
    {
        "name": "scene1_intro",
        "text": "How fast can you search through one billion items? If you check them one by one, it could take a billion steps."
    },
    {
        "name": "scene2_divide",
        "text": "Binary Search does something genius. It jumps straight to the middle. If the target is larger, it instantly discards 500 million items in a single step."
    },
    {
        "name": "scene3_exponential",
        "text": "Step two: 250 million gone. Step three: 125 million gone. With every single check, the remaining search space gets cut in half."
    },
    {
        "name": "scene4_conclusion",
        "text": "By step thirty, only one single item remains. Two to the power of thirty is over one billion. That is the magic of O(log n) efficiency."
    }
]

VOICE = "en-US-ChristopherNeural"
OUTPUT_DIR = "projects/binary_search/audio"

async def generate():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    durations = {}
    
    for scene in SCENES:
        out_file = os.path.join(OUTPUT_DIR, f"{scene['name']}.mp3")
        communicate = edge_tts.Communicate(scene['text'], VOICE, rate="+3%")
        await communicate.save(out_file)
        
        # Probe duration using ffprobe
        cmd = [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "json", out_file
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        dur = float(json.loads(result.stdout)["format"]["duration"])
        durations[scene['name']] = dur
        print(f"Generated {scene['name']}: {dur:.2f}s -> {scene['text']}")
        
    with open(os.path.join(OUTPUT_DIR, "durations.json"), "w") as f:
        json.dump(durations, f, indent=2)

if __name__ == "__main__":
    asyncio.run(generate())
