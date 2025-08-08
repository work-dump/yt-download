# YouTube Transcript Extractor

A serverless AWS Lambda function that extracts transcripts, metadata, and audio from YouTube videos using `yt-dlp` with proxy support.

## 🚀 Features

- **Transcript Extraction**: Extract subtitles and captions from YouTube videos
- **Audio Download**: Download and convert video audio to MP3 format
- **Metadata Extraction**: Get video duration, view count, upload date, and more
- **Proxy Support**: Rotate between multiple proxies for better reliability
- **S3 Integration**: Store audio files in AWS S3 with presigned URLs
- **Error Handling**: Comprehensive error handling and logging

## 📋 Prerequisites

- AWS Account with Lambda and S3 access
- Python 3.8+ (for local development)
- FFmpeg (for audio conversion)

## 🛠️ Setup

### 1. Environment Variables

Set the following environment variables in your AWS Lambda function:

#### Required:
```bash
PROXIES = ["http://username:password@proxy1:port", "http://username:password@proxy2:port"]
```

#### Optional:
```bash
S3_BUCKET = your-s3-bucket-name  # Default: yt-data-storage-dump
```

### 2. Dependencies

Install the required Python packages:

```bash
pip install -r requirements.txt
```

### 3. AWS Lambda Configuration

- **Runtime**: Python 3.9+
- **Memory**: 512 MB (recommended)
- **Timeout**: 5 minutes (300 seconds)
- **Architecture**: x86_64

## 📦 Deployment

### Method 1: Using the provided script

```bash
python create_zip.py
```

This will create a `lambda-deployment.zip` file with all necessary files.

### Method 2: Manual deployment

```bash
# Create deployment package
zip -r lambda-deployment.zip . -x "*.git*" "*.pyc" "__pycache__/*" ".env" "*.log"

# Upload to AWS Lambda
aws lambda update-function-code \
  --function-name YOUR_FUNCTION_NAME \
  --zip-file fileb://lambda-deployment.zip
```

## 🔧 Usage

### API Endpoint

The Lambda function accepts HTTP requests with the following structure:

```json
{
  "video_id": "dQw4w9WgXcQ"
}
```

or

```json
{
  "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
}
```

### Response Format

#### Success Response (Subtitles Available):
```json
{
  "statusCode": 200,
  "headers": {"Content-Type": "application/json"},
  "body": {
    "video_id": "dQw4w9WgXcQ",
    "title": "Video Title",
    "sentences": [
      {
        "start": 0,
        "duration": 5000,
        "sentence": "Hello, this is the first sentence."
      }
    ],
    "full_text": "Hello, this is the first sentence. This is the second sentence.",
    "metadata": {
      "video_id": "dQw4w9WgXcQ",
      "title": "Video Title",
      "duration": 212,
      "duration_string": "3:32",
      "view_count": 1234567890,
      "like_count": 9876543,
      "comment_count": 12345,
      "upload_date": "20091025",
      "upload_date_string": "2009-10-25",
      "uploader": "Channel Name",
      "channel": "Channel Name",
      "channel_id": "UCuAXFkgsw1L7xaCfnd5JJOw",
      "description": "Video description...",
      "thumbnail": "https://i.ytimg.com/vi/dQw4w9WgXcQ/maxresdefault.jpg"
    }
  }
}
```

#### Success Response (Audio Download):
```json
{
  "statusCode": 200,
  "headers": {"Content-Type": "application/json"},
  "body": {
    "downloadUrl": "https://s3.amazonaws.com/bucket/filename.mp3?presigned-url",
    "filename": "video_id_abc123.mp3",
    "video_id": "dQw4w9WgXcQ",
    "metadata": {
      "video_id": "dQw4w9WgXcQ",
      "title": "Video Title",
      "duration": 212,
      "view_count": 1234567890,
      // ... other metadata
    }
  }
}
```

#### Error Response:
```json
{
  "statusCode": 500,
  "headers": {"Content-Type": "application/json"},
  "body": {
    "error": "Processing failed: Specific error message"
  }
}
```

## 🔄 Workflow

1. **Input Validation**: Check for video_id or url in the request
2. **Subtitle Extraction**: Try to extract subtitles first
3. **Audio Fallback**: If subtitles fail, download and convert audio
4. **S3 Upload**: Upload audio file to S3 with presigned URL
5. **Metadata Extraction**: Get video metadata (duration, views, etc.)
6. **Response**: Return structured JSON response

## 🛡️ Security

- **Proxy Rotation**: Randomly selects from configured proxies
- **Environment Variables**: Sensitive data stored in environment variables
- **S3 Presigned URLs**: Temporary access to uploaded files
- **Error Logging**: Comprehensive error tracking without exposing sensitive data

## 📊 Monitoring

The function includes detailed logging for:

- Proxy selection and usage
- Video metadata extraction
- Subtitle/audio processing steps
- Error conditions and fallbacks
- S3 upload status

## 🚨 Error Handling

- **Proxy Failures**: Automatic fallback to other proxies
- **Subtitle Failures**: Graceful fallback to audio extraction
- **Network Timeouts**: Configurable timeouts for all operations
- **File System Errors**: Proper cleanup of temporary files

## 🔧 Configuration

### Proxy Setup

The function supports multiple proxy formats:

#### JSON Array (Recommended):
```json
PROXIES = ["http://user:pass@proxy1:port", "http://user:pass@proxy2:port"]
```

#### Comma-Separated:
```
PROXIES = http://user:pass@proxy1:port,http://user:pass@proxy2:port
```

### S3 Configuration

- **Bucket**: Configure via `S3_BUCKET` environment variable
- **Presigned URLs**: 1-hour expiration
- **Content Type**: `audio/mpeg` for MP3 files

## 📝 File Structure

```
yt-transcript/
├── model_lambda.py      # Main Lambda function
├── create_zip.py        # Deployment script
├── requirements.txt     # Python dependencies
├── README.md           # This file
├── ai_agent.py         # AI processing utilities
├── dl_ytp.py          # YouTube download utilities
├── get_cookies.py      # Cookie management
└── yt-dlp/            # yt-dlp library files
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Troubleshooting

### Common Issues

1. **Proxy Connection Failed**
   - Check proxy credentials and format
   - Verify proxy servers are accessible
   - Check environment variable format

2. **S3 Upload Failed**
   - Verify S3 bucket exists and is accessible
   - Check Lambda IAM permissions
   - Ensure bucket name is correct

3. **Audio Conversion Failed**
   - Verify FFmpeg is available in Lambda layer
   - Check audio file format compatibility
   - Monitor Lambda memory usage

4. **Timeout Errors**
   - Increase Lambda timeout (max 15 minutes)
   - Check video length and processing time
   - Monitor network connectivity

### Debug Mode

Enable detailed logging by checking CloudWatch logs for:
- Proxy selection messages
- Video metadata extraction
- Processing step completion
- Error stack traces

## 📞 Support

For issues and questions:
1. Check the troubleshooting section
2. Review CloudWatch logs
3. Verify environment variable configuration
4. Test with a simple video first 