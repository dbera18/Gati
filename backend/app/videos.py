"""
Workout videos, saved as ordinary files in one folder on this computer.

This is for a prototype running on your own machine, so uploads are OFF unless
VIDEO_UPLOADS=true is set. Don't turn it on for a public site yet: there's no
login, and hosts like Render delete saved files when the app restarts.

Safety:
- The file name is made up by us, never taken from the visitor. That stops
  tricks like naming a file "../../something" to write outside the folder.
- The size limit is checked while the file arrives, so a huge upload is
  stopped early instead of filling the disk.
- The first bytes must look like an MP4 or MOV file.
"""

import re
import uuid
from pathlib import Path

from fastapi import HTTPException, Request

from app.config import settings

MAX_VIDEO_BYTES = 200 * 1024 * 1024  # 200 MB
VIDEO_NAME = r"^[0-9a-f]{32}\.mp4$"

NOT_A_VIDEO = "That file doesn't look like a video. Try an MP4 or MOV file."
TOO_BIG = "That video is bigger than 200 MB. Try a shorter clip."


def require_video_uploads():
    if not settings.video_uploads:
        raise HTTPException(status_code=403, detail="Video uploads are turned off.")


def video_folder() -> Path:
    # A relative folder is placed inside backend/, wherever the server was started from.
    return Path(__file__).resolve().parent.parent / Path(settings.video_folder).expanduser()


def video_path(name: str) -> Path | None:
    """The file for a saved video, or None if the name is wrong or it isn't there."""
    if not re.fullmatch(VIDEO_NAME, name):
        return None
    path = video_folder() / name
    return path if path.is_file() else None


def looks_like_video(start: bytes) -> bool:
    # MP4 and MOV files both have the letters "ftyp" in bytes 5 to 8.
    return start[4:8] == b"ftyp"


async def save_video(request: Request) -> str:
    """Save the request's body as a video, piece by piece, and return its new name."""
    folder = video_folder()
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}.mp4"
    unfinished = folder / f"{name}.part"  # renamed only once the whole file is safe
    try:
        size, start = 0, b""
        with unfinished.open("wb") as file:
            async for piece in request.stream():
                size += len(piece)
                if size > MAX_VIDEO_BYTES:
                    raise HTTPException(status_code=413, detail=TOO_BIG)
                if len(start) < 8:
                    start += piece[:8]
                    if len(start) >= 8 and not looks_like_video(start):
                        raise HTTPException(status_code=415, detail=NOT_A_VIDEO)
                file.write(piece)
        if not looks_like_video(start):
            raise HTTPException(status_code=415, detail=NOT_A_VIDEO)
        unfinished.rename(folder / name)
        return name
    finally:
        unfinished.unlink(missing_ok=True)


def delete_video(name: str | None):
    path = video_path(name) if name else None
    if path:
        path.unlink(missing_ok=True)
