"""Sample posts for the demo."""

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db import Base
from app.models import Activity, Story
from app.schemas import ActivityCreate, StoryCreate
from app.seed import SAMPLE_ACTIVITIES, SAMPLE_STORIES, add_samples, remove_samples


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(bind=engine)
    with Session(engine) as session:
        yield session


def test_samples_are_marked_and_added_once(db):
    assert add_samples(db) == len(SAMPLE_STORIES) + len(SAMPLE_ACTIVITIES)
    assert add_samples(db) == 0
    assert all(s.is_sample for s in db.scalars(select(Story)))
    assert all(a.is_sample for a in db.scalars(select(Activity)))


def test_samples_follow_the_same_rules_as_real_posts():
    for purpose, body in SAMPLE_STORIES:
        StoryCreate(purpose=purpose, body=body)
    for fields in SAMPLE_ACTIVITIES:
        ActivityCreate(**fields)


def test_removing_samples_keeps_real_posts(db):
    db.add(Story(purpose="for_myself", body="a real one"))
    db.commit()
    add_samples(db)
    remove_samples(db)
    assert [s.body for s in db.scalars(select(Story))] == ["a real one"]
    assert db.scalars(select(Activity)).all() == []


def test_visitors_cannot_mark_posts_as_samples(client):
    response = client.post("/stories", json={"purpose": "for_myself", "body": "hi", "is_sample": True})
    assert response.json()["is_sample"] is False
