# Autonomous AI YouTube Content & Animation Pipeline

![Python](https://img.shields.io/badge/Python-3.11%2B-blue.svg)
![AI Models](https://img.shields.io/badge/AI%20Models-Gemini%20Flash%20%7C%20Lyria%20Pro%20%7C%20VEO%20Lite-orange.svg)
![YouTube API](https://img.shields.io/badge/YouTube%20Data%20API-v3-red.svg)
![FFmpeg](https://img.shields.io/badge/Render-FFmpeg%20%2F%20Edge--TTS-green.svg)
![Automation](https://img.shields.io/badge/Scheduling-Autonomous%20Cron-purple.svg)

An end-to-end autonomous multi-model generative AI system designed to script, direct, voice, score, animate, render, and publish high-quality educational videos and vertical Shorts directly to YouTube without human intervention.

---

## 🌟 Key Capabilities

- **Autonomous Storyboard & Lyric Generation:** Generates multi-scene educational narratives, rhyming sing-alongs, and scene-by-scene prompts using Google Gemini models.
- **Generative AI Visual Synthesis:** Orchestrates AI video rendering engines (Google VEO Lite) with zero-freeze clip transitions, consistent character design, and 3D CGI cartoon aesthetics.
- **AI Music Scoring & Audio Engineering:** Synthesizes custom background music and vocals using Gemini Lyria 3 Pro and Edge-TTS with phonetic SSML pacing.
- **Dynamic Lyric Subtitle Synchronization:** Automatically burns synchronized, animated karaoke-style text captions with precise millisecond-level word timing.
- **Automated Video QA Engine:** Validates audio-visual synchronicity, aspect ratios (16:9 widescreen and 9:16 vertical Shorts), loudness thresholds, and duration bounds prior to publication.
- **Direct YouTube v3 API Publishing:** Automates channel branding overlays (10-second intro bumpers, outro cards, end screens), SEO metadata generation (tags, descriptions, titles), COPPA compliance flags, and scheduled uploads via OAuth2.

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                 Cron Scheduler / Orchestrator               │
└──────────────────────────────┬──────────────────────────────┘
                               │
            ┌──────────────────┴──────────────────┐
            ▼                                     ▼
┌───────────────────────────┐         ┌───────────────────────────┐
│ Long-Form Animation Pipe  │         │   Daily 9:16 Shorts Pipe  │
│ (kids_animation_pipeline) │         │  (daily_shorts_pipeline)  │
└─────────────┬─────────────┘         └─────────────┬─────────────┘
              │                                     │
              ├────────► AI Lyric / Prompt Engine ──┤ (Gemini)
              ├────────► AI Music Synthesis ────────┤ (Lyria 3 Pro)
              ├────────► Generative Video Clips ────┤ (VEO Lite)
              ├────────► Audio/Video FFmpeg Mux ────┤ (FFmpeg)
              └────────► Automated Video QA ────────┘ (video_qa_engine)
                               │
                               ▼
              ┌─────────────────────────────────────┐
              │ YouTube Data API v3 Auto-Publisher  │
              │ (Branding, SEO, Upload, Monitoring) │
              └─────────────────────────────────────┘
```

---

## 📂 Project Structure

```
.
├── kids_animation_pipeline.py   # Full 3D CGI long-form episode generator
├── daily_shorts_pipeline.py     # High-throughput 9:16 vertical shorts engine
├── song_storyboard_planner.py   # AI lyrical planning & visual prompt synthesizer
├── video_qa_engine.py           # Automated pre-publish visual/audio QA validator
├── upload_to_youtube.py         # YouTube Data API v3 upload & metadata manager
├── apply_branding_and_upload.py # Channel branding, intro/outro stitcher & publisher
├── pipeline_engine.py           # Core orchestration and execution engine
├── mux_video.py                 # FFmpeg stream multiplexing & subtitle burner
├── cgi_tech_pipeline.py         # Technical & educational animation pipeline
├── components/
│   └── branding.py              # Visual branding, intros, outros, and watermark overlays
├── topics.json                  # Topic backlog & scheduling registry
└── shorts_topics.json           # Vertical Shorts content queue
```

---

## 🚀 Setup & Installation

### 1. Prerequisites
- Python 3.11+
- FFmpeg installed and available in system `PATH`
- Google Cloud Project with YouTube Data API v3 and Gemini API enabled

### 2. Install Dependencies
```bash
python -m venv .venv
# On Windows:
.venv\Scripts\activate
# On Linux/macOS:
source .venv/bin/activate

pip install google-api-python-client google-auth-oauthlib google-auth-httplib2 edge-tts requests Pillow
```

### 3. Configure API Credentials
1. Place your Google OAuth 2.0 client secret file at the root as `client_secrets.json`.
2. Configure environment variables:
```bash
export GEMINI_API_KEY="your-gemini-api-key"
```

---

## 💻 Usage

### Run Long-Form Animation Pipeline:
```bash
python kids_animation_pipeline.py
```

### Run Vertical Shorts Pipeline:
```bash
python daily_shorts_pipeline.py
```

---

## 🛡️ License & Showcase
This project is engineered as an end-to-end demonstration of autonomous agentic workflows, MLOps, and multimodal generative AI engineering.
