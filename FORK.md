# Homelab fork of LidarrAPI.Metadata

Fork of `Lidarr/LidarrAPI.Metadata` at `e458ca6` (branch `develop`), run on
the homelab's MusicBrainz mirror. Spec: `docs/superpowers/specs/2026-10-31-lidarr-selfhosted-metadata-design.md`
in `austindbirch/homelab`.

## Changes from upstream

1. Cache tables are created once at startup, one at a time
   (`cache.create_tables`, called from `app.py`'s `before_serving` hook).
   Upstream created them lazily on first use, in parallel, and some were
   never created.
2. With no fanart.tv key, the fanart.tv provider is skipped
   (`api.setup_providers`). Upstream's requests to it all timed out.
3. CI: `.github/workflows/ci.yml` runs the tests and builds
   `ghcr.io/austindbirch/lidarr-metadata:<commit SHA>` on every push to
   `develop`. Upstream's `azuresync.yml` is removed.

## Tests

Run `scripts/test-in-docker.sh`. It needs Docker. It builds the image, starts
a throwaway Postgres and runs pytest inside the image.

## Baseline

Unchanged upstream (`e458ca6`) on Python 3.9, run with `-p no:anyio`: 62
passed, 2 skipped, 18 deselected. Without that flag pytest does not start.
The test script deselects three tests that fail on unchanged upstream:

- `tests/limit_test.py::TestSimpleRateLimiter` (3 tests)
- `tests/provider_test.py::TestWikipediaProvider` (14 tests)
- `tests/chart_test.py::test_apple_music_top_albums_chart`. It calls Apple's
  live chart API, which returned 502 on 2026-11-30.

Fixing them is not part of phase 1.
