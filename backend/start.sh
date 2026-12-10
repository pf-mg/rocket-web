#!/usr/bin/env bash
# Rocket: the logic lives in start.py (the image has no shell). Kept for running
# the backend by hand outside the container.
SCRIPT_DIR=$( cd -- "$( dirname -- "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )
exec python3 "$SCRIPT_DIR/start.py" "$@"
