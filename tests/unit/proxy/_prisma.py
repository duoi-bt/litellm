"""Prisma test doubles for the gateway configuration table."""

import asyncio
from collections import defaultdict
from collections.abc import AsyncIterator, Iterable, Mapping
from contextlib import asynccontextmanager
from types import SimpleNamespace
from typing import Final
from unittest.mock import AsyncMock, MagicMock


def prisma_with_empty_config() -> MagicMock:
    database: Final = MagicMock()
    database.litellm_config.find_unique = AsyncMock(return_value=None)
    return MagicMock(db=database, writer_db=database)


def serve_config_transactions(database: MagicMock | SimpleNamespace) -> None:
    """Give ``database`` transactions over its own config table that hold a parameter's lock until they end."""
    locks: Final[defaultdict[str, asyncio.Lock]] = defaultdict(asyncio.Lock)

    @asynccontextmanager
    async def transaction(**_options: object) -> AsyncIterator[SimpleNamespace]:
        held: Final[list[asyncio.Lock]] = []

        async def query_raw(_query: str, param_name: str) -> Iterable[Mapping[str, object]]:
            await locks[param_name].acquire()
            held.append(locks[param_name])
            return ()

        try:
            yield SimpleNamespace(litellm_config=database.litellm_config, query_raw=query_raw)
        finally:
            for lock in held:
                lock.release()

    database.tx = transaction
