import asyncio
import json
from datetime import UTC, datetime

from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.models.outbox_event import OutboxEvent

BATCH_SIZE = 100
POLL_INTERVAL_SECONDS = 2


async def process_batch() -> int:
    async with AsyncSessionLocal() as session:
        result = await session.scalars(
            select(OutboxEvent)
            .where(OutboxEvent.processed_at.is_(None))
            .order_by(OutboxEvent.created_at)
            .limit(BATCH_SIZE)
            .with_for_update(skip_locked=True),
        )
        events = result.all()
        for event in events:
            print(
                json.dumps(
                    {
                        "id": str(event.id),
                        "aggregate_type": event.aggregate_type,
                        "aggregate_id": str(event.aggregate_id),
                        "event_type": event.event_type,
                        "payload": event.payload,
                        "created_at": event.created_at.isoformat(),
                    },
                    default=str,
                ),
                flush=True,
            )
            event.processed_at = datetime.now(UTC)
        await session.commit()
        return len(events)


async def main() -> None:
    while True:
        processed_count = await process_batch()
        if processed_count == 0:
            await asyncio.sleep(POLL_INTERVAL_SECONDS)


if __name__ == "__main__":
    asyncio.run(main())
