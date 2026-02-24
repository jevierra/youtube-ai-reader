# YouTube AI Reader

**Let AI agents read and watch YouTube videos.**

Two Python tools that convert YouTube videos into formats AI agents can actually consume — plain text transcripts and sequential image frames.

---

## The Problem

AI agents can't watch YouTube videos. They can't click play, they can't listen to audio, and they can't process video streams. But they *can* read text and look at images. These tools bridge that gap.

**`youtube-transcript.py`** — Pulls the transcript from any YouTube video as plain text. No API key. No video download. Fast.

**`youtube-watch.py`** — Downloads the video, extracts frames at regular intervals, grabs the transcript, then deletes the video file. Your agent gets a folder of sequential images paired with timestamped text — enough to understand what happened in the video.

---

## When to Use Which

| Scenario | Tool | Why |
|----------|------|-----|
| Video is a talk, podcast, or interview | `youtube-transcript.py` | Words are what matter — skip the frames |
| Video is a tutorial, demo, or presentation | `youtube-watch.py` | You need to see what's on screen |
| You need it fast with minimal dependencies | `youtube-transcript.py` | One pip install, instant results |
| Your agent needs full visual context | `youtube-watch.py` | Frames + transcript together |

---

## Install

### Transcript only (minimal)

```bash
pip install youtube-transcript-api
```

### Full video watcher

```bash
brew install yt-dlp ffmpeg    # macOS
pip install youtube-transcript-api
```

<details>
<summary>Linux install</summary>

```bash
sudo apt install ffmpeg
pip install yt-dlp youtube-transcript-api
```

</details>

---

## Usage

### Get a transcript

```bash
# Print to terminal
python youtube-transcript.py https://www.youtube.com/watch?v=VIDEO_ID

# With timestamps
python youtube-transcript.py VIDEO_ID --timestamps

# Save to file
python youtube-transcript.py VIDEO_ID --save

# Both
python youtube-transcript.py VIDEO_ID --timestamps --save
```

**Output (terminal):**
```
Welcome to another episode
Things are a bit different around here
For one thing Claude Code has totally taken over my life
```

**Output (with `--timestamps`):**
```
[0:00] Welcome to another episode
[0:02] Things are a bit different around here
[0:05] For one thing Claude Code has totally taken over my life
```

**Output (with `--save`):**
```
transcripts/transcript-VIDEO_ID.txt
```

### Watch a video (frames + transcript)

```bash
# Default: 1 frame every 15 seconds
python youtube-watch.py https://www.youtube.com/watch?v=VIDEO_ID

# More frames (every 5 seconds)
python youtube-watch.py VIDEO_ID --interval 5

# Fewer frames (every 30 seconds)
python youtube-watch.py VIDEO_ID --interval 30

# Keep the video file
python youtube-watch.py VIDEO_ID --keep-video

# Custom output directory
python youtube-watch.py VIDEO_ID --output ./my-video/
```

**Output structure:**
```
watch-VIDEO_ID/
├── frames/
│   ├── frame_0001.jpg      # Frame at 0:00
│   ├── frame_0002.jpg      # Frame at 0:15
│   ├── frame_0003.jpg      # Frame at 0:30
│   └── ...
├── transcript.txt           # Timestamped transcript
└── manifest.json            # Metadata for agent consumption
```

**The video file is deleted after frame extraction** (unless `--keep-video` is passed). Only the frames and transcript remain.

---

## For AI Agents

This is built specifically for AI agent workflows. Here's how to consume the output:

### Transcript consumption

The transcript is plain text, one line per caption segment. With `--timestamps`, each line is prefixed with `[MM:SS]`. Read it directly — no parsing required.

```python
# In your agent pipeline
transcript = open('transcripts/transcript-VIDEO_ID.txt').read()
# Feed to your LLM as context
```

### Video consumption (frames + transcript)

The manifest tells your agent everything it needs:

```json
{
  "video_id": "VIDEO_ID",
  "title": "Video Title",
  "duration_seconds": 1423,
  "duration_human": "23:43",
  "frame_interval_seconds": 15,
  "frame_count": 95,
  "has_transcript": true,
  "url": "https://www.youtube.com/watch?v=VIDEO_ID",
  "frames_dir": "frames/",
  "transcript_file": "transcript.txt",
  "usage": "Read frames as images sequentially. Each frame is ~15s apart. Pair with transcript for full context."
}
```

**Agent workflow:**
1. Read `manifest.json` to understand the video
2. Read `transcript.txt` for the full dialogue
3. Read frames as images sequentially — each frame is N seconds apart
4. Combine visual and text context to understand the video

### Claude Code / Cursor / AI coding agents

These tools work directly in AI coding agent workflows:

```bash
# Agent grabs a transcript to answer a question about a video
python youtube-transcript.py VIDEO_ID --timestamps --save
# Agent reads the saved file and has full video context

# Agent needs to see what a tutorial demonstrates
python youtube-watch.py VIDEO_ID --interval 10
# Agent reads frames as images + transcript for complete understanding
```

### MCP / Tool Use integration

Both scripts return clean exit codes and structured output, making them straightforward to wrap as tools in MCP servers or function-calling pipelines.

---

## How It Works

**`youtube-transcript.py`** uses the `youtube-transcript-api` library to fetch YouTube's auto-generated or manually uploaded captions. No video download, no API key, no authentication. Works with any public video that has captions available.

**`youtube-watch.py`** uses `yt-dlp` to download the video (capped at 720p to save bandwidth), `ffmpeg` to extract frames at the specified interval, and `youtube-transcript-api` for the transcript. The video file is deleted after processing — you keep only the frames and text.

---

## Flags Reference

### youtube-transcript.py

| Flag | Short | Description |
|------|-------|-------------|
| `--timestamps` | `-t` | Prefix each line with `[MM:SS]` timestamp |
| `--save` | `-s` | Save to `transcripts/transcript-VIDEO_ID.txt` |

### youtube-watch.py

| Flag | Description | Default |
|------|-------------|---------|
| `--interval N` | Seconds between frame captures | 15 |
| `--no-transcript` | Skip transcript extraction | Off |
| `--keep-video` | Don't delete the video file after extracting frames | Off |
| `--output DIR` | Custom output directory | `./watch-VIDEO_ID/` |

---

## Requirements

- **Python 3.7+**
- **youtube-transcript-api** — transcript extraction (both tools)
- **yt-dlp** — video download (watch tool only)
- **ffmpeg** — frame extraction (watch tool only)

---

## Why This Exists

AI agents are increasingly capable but still can't natively consume video content. YouTube is the largest repository of tutorials, talks, demos, and educational content in the world. These tools make that content accessible to any AI agent pipeline — whether you're building with Claude Code, Cursor, OpenAI Agents, or your own framework.

The transcript tool is zero-cost and instant. The watch tool adds visual context for videos where seeing the screen matters. Both produce clean, structured output that any LLM can parse without additional processing.

---

## License

MIT — use it, modify it, build on it.

---

*Built by [Jeff Vierra](https://github.com/jevierra) — Solutions Architect, AI Workforce Designer.*
