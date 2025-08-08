
import os
import yt_dlp
import requests
import uuid
import boto3
import json
import glob
import re
import subprocess
import logging
import random

# AWS S3 setup
S3_BUCKET = 'yt-data-storage-dump'
s3 = boto3.client('s3')

# Logging setup
logger = logging.getLogger()
logger.setLevel(logging.INFO)

def get_random_proxy():
    """Get a random proxy from environment variables"""
    proxies = []
    
    # Try to get proxies from PROXIES environment variable
    if 'PROXIES' in os.environ:
        proxies_str = os.environ['PROXIES']
        try:
            # Try to parse as JSON array first
            proxies = json.loads(proxies_str)
            logger.info(f"Loaded {len(proxies)} proxies from PROXIES environment variable")
        except json.JSONDecodeError:
            # If JSON parsing fails, try comma-separated string
            proxies = [proxy.strip() for proxy in proxies_str.split(',') if proxy.strip()]
            logger.info(f"Loaded {len(proxies)} proxies from comma-separated PROXIES string")

    # If no environment variables found, raise an exception
    if not proxies:
        raise Exception("No proxy environment variables found. Please set PROXIES environment variable (JSON array or comma-separated) or individual PROXY_1/PROXY_2 variables.")
    
    selected_proxy = random.choice(proxies)
    logger.info(f"Selected proxy: {selected_proxy}")
    return selected_proxy

CACHE_DIR = '/tmp/yt-dlp-cache'
FFMPEG_PATH = '/var/task/bin/ffmpeg'
AUDIO_BITRATE = '128k'
AUDIO_SAMPLE_RATE = '44100'


def parse_vtt_to_json(vtt_text):
    lines = [l for l in vtt_text.splitlines() if l and not l.startswith(('WEBVTT', 'NOTE'))]
    segments = []
    i = 0
    while i < len(lines):
        if re.match(r"\d{2}:\d{2}:\d{2}\.\d{3} --> ", lines[i]):
            times = lines[i].split(' --> ')
            start = times[0].strip()
            end = times[1].split(' ')[0].strip()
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


def get_video_metadata(url):
    """Extract video metadata including duration and view count"""
    try:
        proxy = get_random_proxy()
        logger.info(f"Getting video metadata using proxy: {proxy}")
        
        ydl_opts = {
            'skip_download': True,
            'proxy': proxy,
        }
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            
            metadata = {
                'video_id': info.get('id'),
                'title': info.get('title'),
                'duration': info.get('duration'),  # Duration in seconds
                'view_count': info.get('view_count'),
                'upload_date': info.get('upload_date'),
                'uploader': info.get('uploader'),
                'description': info.get('description', '')[:500],  # First 500 chars
                'thumbnail': info.get('thumbnail'),
                'like_count': info.get('like_count'),
                'comment_count': info.get('comment_count'),
                'channel': info.get('channel'),
                'channel_id': info.get('channel_id'),
                'duration_string': info.get('duration_string'),  # Human readable duration
                'upload_date_string': info.get('upload_date_string'),  # Human readable date
            }
            
            logger.info(f"Extracted metadata for video {metadata['video_id']}: duration={metadata['duration']}s, views={metadata['view_count']}")
            return metadata
            
    except Exception as e:
        logger.error(f"Error getting video metadata: {str(e)}")
        raise Exception(f"Failed to get video metadata: {str(e)}")

def extract_subtitles(url):
    try:
        random_proxy = get_random_proxy()
        logger.info(f"Extracting subtitles using proxy: {random_proxy}")
        
        ydl_opts = {
            'skip_download': True,
            'writesubtitles': True,
            'writeautomaticsub': True,
            'cachedir': CACHE_DIR,
            'subtitlesformat': 'vtt',
            'subtitleslangs': ['en'],
            'proxy': random_proxy,
        }
        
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
                    transcript_json = None
                    vtt = response.text
                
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
                    # Create metadata from the info we already have
                    metadata = {
                        'video_id': info.get('id'),
                        'title': info.get('title'),
                        'duration': info.get('duration'),
                        'view_count': info.get('view_count'),
                        'upload_date': info.get('upload_date'),
                        'uploader': info.get('uploader'),
                        'description': info.get('description', '')[:500],
                        'thumbnail': info.get('thumbnail'),
                        'like_count': info.get('like_count'),
                        'comment_count': info.get('comment_count'),
                        'channel': info.get('channel'),
                        'channel_id': info.get('channel_id'),
                        'duration_string': info.get('duration_string'),
                        'upload_date_string': info.get('upload_date_string'),
                    }
                    
                    logger.info(f"Extracted subtitles for video {video_id}: duration={metadata.get('duration')}s, views={metadata.get('view_count')}")
                    
                    return {
                        'video_id': video_id,
                        'title': info.get('title'),
                        'sentences': sentences,
                        'full_text': full_text,
                        'metadata': metadata
                    }
                else:
                    logger.warning(f"No subtitle sentences found for video {video_id}")
                    return None
            else:
                logger.warning(f"No English subtitles found for video {video_id}")
                return None
                
    except Exception as e:
        logger.error(f"Error in extract_subtitles: {str(e)}")
        raise Exception(f"Subtitle extraction failed: {str(e)}")

def extract_audio(url, video_id):
    base_path = f"/tmp/{video_id}"
    random_proxy = get_random_proxy()
    ydl_opts = {
        'format': 'bestaudio/worst',
        'outtmpl': base_path,
        'cachedir': CACHE_DIR,
        'quiet': True,
        'noplaylist': True,
        'proxy': random_proxy
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])
    video_files = glob.glob(base_path + ".*")
    if not video_files:
        raise Exception(f'No video file found for base path {base_path}')
    video_path = video_files[0]
    audio_path = video_path.rsplit('.', 1)[0] + '.mp3'
    ffmpeg_cmd = [
        FFMPEG_PATH, '-y', '-i', video_path, '-vn', '-acodec', 'libmp3lame',
        '-ab', AUDIO_BITRATE, '-ar', AUDIO_SAMPLE_RATE, audio_path
    ]
    result = subprocess.run(ffmpeg_cmd, capture_output=True, text=True, timeout=300)
    if result.returncode != 0:
        raise Exception(f'Audio conversion failed: {result.stderr}')
    if not os.path.exists(audio_path):
        raise Exception('Audio file was not created')
    return video_path, audio_path

def upload_to_s3(audio_path, video_id):
    filename = f"{video_id}_{uuid.uuid4().hex[:8]}.mp3"
    s3.upload_file(audio_path, S3_BUCKET, filename, ExtraArgs={'ContentType': 'audio/mpeg'})
    presigned_url = s3.generate_presigned_url(
        'get_object',
        Params={'Bucket': S3_BUCKET, 'Key': filename},
        ExpiresIn=3600
    )
    return filename, presigned_url

def cleanup_files(*paths):
    for path in paths:
        try:
            if os.path.exists(path):
                os.remove(path)
        except Exception:
            pass

def lambda_handler(event, context):
    try:
        video = event.get('video_id') or event.get('url')
        if not video:
            return {'statusCode': 400, 'body': json.dumps({'error': 'Missing video_id or url'})}
        
        url = f'https://www.youtube.com/watch?v={video}' if 'youtube.com' not in video else video
        logger.info(f"Processing video: {url}")
        
        # Try subtitles first
        try:
            result = extract_subtitles(url)
            if result:
                return {
                    'statusCode': 200,
                    'headers': {'Content-Type': 'application/json'},
                    'body': json.dumps(result, ensure_ascii=False)
                }
        except Exception as e:
            logger.warning(f"Subtitle extraction failed, falling back to audio extraction: {str(e)}")
        
        # Fallback: extract audio
        try:
            # Get video info and metadata first
            proxy = get_random_proxy()
            with yt_dlp.YoutubeDL({'proxy': proxy}) as ydl:
                info = ydl.extract_info(url, download=False)
                video_id = info['id']
            
            # Extract audio
            video_path, audio_path = extract_audio(url, video_id)
            filename, presigned_url = upload_to_s3(audio_path, video_id)
            cleanup_files(video_path, audio_path)
            
            # Get metadata for audio-only response
            metadata = get_video_metadata(url)
            
            return {
                'statusCode': 200,
                'headers': {'Content-Type': 'application/json'},
                'body': json.dumps({
                    'downloadUrl': presigned_url,
                    'filename': filename,
                    'video_id': video_id,
                    'metadata': metadata
                })
            }
        except Exception as e:
            logger.error(f"Audio extraction failed: {str(e)}")
            raise e
            
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}", exc_info=True)
        return {
            'statusCode': 500,
            'headers': {'Content-Type': 'application/json'},
            'body': json.dumps({'error': f'Processing failed: {str(e)}'})
        }