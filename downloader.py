import yt_dlp
import os
import uuid
import asyncer
from config import DOWNLOADS_DIR, COOKIES_PATH, ALT_COOKIES_PATH

# Check if cookies exist to use them
def get_ytdl_options(output_path: str):
    ydl_opts = {
        'outtmpl': output_path,
        'format': 'bestvideo+bestaudio/best',
        'merge_output_format': 'mp4',
        'quiet': True,
        'no_warnings': True,
        'socket_timeout': 30,
        'geo_bypass': True,
    }
    
    if os.path.exists(COOKIES_PATH) and os.path.getsize(COOKIES_PATH) > 0:
        ydl_opts['cookiefile'] = COOKIES_PATH
    elif os.path.exists(ALT_COOKIES_PATH) and os.path.getsize(ALT_COOKIES_PATH) > 0:
        ydl_opts['cookiefile'] = ALT_COOKIES_PATH
        
    return ydl_opts

async def download_media(url: str) -> dict:
    # Generate unique filename
    file_id = str(uuid.uuid4())
    # We will let yt-dlp determine the extension, but default outtmpl will force mp4 structure
    output_path = os.path.join(DOWNLOADS_DIR, f"{file_id}.%(ext)s")
    
    ydl_opts = get_ytdl_options(output_path)
    
    # We run yt-dlp in a separate async thread context to avoid blocking the API
    try:
        def _sync_download():
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info_dict = ydl.extract_info(url, download=True)
                title = info_dict.get('title', 'Unknown Title')
                ext = info_dict.get('ext', 'mp4')
                filesize = info_dict.get('filesize_approx') or info_dict.get('filesize') or 0
                actual_path = ydl.prepare_filename(info_dict)
                return {
                    "success": True,
                    "title": title,
                    "filename": os.path.basename(actual_path),
                    "file_path": actual_path,
                    "size_bytes": filesize
                }

        result = await asyncer.asyncify(_sync_download)()
        return result
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }
