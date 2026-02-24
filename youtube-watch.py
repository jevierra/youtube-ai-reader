#!/usr/bin/env python3
"""
YouTube Video Watcher — Extract frames + transcript for AI agent consumption.

Downloads a YouTube video, extracts frames at regular intervals,
optionally grabs the transcript, then deletes the video file.
Agents can then "watch" the video by reading the frames as images.

Usage:
    python youtube-watch.py <URL>
    python youtube-watch.py <URL> --interval 10
    python youtube-watch.py <URL> --interval 30 --no-transcript
    python youtube-watch.py <URL> --keep-video
    python youtube-watch.py <URL> --output /path/to/output

Install:
    brew install yt-dlp ffmpeg
    pip install youtube-transcript-api

Examples:
    python youtube-watch.py https://www.youtube.com/watch?v=dQw4w9WgXcQ
    python youtube-watch.py dQw4w9WgXcQ --interval 15
    python youtube-watch.py dQw4w9WgXcQ --interval 5 --keep-video
"""

import sys
import os
import re
import subprocess
import shutil
import json
import argparse
from pathlib import Path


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


def get_video_info(url_or_id):
    """Get video title and duration using yt-dlp."""
    result = subprocess.run(
        ['yt-dlp', '--print', '%(title)s\n%(duration)s', '--no-download', url_or_id],
        capture_output=True, text=True
    )
    if result.returncode != 0:
        print(f'Error getting video info: {result.stderr}')
        return None, None
    lines = result.stdout.strip().split('\n')
    title = lines[0] if len(lines) > 0 else 'unknown'
    duration = int(lines[1]) if len(lines) > 1 and lines[1].isdigit() else 0
    return title, duration


def download_video(url_or_id, output_path):
    """Download video using yt-dlp."""
    result = subprocess.run(
        ['yt-dlp', '-f', 'best[height<=720]', '-o', str(output_path), url_or_id],
        capture_output=True, text=True
    )
    if result.returncode != 0:
        print(f'Error downloading: {result.stderr}')
        return False
    return True


def extract_frames(video_path, output_dir, interval):
    """Extract frames at interval using ffmpeg."""
    output_dir.mkdir(parents=True, exist_ok=True)
    pattern = str(output_dir / 'frame_%04d.jpg')
    result = subprocess.run(
        ['ffmpeg', '-i', str(video_path), '-vf', f'fps=1/{interval}',
         '-q:v', '2', '-y', pattern],
        capture_output=True, text=True
    )
    if result.returncode != 0:
        print(f'Error extracting frames: {result.stderr[:500]}')
        return 0

    frames = sorted(output_dir.glob('frame_*.jpg'))
    return len(frames)


def get_transcript(video_id):
    """Fetch transcript if available."""
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
        api = YouTubeTranscriptApi()
        transcript = api.fetch(video_id)
        lines = []
        for entry in transcript:
            text = entry.text.strip()
            if not text:
                continue
            ts = format_timestamp(entry.start)
            lines.append(f'[{ts}] {text}')
        return '\n'.join(lines)
    except ImportError:
        print('youtube-transcript-api not installed — skipping transcript.')
        return None
    except Exception as e:
        print(f'Transcript not available: {e}')
        return None


def format_timestamp(seconds):
    """Convert seconds to HH:MM:SS or MM:SS."""
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    if h > 0:
        return f'{h}:{m:02d}:{s:02d}'
    return f'{m}:{s:02d}'


def write_manifest(output_dir, video_id, title, duration, interval, frame_count, has_transcript):
    """Write a manifest file so agents know what they're looking at."""
    manifest = {
        'video_id': video_id,
        'title': title,
        'duration_seconds': duration,
        'duration_human': format_timestamp(duration),
        'frame_interval_seconds': interval,
        'frame_count': frame_count,
        'has_transcript': has_transcript,
        'url': f'https://www.youtube.com/watch?v={video_id}',
        'frames_dir': 'frames/',
        'transcript_file': 'transcript.txt' if has_transcript else None,
        'usage': 'Read frames as images sequentially. Each frame is ~{interval}s apart. '
                 'Pair with transcript for full context.'.format(interval=interval),
    }
    manifest_path = output_dir / 'manifest.json'
    with open(manifest_path, 'w') as f:
        json.dump(manifest, f, indent=2)
    return manifest_path


def main():
    parser = argparse.ArgumentParser(description='YouTube Video Watcher — frames + transcript for AI agents')
    parser.add_argument('url', help='YouTube URL or video ID')
    parser.add_argument('--interval', type=int, default=15,
                        help='Seconds between frame captures (default: 15)')
    parser.add_argument('--no-transcript', action='store_true',
                        help='Skip transcript extraction')
    parser.add_argument('--keep-video', action='store_true',
                        help='Keep the downloaded video file (default: delete)')
    parser.add_argument('--output', type=str, default=None,
                        help='Output directory (default: ./watch-<video_id>/)')
    args = parser.parse_args()

    # Verify tools
    for tool in ['yt-dlp', 'ffmpeg']:
        if not shutil.which(tool):
            print(f'Error: {tool} not found. Install with: brew install {tool}')
            sys.exit(1)

    video_id = extract_video_id(args.url)
    print(f'Video ID: {video_id}')

    # Get info
    print('Fetching video info...')
    title, duration = get_video_info(args.url)
    if title:
        print(f'Title: {title}')
    if duration:
        print(f'Duration: {format_timestamp(duration)}')
        expected_frames = duration // args.interval
        print(f'Expected frames at {args.interval}s interval: ~{expected_frames}')

    # Set up output
    output_dir = Path(args.output) if args.output else Path(f'watch-{video_id}')
    output_dir.mkdir(parents=True, exist_ok=True)
    frames_dir = output_dir / 'frames'

    # Download
    video_path = output_dir / f'{video_id}.mp4'
    print(f'\nDownloading video...')
    if not download_video(args.url, video_path):
        # yt-dlp might add an extension
        candidates = list(output_dir.glob(f'{video_id}.*'))
        candidates = [c for c in candidates if c.suffix in ('.mp4', '.mkv', '.webm')]
        if candidates:
            video_path = candidates[0]
        else:
            print('Download failed.')
            sys.exit(1)

    print(f'Saved: {video_path} ({video_path.stat().st_size / 1024 / 1024:.1f} MB)')

    # Extract frames
    print(f'\nExtracting frames every {args.interval}s...')
    frame_count = extract_frames(video_path, frames_dir, args.interval)
    print(f'Extracted: {frame_count} frames')

    # Transcript
    has_transcript = False
    if not args.no_transcript:
        print('\nFetching transcript...')
        transcript = get_transcript(video_id)
        if transcript:
            transcript_path = output_dir / 'transcript.txt'
            with open(transcript_path, 'w') as f:
                f.write(transcript)
            print(f'Transcript saved: {len(transcript)} chars, {len(transcript.splitlines())} lines')
            has_transcript = True

    # Manifest
    manifest_path = write_manifest(output_dir, video_id, title, duration,
                                    args.interval, frame_count, has_transcript)

    # Clean up video
    if not args.keep_video:
        video_path.unlink()
        print(f'\nVideo file deleted (frames retained).')

    # Summary
    print(f'\n{"="*60}')
    print(f'READY — {output_dir}/')
    print(f'{"="*60}')
    print(f'  Frames:     {frames_dir}/ ({frame_count} images)')
    if has_transcript:
        print(f'  Transcript: {output_dir}/transcript.txt')
    print(f'  Manifest:   {manifest_path}')
    print(f'\nAny agent can now "watch" this video by reading the frames.')


if __name__ == '__main__':
    main()
