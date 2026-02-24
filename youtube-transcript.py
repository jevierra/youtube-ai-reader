#!/usr/bin/env python3
"""
YouTube Transcript Grabber
Pulls transcripts from YouTube videos. No API key needed.

Usage:
    python youtube-transcript.py <URL_or_VIDEO_ID>
    python youtube-transcript.py <URL_or_VIDEO_ID> --save
    python youtube-transcript.py <URL_or_VIDEO_ID> --timestamps

Install:
    pip install youtube-transcript-api

Examples:
    python youtube-transcript.py https://www.youtube.com/watch?v=dQw4w9WgXcQ
    python youtube-transcript.py dQw4w9WgXcQ --save
    python youtube-transcript.py dQw4w9WgXcQ --timestamps
"""

import sys
import re
from pathlib import Path
from youtube_transcript_api import YouTubeTranscriptApi


def extract_video_id(url_or_id):
    """Extract video ID from a YouTube URL or return as-is if already an ID."""
    patterns = [
        r'(?:v=|/v/|youtu\.be/)([a-zA-Z0-9_-]{11})',
        r'^([a-zA-Z0-9_-]{11})$',
    ]
    for p in patterns:
        match = re.search(p, url_or_id)
        if match:
            return match.group(1)
    return url_or_id


def format_timestamp(seconds):
    """Convert seconds to HH:MM:SS or MM:SS."""
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    if h > 0:
        return f'{h}:{m:02d}:{s:02d}'
    return f'{m}:{s:02d}'


def get_transcript(video_id, with_timestamps=False):
    """Fetch and format transcript."""
    api = YouTubeTranscriptApi()
    transcript = api.fetch(video_id)

    lines = []
    for entry in transcript:
        text = entry.text.strip()
        if not text:
            continue
        if with_timestamps:
            ts = format_timestamp(entry.start)
            lines.append(f'[{ts}] {text}')
        else:
            lines.append(text)

    return '\n'.join(lines)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    url_or_id = sys.argv[1]
    flags = sys.argv[2:]
    with_timestamps = '--timestamps' in flags or '-t' in flags
    save_file = '--save' in flags or '-s' in flags

    video_id = extract_video_id(url_or_id)
    print(f'Fetching transcript for: {video_id}\n')

    try:
        text = get_transcript(video_id, with_timestamps)
    except Exception as e:
        print(f'Error: {e}')
        sys.exit(1)

    if save_file:
        transcript_dir = Path('transcripts')
        transcript_dir.mkdir(parents=True, exist_ok=True)
        filepath = transcript_dir / f'transcript-{video_id}.txt'
        with open(filepath, 'w') as f:
            f.write(text)
        print(f'Saved to: {filepath}')
        print(f'Length: {len(text)} chars, {len(text.splitlines())} lines')
    else:
        print(text)


if __name__ == '__main__':
    main()
