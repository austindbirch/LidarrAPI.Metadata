"""
The app creates its cache tables before it serves requests.
"""
import lidarrmetadata.app as lm_app
from lidarrmetadata import util


def test_cache_tables_created_before_serving():
    assert lm_app.create_cache_tables in lm_app.app.before_serving_funcs


def test_postgres_caches_lists_all_six():
    assert len(util.POSTGRES_CACHES) == 6
