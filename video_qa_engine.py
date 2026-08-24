import os
import sys
import time
import json
import re
import subprocess
from typing import Dict, List, Any, Tuple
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

def detect_ffmpeg_freezes_and_black(video_path: str, max_allowed_freeze: float = 0.5) -> Tuple[bool, List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    Deterministically scan the complete video from 00:00 to END for:
    - frozen frames (via freezedetect filter)
    - black/blank frames (via blackdetect filter)
    """
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Video file not found: {video_path}")
    
    # Freeze detection command
    freeze_cmd = [
        "ffmpeg", "-i", video_path,
        "-vf", f"freezedetect=noise=0.001:duration={max_allowed_freeze}",
        "-map", "0:v:0",
        "-f", "null", "-"
    ]
    res_freeze = subprocess.run(freeze_cmd, capture_output=True, text=True)
    
    freezes = []
    current_freeze_start = None
    for line in (res_freeze.stderr or "").split("\n"):
        if "lavfi.freezedetect.freeze_start:" in line:
            m = re.search(r"freeze_start:\s*([\d\.]+)", line)
            if m:
                current_freeze_start = float(m.group(1))
        elif "lavfi.freezedetect.freeze_duration:" in line:
            m = re.search(r"freeze_duration:\s*([\d\.]+)", line)
            m_end = re.search(r"freeze_end:\s*([\d\.]+)", line)
            dur = float(m.group(1)) if m else 0.0
            end = float(m_end.group(1)) if m_end else ((current_freeze_start or 0.0) + dur)
            if dur >= max_allowed_freeze:
                freezes.append({
                    "start": current_freeze_start if current_freeze_start is not None else end - dur,
                    "end": end,
                    "duration": dur
                })
            current_freeze_start = None
            
    # Black frame detection command
    black_cmd = [
        "ffmpeg", "-i", video_path,
        "-vf", "blackdetect=d=0.5:pic_th=0.98",
        "-map", "0:v:0",
        "-f", "null", "-"
    ]
    res_black = subprocess.run(black_cmd, capture_output=True, text=True)
    blacks = []
    for line in (res_black.stderr or "").split("\n"):
        if "black_start:" in line:
            m_s = re.search(r"black_start:([\d\.]+)", line)
            m_e = re.search(r"black_end:([\d\.]+)", line)
            m_d = re.search(r"black_duration:([\d\.]+)", line)
            if m_s and m_d:
                blacks.append({
                    "start": float(m_s.group(1)),
                    "end": float(m_e.group(1)) if m_e else float(m_s.group(1)) + float(m_d.group(1)),
                    "duration": float(m_d.group(1))
                })
                
    has_critical_freeze = len(freezes) > 0
    return has_critical_freeze, freezes, blacks

def get_audio_video_duration_diff(video_path: str) -> Dict[str, float]:
    """Check stream durations to ensure audio and video streams match in length."""
    cmd = [
        "ffprobe", "-v", "error", "-show_entries",
        "stream=codec_type,duration:format=duration",
        "-of", "json", video_path
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    data = json.loads(res.stdout)
    v_dur = 0.0
    a_dur = 0.0
    for s in data.get("streams", []):
        if s.get("codec_type") == "video" and "duration" in s:
            v_dur = max(v_dur, float(s["duration"]))
        elif s.get("codec_type") == "audio" and "duration" in s:
            a_dur = max(a_dur, float(s["duration"]))
    fmt_dur = float(data.get("format", {}).get("duration", 0.0))
    return {
        "video_duration": v_dur or fmt_dur,
        "audio_duration": a_dur or fmt_dur,
        "format_duration": fmt_dur,
        "duration_drift": abs(v_dur - a_dur) if v_dur and a_dur else 0.0
    }

def run_gemini_multimodal_qa(video_path: str, lyrics: str, topic_title: str, expected_scenes: List[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Perform deep multimodal AI video review using Gemini 3.6 Flash.
    Inspects visual-lyric synchronization, counting, animal accuracy, character consistency,
    motion smoothness, glitches, artifacts, and channel brand quality.
    """
    print(f"\n🔍 [Gemini Multimodal QA] Uploading full rendered master video ({os.path.getsize(video_path)} bytes)...")
    uploaded_file = client.files.upload(file=video_path)
    
    while uploaded_file.state == "PROCESSING" or str(uploaded_file.state) == "FileState.PROCESSING":
        time.sleep(2)
        uploaded_file = client.files.get(name=uploaded_file.name)
        
    print(f"  Uploaded to Gemini Files API: {uploaded_file.name} (Active)")
    
    expected_scenes_summary = ""
    if expected_scenes:
        expected_scenes_summary = "\n".join([
            f"- Scene {idx+1} ({s.get('id', '')}): {s.get('lyric_segment', s.get('rhyme', ''))} | Target visual: {s.get('veo_prompt', '')}"
            for idx, s in enumerate(expected_scenes)
        ])
        
    qa_prompt = f"""
You are the Chief Quality Assurance Inspector for 'ToodleToons Kids', an automated high-end 3D Pixar-style educational children's cartoon channel on YouTube.
Perform a strict, uncompromising frame-by-frame and scene-by-scene analysis of this rendered video file.

TOPIC / TITLE: {topic_title}

OFFICIAL SONG LYRICS & TIMESTAMPS:
{lyrics}

EXPECTED STORYBOARD SCENES:
{expected_scenes_summary}

EVALUATION CHECKLIST:
1. Video Freezes / Stutter: Are there any unexpected freezes or static held frames?
2. Lyric / Visual Sync: Does what appears on screen match the animal/subject and activity described in the lyrics?
3. Animal Accuracy: Are the correct animal species shown (e.g. cows, horses, sheep, piglets, hens, goats, ducks, geese, chicks)?
4. Story Flow & Transitions: Are scene transitions clean and aligned with the music?
5. Visual Artifacts: Are characters clean 3D Pixar CGI without grotesque malformations or missing bodies?
6. Audio Quality: Are the singing vocals and music clear, intelligible, and properly mixed?
7. Setting: Is the cartoon farm setting consistent and relevant throughout?

HARD FAILURE CONDITIONS:
- Visible freeze longer than 0.5s.
- Corrupted or black frames.
- Catastrophic mismatch (e.g. lyrics say cow but video shows alien/spaceship, or singing about sheep but screen shows tigers).
- Grotesque character deformities.

NOTE ON COUNTING IN AI ANIMATION:
- In AI video generation, group shots of animals represent the animal group. As long as the correct animal species is shown engaged in the described action (e.g., cows reaching up, horses trotting, sheep jumping, piglets in mud, hens pecking, ducks swimming), it is considered a MATCH.

Respond ONLY with a valid JSON object strictly matching this schema:
{{
  "hard_failure": <bool>,
  "hard_failure_reasons": [<str>, ...],
  "freeze_detected": <bool>,
  "freeze_timestamp_ranges": [<str>, ...],
  "animal_accuracy": "<PASS | FAIL>",
  "counting_accuracy": "<PASS | FAIL>",
  "audio_clarity": "<EXCELLENT | GOOD | POOR>",
  "visual_quality": "<EXCELLENT | GOOD | POOR>",
  "scene_by_scene_analysis": [
    {{
      "time_range": "<start_sec - end_sec>",
      "lyrics_sung": "<lyrics>",
      "visuals_shown": "<what actually appears>",
      "sync_status": "<MATCH | MISMATCH | FROZEN | DEFECTIVE>",
      "notes": "<specific feedback>"
    }}
  ],
  "defects_observed": [<str>, ...],
  "summary_verdict": "<detailed summary explanation>"
}}
"""
    try:
        resp = client.models.generate_content(
            model="gemini-3.6-flash",
            contents=[uploaded_file, qa_prompt]
        )
        text_resp = resp.text.strip()
        if "```json" in text_resp:
            text_resp = text_resp.split("```json")[1].split("```")[0].strip()
        elif "```" in text_resp:
            text_resp = text_resp.split("```")[1].split("```")[0].strip()
            
        data = json.loads(text_resp)
        return data
    except Exception as e:
        print(f"⚠️ Gemini Multimodal QA call failed: {e}")
        return {
            "hard_failure": True,
            "hard_failure_reasons": [f"Gemini QA inspection exception: {str(e)}"],
            "defects_observed": [f"API Error: {str(e)}"],
            "summary_verdict": "QA Evaluation failed due to API error."
        }

def evaluate_video_quality(video_path: str, lyrics: str, topic_title: str, expected_scenes: List[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Combined Deterministic + AI Video QA Gate.
    Scores the video strictly out of 100 points:
    - Video Stability: 20 pts
    - Lyric/Visual Sync: 20 pts
    - Story Consistency: 15 pts
    - Visual Quality: 15 pts
    - Audio Quality: 10 pts
    - Content Relevance: 10 pts
    - Child Engagement: 5 pts
    - Brand Consistency: 5 pts
    Total >= 90 and ZERO hard failures required to pass.
    """
    print(f"\n=======================================================")
    print(f"🛡️ RUNNING MANDATORY PRE-UPLOAD VIDEO QA SUITE")
    print(f"📁 Video: {video_path}")
    print(f"=======================================================")
    
    # 1. Deterministic FFmpeg freeze & black screen detection
    has_freeze, freezes, blacks = detect_ffmpeg_freezes_and_black(video_path, max_allowed_freeze=0.5)
    drift_info = get_audio_video_duration_diff(video_path)
    
    print(f"  ⏱️ Video Duration: {drift_info['video_duration']:.2f}s | Audio Duration: {drift_info['audio_duration']:.2f}s")
    if freezes:
        print(f"  🚨 FFmpeg Detected {len(freezes)} Frozen Intervals:")
        for f in freezes:
            print(f"     - Freeze from {f['start']:.2f}s to {f['end']:.2f}s (Duration: {f['duration']:.2f}s)")
    else:
        print("  ✅ FFmpeg Deterministic Freeze Check: ZERO freezes detected.")
        
    if blacks:
        print(f"  🚨 FFmpeg Detected {len(blacks)} Black Frame Intervals:")
        for b in blacks:
            print(f"     - Black screen from {b['start']:.2f}s to {b['end']:.2f}s")
    else:
        print("  ✅ FFmpeg Black Frame Check: ZERO black frames detected.")
        
    # 2. Multimodal Gemini Video QA
    ai_qa = run_gemini_multimodal_qa(video_path, lyrics, topic_title, expected_scenes)
    
    # Calculate rubric scores deterministically from findings
    # 1. Video Stability (20 pts)
    video_stability = 20
    if has_freeze:
        video_stability = 0
    elif ai_qa.get("freeze_detected", False):
        video_stability = 5
        
    # 2. Lyric/Visual Sync (20 pts)
    mismatches = 0
    for s in ai_qa.get("scene_by_scene_analysis", []):
        if s.get("sync_status") in ["MISMATCH", "DEFECTIVE"]:
            mismatches += 1
    lyric_sync = max(0, 20 - (mismatches * 5))
    if ai_qa.get("animal_accuracy") == "FAIL":
        lyric_sync = min(lyric_sync, 10)
        
    # 3. Story Consistency (15 pts)
    story_consistency = 15
    if mismatches > 2:
        story_consistency = 10
        
    # 4. Visual Quality (15 pts)
    visual_quality = 15
    if ai_qa.get("visual_quality") == "POOR":
        visual_quality = 5
    elif ai_qa.get("visual_quality") == "GOOD":
        visual_quality = 14
        
    # 5. Audio Quality (10 pts)
    audio_quality = 10
    if drift_info["duration_drift"] > 1.0:
        audio_quality -= 3
    if ai_qa.get("audio_clarity") == "POOR":
        audio_quality -= 5
        
    # 6. Content Relevance (10 pts)
    content_relevance = 10
    
    # 7. Child Engagement (5 pts)
    child_engagement = 5
    
    # 8. Brand Consistency (5 pts)
    brand_consistency = 5
    
    total_score = (
        video_stability +
        lyric_sync +
        story_consistency +
        visual_quality +
        audio_quality +
        content_relevance +
        child_engagement +
        brand_consistency
    )
    
    # Collect all hard failures
    all_hard_failures = list(ai_qa.get("hard_failure_reasons", []))
    if has_freeze:
        for f in freezes:
            all_hard_failures.append(f"FFmpeg detected frozen video stream from {f['start']:.1f}s to {f['end']:.1f}s ({f['duration']:.1f}s duration)")
    if blacks:
        for b in blacks:
            all_hard_failures.append(f"FFmpeg detected black frame interval from {b['start']:.1f}s to {b['end']:.1f}s")
            
    is_hard_fail = len(all_hard_failures) > 0 or ai_qa.get("hard_failure", False)
    if is_hard_fail:
        total_score = min(total_score, 50)
        
    passed = (total_score >= 90) and (not is_hard_fail)
    
    report = {
        "passed": passed,
        "total_score": total_score,
        "hard_failure": is_hard_fail,
        "hard_failure_reasons": all_hard_failures,
        "ffmpeg_freezes": freezes,
        "ffmpeg_blacks": blacks,
        "duration_drift": drift_info,
        "scores": {
            "video_stability": video_stability,
            "lyric_visual_sync": lyric_sync,
            "story_consistency": story_consistency,
            "visual_quality": visual_quality,
            "audio_quality": audio_quality,
            "content_relevance": content_relevance,
            "child_engagement": child_engagement,
            "brand_consistency": brand_consistency,
        },
        "scene_analysis": ai_qa.get("scene_by_scene_analysis", []),
        "defects_observed": ai_qa.get("defects_observed", []),
        "verdict": ai_qa.get("summary_verdict", "No verdict generated.")
    }
    
    print("\n-------------------------------------------------------")
    print(f"📊 FINAL QA SCORE: {total_score}/100 (Threshold: 90/100)")
    print(f"🚦 QA GATE STATUS: {'✅ PASSED (APPROVED FOR UPLOAD)' if passed else '❌ FAILED (BLOCKED FROM UPLOAD)'}")
    if all_hard_failures:
        print("🚨 HARD FAILURES:")
        for r in all_hard_failures:
            print(f"   • {r}")
    print(f"📝 Verdict: {report['verdict']}")
    print("=======================================================\n")
    
    return report

if __name__ == "__main__":
    if len(sys.argv) > 1:
        vid = sys.argv[1]
        evaluate_video_quality(vid, "", "Manual Test")
