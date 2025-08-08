#!/usr/bin/env python3
import os
import zipfile
import glob

def create_lambda_zip():
    """Create a zip file for AWS Lambda deployment"""
    
    # Files to include
    include_files = [
        'model_lambda.py',
        'requirements.txt',
        'ai_agent.py',
        'dl_ytp.py',
        'get_cookies.py'
    ]
    
    # Directories to include
    include_dirs = [
        'yt-dlp'
    ]
    
    # Patterns to exclude
    exclude_patterns = [
        '*.pyc',
        '__pycache__/*',
        '*.log',
        '.env',
        '.git/*',
        '*.zip',
        'create_zip.py',
        'data/*'
    ]
    
    zip_filename = 'lambda-deployment.zip'
    
    # Remove existing zip if it exists
    if os.path.exists(zip_filename):
        os.remove(zip_filename)
        print(f"Removed existing {zip_filename}")
    
    with zipfile.ZipFile(zip_filename, 'w', zipfile.ZIP_DEFLATED) as zipf:
        # Add individual files
        for file in include_files:
            if os.path.exists(file):
                zipf.write(file)
                print(f"Added: {file}")
            else:
                print(f"Warning: {file} not found")
        
        # Add directories
        for dir_name in include_dirs:
            if os.path.exists(dir_name):
                for root, dirs, files in os.walk(dir_name):
                    # Skip excluded directories
                    dirs[:] = [d for d in dirs if d not in ['__pycache__', '.git']]
                    
                    for file in files:
                        file_path = os.path.join(root, file)
                        # Skip excluded files
                        if not any(file_path.endswith(pat.replace('*', '')) for pat in exclude_patterns):
                            zipf.write(file_path)
                            print(f"Added: {file_path}")
            else:
                print(f"Warning: {dir_name} directory not found")
    
    print(f"\n✅ Created {zip_filename}")
    print(f"📦 Size: {os.path.getsize(zip_filename) / 1024 / 1024:.2f} MB")
    
    # List contents
    print("\n📋 Contents:")
    with zipfile.ZipFile(zip_filename, 'r') as zipf:
        for file in zipf.namelist():
            print(f"  - {file}")

if __name__ == "__main__":
    create_lambda_zip() 