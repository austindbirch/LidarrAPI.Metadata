"""
Cache-table creation. Needs a throwaway Postgres: scripts/test-in-docker.sh
starts one and sets LM_TEST_PG_HOST.
"""
import asyncio
import os

import asyncpg
import pytest

from lidarrmetadata import cache

HOST = os.environ.get('LM_TEST_PG_HOST')
TABLES = ['fanart', 'tadb', 'wikipedia', 'artist', 'album', 'spotify']

pytestmark = pytest.mark.skipif(not HOST, reason='LM_TEST_PG_HOST not set')


async def _connect():
    return await asyncpg.connect(host=HOST, user='abc', password='abc', database='lm_cache_db')


async def _reset():
    conn = await _connect()
    try:
        await conn.execute('DROP TABLE IF EXISTS {} CASCADE'.format(', '.join(TABLES)))
        await conn.execute('DROP FUNCTION IF EXISTS cache_updated() CASCADE')
    finally:
        await conn.close()


async def _existing():
    conn = await _connect()
    try:
        rows = await conn.fetch(
            'SELECT table_name FROM information_schema.tables WHERE table_name = ANY($1::text[])',
            TABLES)
        return sorted(r['table_name'] for r in rows)
    finally:
        await conn.close()


def _caches():
    return [cache.PostgresCache(endpoint=HOST, db_table=t, timeout=0) for t in TABLES]


async def _close(caches):
    for c in caches:
        await c._close()


@pytest.mark.asyncio
async def test_create_tables_makes_all_six():
    await _reset()
    caches = _caches()
    try:
        made = await cache.create_tables(caches + [cache.NullCache()])
    finally:
        await _close(caches)
    assert made == TABLES
    assert await _existing() == sorted(TABLES)


@pytest.mark.asyncio
async def test_parallel_first_use_makes_all_six():
    await _reset()
    caches = _caches()
    try:
        results = await asyncio.gather(*(c._get_pool() for c in caches), return_exceptions=True)
    finally:
        await _close(caches)
    assert [r for r in results if isinstance(r, BaseException)] == []
    assert await _existing() == sorted(TABLES)


@pytest.mark.asyncio
async def test_failed_first_use_is_retried(monkeypatch):
    await _reset()
    c = cache.PostgresCache(endpoint=HOST, db_table='tadb', timeout=0)
    real = cache.PostgresBackend._create_table
    calls = []

    async def flaky(self, _conn=None):
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError('first attempt fails')
        return await real(self, _conn=_conn)

    monkeypatch.setattr(cache.PostgresBackend, '_create_table', flaky)
    try:
        with pytest.raises(RuntimeError):
            await c._get_pool()
        await c._get_pool()
    finally:
        await c._close()
    assert len(calls) == 2
    assert 'tadb' in await _existing()
