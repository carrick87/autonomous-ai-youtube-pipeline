import os
import re
import json
from typing import Dict, List, Any
from google import genai
from google.genai import types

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

def plan_scenes_for_song(topic: Dict[str, Any], lyria_text: str, total_duration: float) -> List[Dict[str, Any]]:
    """
    Analyzes the Gemini Lyria song lyrics, timestamps, and total audio duration to generate
    a comprehensive, time-aligned storyboard of 3D Pixar cartoon scenes.
    Ensures 100% timeline coverage from 0.0s to total_duration with zero gaps or freeze frames.
    """
    print(f"\n🎼 [Music-Driven Storyboard] Planning video scenes for '{topic.get('title')}' (Duration: {total_duration:.2f}s)...")
    
    # Calculate target number of scenes (each Veo clip is 6s standard)
    clip_dur = 6.0
    num_scenes_needed = int(total_duration // clip_dur) + (1 if total_duration % clip_dur > 0.5 else 0)
    # Ensure at least enough clips to cover entire duration
    if num_scenes_needed * clip_dur < total_duration:
        num_scenes_needed += 1
        
    prompt = f"""
You are the Master Storyboard Director for 'ToodleToons Kids', a top-tier 3D Pixar-style children's animation channel.
Plan the visual scenes for an educational cartoon song.

TOPIC / TITLE: {topic.get('title')}
TOTAL AUDIO DURATION: {total_duration:.2f} seconds
NUMBER OF 6-SECOND VEO SCENES NEEDED: {num_scenes_needed} (Total video duration must be at least {num_scenes_needed * 6}s to cover audio seamlessly)

LYRIA SONG LYRICS & TIMESTAMPS:
{lyria_text}

CHANNEL BRAND & ART STYLE GUIDELINES:
- Visual Style: Vibrant 3D Pixar / Disney-quality CGI cartoon, bright sunny lighting, soft rounded shapes, ultra-clean textures.
- Main Hosts: Barnaby the Bear (friendly brown bear wearing denim overalls and straw hat) and Bella Bunny (cheerful white bunny with long floppy ears in a sunny yellow dress).
- Character Consistency: Animals must remain consistent throughout. Farm setting must be bright, cheerful with red barn, white fences, blooming sunflowers, and green meadows.
- Counting & Accuracy: For counting songs, the number of animals shown in the visual MUST EXACTLY match the number and animal type sung in the lyrics for that scene!
- Dynamic Action & Movement: Every scene MUST specify active movement (walking, dancing, splashing, galloping, flapping wings, waving, nodding). NO static poses.
- NO IN-VIDEO TEXT OR FLOATING DIGITS: Never ask Veo to generate floating numbers, text, letters, or title cards in the 3D scene. All numerical captions and lyrics are burned cleanly in post-production. Keep the 3D scene purely focused on animated characters, animals, and scenery.

INSTRUCTIONS:
Create exactly {num_scenes_needed} continuous visual scenes of 6 seconds each that cover the entire audio timeline from 0.0s to {num_scenes_needed * 6.0}s.
Align each scene's visual content directly with what is being sung at that timestamp in the Lyria lyrics.

Return ONLY a valid JSON list of scene objects strictly following this format:
[
  {{
    "id": "scene_01_intro",
    "scene_num": 1,
    "start_time": 0.0,
    "end_time": 6.0,
    "lyric_segment": "<lyrics active in this window or musical intro>",
    "counted_number": <int or null>,
    "animal_or_subject": "<name of animal / subject>",
    "action": "<specific motion description>",
    "veo_prompt": "<high-detail 3D Pixar prompt for Veo 3.1 specifying exact character appearance, count, setting, lighting, and action>"
  }},
  ...
]
"""
    try:
        resp = client.models.generate_content(
            model="gemini-3.6-flash",
            contents=prompt
        )
        raw_text = resp.text.strip()
        if "```json" in raw_text:
            raw_text = raw_text.split("```json")[1].split("```")[0].strip()
        elif "```" in raw_text:
            raw_text = raw_text.split("```")[1].split("```")[0].strip()
            
        scenes = json.loads(raw_text)
        print(f"  ✅ Successfully planned {len(scenes)} time-synchronized scenes covering {len(scenes)*6}s!")
        return scenes
    except Exception as e:
        print(f"⚠️ Error planning storyboard: {e}")
        # Fallback scene generator
        scenes = []
        for i in range(num_scenes_needed):
            s_time = i * 6.0
            e_time = (i + 1) * 6.0
            scenes.append({
                "id": f"scene_{i+1:02d}",
                "scene_num": i + 1,
                "start_time": s_time,
                "end_time": e_time,
                "lyric_segment": f"Music and fun section {i+1}",
                "counted_number": None,
                "animal_or_subject": "Farm Animals",
                "action": "Joyful dancing and waving",
                "veo_prompt": f"Cute 3D Pixar cartoon animals and Barnaby the Bear dancing happily on a sunny green cartoon farm, bright colorful flowers, 4k CGI animation."
            })
        return scenes
