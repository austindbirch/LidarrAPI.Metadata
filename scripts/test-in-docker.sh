#!/usr/bin/env bash
# Run the test suite inside the production image (Python 3.9, Alpine), with a
# throwaway Postgres for the cache-table tests. CI and local runs both use it.
#   LM_TEST_IMAGE=<image>  reuse an image instead of building one
# Extra arguments go to pytest.
set -euo pipefail
cd "$(dirname "$0")/.."
ID="lmtest-$$"
IMAGE="${LM_TEST_IMAGE:-}"
if [ -z "$IMAGE" ]; then
  IMAGE=lidarr-metadata:test
  docker build -t "$IMAGE" .
fi
cleanup() {
  docker rm -f -v "$ID-pg" >/dev/null 2>&1 || true
  docker network rm "$ID" >/dev/null 2>&1 || true
}
trap cleanup EXIT
docker network create "$ID" >/dev/null
docker run -d --name "$ID-pg" --network "$ID" \
  -e POSTGRES_USER=abc -e POSTGRES_PASSWORD=abc -e POSTGRES_DB=lm_cache_db \
  postgres:13-alpine >/dev/null
# Ask over TCP: during first-start setup the server listens only on its socket.
for _ in $(seq 60); do
  docker exec "$ID-pg" pg_isready -q -h 127.0.0.1 -U abc -d lm_cache_db && break
  sleep 1
done
docker exec "$ID-pg" pg_isready -h 127.0.0.1 -U abc -d lm_cache_db
# -p no:anyio: poetry installs anyio, whose pytest plugin fails to import
# against the pinned typing_extensions 3.7.4.3.
# The two deselected classes fail on unchanged upstream (FORK.md, "Baseline").
# Calls Apple's live chart API, which returns 502.
docker run --rm --network "$ID" \
  -v "$PWD":/metadata:ro -w /metadata -e PYTHONPATH=/metadata \
  -e LIDARR_METADATA_CONFIG=TEST -e EXTERNAL_TIMEOUT=5000 \
  -e LM_TEST_PG_HOST="$ID-pg" \
  --entrypoint pytest "$IMAGE" \
  tests -p no:cacheprovider -p no:anyio -rs \
  --deselect tests/limit_test.py::TestSimpleRateLimiter \
  --deselect tests/provider_test.py::TestWikipediaProvider \
  --deselect tests/chart_test.py::test_apple_music_top_albums_chart \
  "$@"
