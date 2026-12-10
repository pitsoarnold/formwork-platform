import json
from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

import app.workers.outbox as outbox_worker
from app.models.outbox_event import OutboxEvent


@pytest.mark.asyncio
async def test_worker_prints_and_marks_outbox_event_processed(
    session_factory: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    aggregate_id = uuid4()
    async with session_factory() as session:
        event = OutboxEvent(
            aggregate_type="document",
            aggregate_id=aggregate_id,
            event_type="document.created",
            payload={"title": "Plan"},
        )
        session.add(event)
        await session.commit()

    monkeypatch.setattr(outbox_worker, "AsyncSessionLocal", session_factory)
    assert await outbox_worker.process_batch() == 1
    printed = json.loads(capsys.readouterr().out)
    assert printed["event_type"] == "document.created"
    assert printed["aggregate_id"] == str(aggregate_id)

    async with session_factory() as session:
        processed_at = await session.scalar(
            select(OutboxEvent.processed_at).where(
                OutboxEvent.aggregate_id == aggregate_id,
            ),
        )
    assert processed_at is not None
    assert await outbox_worker.process_batch() == 0
