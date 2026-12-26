from contextlib import asynccontextmanager
from dataclasses import asdict

from fastapi import Depends, FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.db import Base, engine, get_db
from app.importers import MAX_IMPORT_BYTES, ImportProblem, summarize_workout_file
from app.migrations import add_missing_columns
from app.models import Activity, Story
from app.protection import limit_imports, limit_posts, limit_videos, require_admin
from app.schemas import ActivityCreate, ActivityImportPreview, ActivityRead, StoryCreate, StoryRead
from app.videos import delete_video, require_video_uploads, save_video, video_path


@asynccontextmanager
async def lifespan(app: FastAPI):
    # When the server starts: add any new columns to existing tables,
    # then create any tables that don't exist yet.
    add_missing_columns(engine)
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="Gati API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/stories", response_model=StoryRead, status_code=201, dependencies=[Depends(limit_posts)])
def create_story(story: StoryCreate, db: Session = Depends(get_db)):
    new_story = Story(**story.model_dump())
    db.add(new_story)
    db.commit()
    db.refresh(new_story)
    return new_story


@app.get("/stories", response_model=list[StoryRead])
def list_stories(
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    query = select(Story).order_by(Story.created_at.desc(), Story.id.desc()).limit(limit)
    return db.scalars(query).all()



@app.post("/activities", response_model=ActivityRead, status_code=201, dependencies=[Depends(limit_posts)])
def create_activity(activity: ActivityCreate, db: Session = Depends(get_db)):
    if activity.video:
        # The video must be one we saved, and not already part of someone else's post.
        used = db.scalars(select(Activity.id).where(Activity.video == activity.video)).first()
        if used or not video_path(activity.video):
            raise HTTPException(status_code=400, detail="We couldn't find that video. Please choose it again.")
    new_activity = Activity(**activity.model_dump())
    db.add(new_activity)
    db.commit()
    db.refresh(new_activity)
    return new_activity


@app.get("/activities", response_model=list[ActivityRead])
def list_activities(
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    query = select(Activity).order_by(Activity.created_at.desc(), Activity.id.desc()).limit(limit)
    return db.scalars(query).all()



@app.post("/activities/import", response_model=ActivityImportPreview, dependencies=[Depends(limit_imports)])
async def import_activity(file: UploadFile = File(...)):
    """Read a GPX, TCX or FIT file and return a summary preview. Nothing is saved.

    The file is only held in memory for this request. We never write it anywhere,
    and we never return or keep GPS points or routes.
    """
    try:
        # Read one byte past the limit so we can tell "exactly 5 MB" from "too big".
        data = await file.read(MAX_IMPORT_BYTES + 1)
        summary = summarize_workout_file(file.filename, data)
    except ImportProblem as problem:
        raise HTTPException(status_code=problem.status_code, detail=problem.message)
    finally:
        await file.close()
    return asdict(summary)


# ---------- Videos (saved on this computer, off by default) ----------


@app.get("/features")
def features():
    """Tells the website which optional features to show."""
    return {"video_uploads": settings.video_uploads}


@app.post("/videos", status_code=201, dependencies=[Depends(require_video_uploads), Depends(limit_videos)])
async def upload_video(request: Request):
    """Send the video file as the request body. Use the returned name in POST /activities."""
    return {"video": await save_video(request)}


@app.get("/videos/{name}")
def watch_video(name: str):
    path = video_path(name)
    if path is None:
        raise HTTPException(status_code=404, detail="We couldn't find that video.")
    # FileResponse can send just part of a file, which players need for skipping ahead.
    return FileResponse(path, media_type="video/mp4", headers={"X-Content-Type-Options": "nosniff"})


# ---------- Removing posts (owner only) ----------


def delete_or_404(db: Session, model, item_id: int):
    item = db.get(model, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="We couldn't find that post.")
    video = getattr(item, "video", None)
    db.delete(item)
    db.commit()
    delete_video(video)


@app.delete("/stories/{story_id}", status_code=204, dependencies=[Depends(require_admin)])
def delete_story(story_id: int, db: Session = Depends(get_db)):
    delete_or_404(db, Story, story_id)


@app.delete("/activities/{activity_id}", status_code=204, dependencies=[Depends(require_admin)])
def delete_activity(activity_id: int, db: Session = Depends(get_db)):
    delete_or_404(db, Activity, activity_id)
