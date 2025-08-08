import os
import yt_dlp
import requests
import uuid
import sys
import json
import re

DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')
os.makedirs(DATA_DIR, exist_ok=True)

def parse_vtt_to_json(vtt_text):
    # Remove header lines
    lines = [l for l in vtt_text.splitlines() if l and not l.startswith(('WEBVTT', 'NOTE'))]
    segments = []
    i = 0
    while i < len(lines):
        # Look for timecode line
        if re.match(r"\d{2}:\d{2}:\d{2}\.\d{3} --> ", lines[i]):
            times = lines[i].split(' --> ')
            start = times[0].strip()
            end = times[1].split(' ')[0].strip()  # Remove any extra after end time
            i += 1
            text_lines = []
            while i < len(lines) and not re.match(r"\d{2}:\d{2}:\d{2}\.\d{3} --> ", lines[i]):
                text_lines.append(lines[i])
                i += 1
            text = ' '.join(text_lines).strip()
            if text:
                segments.append({"start": start, "end": end, "text": text})
        else:
            i += 1
    return segments

def main(youtube_link):
    url = f'https://www.youtube.com/watch?v={youtube_link}' if 'youtube.com' not in youtube_link else youtube_link

    cookies_path = os.path.join(os.path.dirname(__file__), 'cookies.txt')

    ydl_opts = {
        'skip_download': True,
        'writesubtitles': True,
        'writeautomaticsub': True,
        'subtitlesformat': 'vtt',
        'subtitleslangs': ['en'],
        'cookies': cookies_path if os.path.exists(cookies_path) else None
    }
    # Remove None value if cookies.txt does not exist
    ydl_opts = {k: v for k, v in ydl_opts.items() if v is not None}

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            video_id = info['id']
            subs = info.get('subtitles') or info.get('automatic_captions')
            if subs and 'en' in subs:
                vtt_url = subs['en'][0]['url']
                response = requests.get(vtt_url)
                try:
                    transcript_json = response.json()
                except ValueError:
                    vtt = response.text
                    transcript_json = None
                sentences = []
                full_text = ''
                if transcript_json and 'events' in transcript_json:
                    for event in transcript_json['events']:
                        if 'segs' in event:
                            sentence = ''.join(seg['utf8'] for seg in event['segs'] if 'utf8' in seg)
                            if sentence.strip():
                                sentences.append({
                                    'start': event.get('tStartMs', 0),
                                    'duration': event.get('dDurationMs', 0),
                                    'sentence': sentence.strip()
                                })
                    full_text = ' '.join(s['sentence'] for s in sentences)
                elif not transcript_json:
                    segments = parse_vtt_to_json(vtt)
                    for seg in segments:
                        sentences.append({
                            'start': seg.get('start', ''),
                            'duration': '',
                            'sentence': seg.get('text', '')
                        })
                    full_text = ' '.join(s['sentence'] for s in sentences)
                if sentences:
                    result = {
                        "video_id": info['id'],
                        "title": info.get('title'),
                        "sentences": sentences,
                        "full_text": full_text
                    }
                    print(json.dumps(result, ensure_ascii=False, indent=2))
                    return
                else:
                    out_path = os.path.join(DATA_DIR, f"{info['id']}_transcript.json")
                    with open(out_path, 'w', encoding='utf-8') as f:
                        json.dump(transcript_json, f, ensure_ascii=False, indent=2)
                    print(f"Transcript saved to {out_path}")
                    return

        base_path = os.path.join(DATA_DIR, video_id)
        ydl_opts_video = {
            'format': 'bestvideo+bestaudio/best',
            'outtmpl': base_path,
            'quiet': True,
            'noplaylist': True,
            'cookies': cookies_path if os.path.exists(cookies_path) else None
        }
        ydl_opts_video = {k: v for k, v in ydl_opts_video.items() if v is not None}

        with yt_dlp.YoutubeDL(ydl_opts_video) as ydl:
            ydl.download([url])

        # Find the actual downloaded file (with extension)
        import glob
        video_files = glob.glob(base_path + ".*")
        if not video_files:
            print(f"No video file found for base path {base_path}")
            return
        video_path = video_files[0]
        print(f"Video saved to {video_path}")

        # Convert to mp3 using ffmpeg
        audio_path = video_path.rsplit('.', 1)[0] + '.mp3'
        import subprocess
        ffmpeg_cmd = [
            'ffmpeg', '-y', '-i', video_path, '-vn', '-acodec', 'libmp3lame', '-ab', '192k', audio_path
        ]
        subprocess.run(ffmpeg_cmd, check=True)
        print(f"Audio saved to {audio_path}")
        return

    except Exception as e:
        print(f'Error: {str(e)}')
        sys.exit(1)

if __name__ == '__main__':
    main('https://www.youtube.com/watch?v=822gBEAAD1I')
