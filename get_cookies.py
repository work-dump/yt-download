import subprocess
import os
import boto3

# Configuration
VIDEO_URL = 'https://www.youtube.com/watch?v=822gBEAAD1I'  # Static datalink
COOKIES_FILE = 'cookies.txt'
S3_BUCKET = 'yt-data-storage-dump'  # Use the same bucket as in model_lambda.py
S3_KEY = 'cookies.txt'  # The key (filename) in the S3 bucket

# Step 1: Fetch cookies using yt-dlp
subprocess.run([
    'yt-dlp',
    '--cookies-from-browser', 'firefox',
    '--cookies', COOKIES_FILE,
    '--no-download',
    VIDEO_URL
], check=True)

# Step 2: Upload cookies.txt to S3
s3 = boto3.client('s3')
s3.upload_file(COOKIES_FILE, S3_BUCKET, S3_KEY, ExtraArgs={'ContentType': 'text/plain'})

print(f"Uploaded {COOKIES_FILE} to s3://{S3_BUCKET}/{S3_KEY}")





