import os
import time
import json
import subprocess
from datetime import datetime
from typing import List, Dict
from google.oauth2 import service_account
from googleapiclient.discovery import build
from dotenv import load_dotenv

SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]
STATE_FILE = "stream_state.json"

load_dotenv()

DRIVE_FOLDER_ID = os.getenv("DRIVE_FOLDER_ID")
YT_STREAM_URL = os.getenv("YT_STREAM_URL")
DOWNLOAD_DIR = os.getenv("DOWNLOAD_DIR", "videos")
REFRESH_INTERVAL = int(os.getenv("REFRESH_INTERVAL_SECONDS", "300"))
VIDEO_ORDER = os.getenv("VIDEO_ORDER", "created_time")  # name or created_time
CREDENTIALS_PATH = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "service_account.json")

if not DRIVE_FOLDER_ID or not YT_STREAM_URL:
    raise SystemExit("Defina DRIVE_FOLDER_ID e YT_STREAM_URL no .env")

os.makedirs(DOWNLOAD_DIR, exist_ok=True)


def load_state() -> Dict:
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"downloaded_ids": []}


def save_state(state: Dict):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def drive_service():
    creds = service_account.Credentials.from_service_account_file(CREDENTIALS_PATH, scopes=SCOPES)
    return build("drive", "v3", credentials=creds)


def list_videos(svc) -> List[Dict]:
    q = f"'{DRIVE_FOLDER_ID}' in parents and trashed = false and mimeType contains 'video/'"
    files = []
    page_token = None
    while True:
        resp = svc.files().list(q=q, fields="nextPageToken, files(id, name, createdTime, mimeType, size)", pageToken=page_token).execute()
        files.extend(resp.get("files", []))
        page_token = resp.get("nextPageToken")
        if not page_token:
            break
    if VIDEO_ORDER == "name":
        files.sort(key=lambda x: x["name"].lower())
    else:
        files.sort(key=lambda x: x["createdTime"])  # oldest first
    return files


def download_video(svc, file_meta: Dict) -> str:
    file_id = file_meta["id"]
    name = file_meta["name"]
    local_path = os.path.join(DOWNLOAD_DIR, name)
    if os.path.exists(local_path):
        return local_path
    request = svc.files().get_media(fileId=file_id)
    from googleapiclient.http import MediaIoBaseDownload
    import io
    fh = io.FileIO(local_path, "wb")
    downloader = MediaIoBaseDownload(fh, request)
    done = False
    while not done:
        status, done = downloader.next_chunk()
    return local_path


def stream_file(path: str):
    print(f"[STREAM] Iniciando: {path}")
    # Ajuste de transcodificação simples; copie se já compatível
    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "warning", "-re", "-i", path,
        "-c:v", "libx264", "-preset", "veryfast", "-maxrate", "2500k", "-bufsize", "5000k",
        "-c:a", "aac", "-ar", "44100", "-b:a", "128k", "-f", "flv", YT_STREAM_URL
    ]
    proc = subprocess.Popen(cmd)
    ret = proc.wait()
    print(f"[STREAM] Finalizado {path} código={ret}")


def main_loop():
    svc = drive_service()
    state = load_state()
    while True:
        try:
            videos = list_videos(svc)
            if not videos:
                print("[INFO] Nenhum vídeo encontrado; aguardando...")
                time.sleep(REFRESH_INTERVAL)
                continue
            for meta in videos:
                local_path = download_video(svc, meta)
                if meta["id"] not in state["downloaded_ids"]:
                    state["downloaded_ids"].append(meta["id"])
                    save_state(state)
                stream_file(local_path)
            # Após playlist completa, re-scan para incluir novos arquivos
            print(f"[LOOP] Playlist concluída em {datetime.utcnow().isoformat()} - reiniciando após refresh")
        except Exception as e:
            print(f"[ERRO] {e}")
        time.sleep(REFRESH_INTERVAL)


if __name__ == "__main__":
    main_loop()
