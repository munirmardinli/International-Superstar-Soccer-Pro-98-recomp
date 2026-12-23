#!/bin/sh
# Build the Linux x86-64 player kit in Docker.
# No disc is mounted. The kit contains the translator, the compiler pack, and
# the sources. The first start builds the game from the player's own cue.
#
#   ./build-docker.sh
#   ./build-docker.sh --publish
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PUBLISH=0

for arg in "$@"; do
    case "$arg" in
        --publish) PUBLISH=1 ;;
        --help|-h)
            echo "usage: ./build-docker.sh [--publish]"
            exit 0
            ;;
        *)
            echo "unexpected argument: $arg" >&2
            echo "usage: ./build-docker.sh [--publish]" >&2
            exit 1
            ;;
    esac
done

if ! command -v docker >/dev/null 2>&1; then
    echo "docker is required for the Linux build" >&2
    exit 1
fi

IMAGE=iss-pro-98-linux-builder

if ! docker image inspect "$IMAGE" >/dev/null 2>&1; then
    docker build --platform linux/amd64 \
        -f "$ROOT/packaging/docker/Dockerfile" \
        -t "$IMAGE" \
        "$ROOT/packaging/docker"
fi

docker run --rm --platform linux/amd64 \
    -v "$ROOT:/work" \
    -w /work \
    "$IMAGE" \
    bash -lc '
        set -eu
        git config --global --add safe.directory /work
        git config --global --add safe.directory /work/psxrecomp
        git config --global --add safe.directory /work/recomp-ui
        python3 tools/release.py
    '

if [ "$PUBLISH" -eq 1 ]; then
    python3 "$ROOT/tools/release.py" --publish-only
fi
