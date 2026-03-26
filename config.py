import os

# Check if we are running in the Render production environment
IS_RENDER = os.environ.get('RENDER') == 'true'

# On Render, use the persistent /data disk. Locally, use the current directory.
BASE_DIR = '/data' if IS_RENDER else '.'

# Test writability of BASE_DIR (fallback if user hasn't properly mounted a disk at /data)
try:
    os.makedirs(BASE_DIR, exist_ok=True)
except PermissionError:
    BASE_DIR = './data'
    os.makedirs(BASE_DIR, exist_ok=True)

DB_PATH = os.path.join(BASE_DIR, 'database.db')
COOKIES_PATH = os.path.join(BASE_DIR, 'cookies.txt')
ALT_COOKIES_PATH = os.path.join(BASE_DIR, 'coockies.txt')
DOWNLOADS_DIR = os.path.join(BASE_DIR, 'downloads')

# Ensure downloads directory exists
os.makedirs(DOWNLOADS_DIR, exist_ok=True)
