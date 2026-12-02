
"""Chunk store policies and products, generate embeddings, and store them.

Safe to run more than once: replaces all existing knowledge chunks.
"""

import asyncio
import logging

from app.db.session import SessionLocal, engine
from app.integrations.embeddings.dependencies import get_embedding_client
from app.modules.knowledge.repositories import KnowledgeRepository
from app.modules.knowledge.services import KnowledgeService


logger = logging.getLogger(__name__)


def show_item(source: str, title: str) -> None:
    print(f"\n{source:<8} {title}")


async def main() -> None:
    try:
        async with SessionLocal() as session:
            service = KnowledgeService(
                repo=KnowledgeRepository(session),
                embedder=get_embedding_client(),
            )

            result = await service.ingest_all(on_item=show_item)

            await session.commit()

        print(f"\nStored {result.total} chunks.")

    except Exception:
        logger.exception("Knowledge ingestion failed.")
        raise

    finally:
        await engine.dispose()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(message)s",
    )

    asyncio.run(main())
