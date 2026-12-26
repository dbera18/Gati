"""
Add a few sample posts so a new demo isn't empty. Run from the backend folder:

    python -m app.seed            # add the samples (does nothing if they're there)
    python -m app.seed --remove   # take them out again

Samples are saved with is_sample=True, and the app shows a "Sample" label on
them. Visitors can't set is_sample themselves.
"""

import sys
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db import Base, SessionLocal, engine
from app.migrations import add_missing_columns
from app.models import Activity, Story

SAMPLE_STORIES = [
    ("for_someone_i_love", "I walk every evening with my grandfather. He sets the pace, and I get the stories."),
    ("to_prove_i_can", "Six weeks ago I couldn't run for two minutes. Today I ran a whole mile without stopping."),
    ("for_a_cause", "Every mile this month goes toward our local food bank. My legs are tired, but it's worth it."),
]

SAMPLE_ACTIVITIES = [
    {"activity_type": "run", "distance_m": 5000, "duration_s": 1650, "avg_heart_rate": 152,
     "purpose": "for_myself", "note": "Easy 5K before class."},
    {"activity_type": "gym", "duration_s": 2700, "purpose": "for_mental_wellbeing",
     "note": "Phone off, music on."},
]


def add_samples(db: Session) -> int:
    """Add the sample posts and return how many were added."""
    for model in (Story, Activity):
        if db.scalars(select(model).where(model.is_sample).limit(1)).first():
            return 0
    posts = [Story(purpose=purpose, body=body) for purpose, body in SAMPLE_STORIES]
    posts += [Activity(**fields) for fields in SAMPLE_ACTIVITIES]
    now = datetime.now(timezone.utc)
    for i, post in enumerate(posts, start=1):
        post.display_name = "Gati sample"
        post.is_sample = True
        post.created_at = now - timedelta(hours=7 * i)  # spread out, so real posts appear first
    db.add_all(posts)
    db.commit()
    return len(posts)


def remove_samples(db: Session) -> int:
    """Remove only the sample posts and return how many were removed."""
    removed = sum(db.execute(delete(model).where(model.is_sample)).rowcount for model in (Story, Activity))
    db.commit()
    return removed


if __name__ == "__main__":
    add_missing_columns(engine)
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as session:
        if "--remove" in sys.argv:
            print(f"Removed {remove_samples(session)} sample posts.")
        else:
            print(f"Added {add_samples(session)} sample posts.")
