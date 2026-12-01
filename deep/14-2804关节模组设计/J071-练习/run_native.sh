#!/bin/bash
set -euo pipefail
runtime=${1:?directory for existing extracted runtime}
shift
lesson=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
run_home=$(mktemp -d)
trap 'rm -rf -- "$run_home"' EXIT
env -u DISPLAY -u WAYLAND_DISPLAY HOME="$run_home" XDG_CONFIG_HOME="$run_home/config" XDG_CACHE_HOME="$run_home/cache" \
 PYTHONHOME="$runtime/usr" PYTHONPATH="$runtime/usr/lib:$lesson" QT_QPA_PLATFORM=offscreen \
 LD_LIBRARY_PATH="$runtime/usr/lib" "$runtime/usr/bin/python" -Bs "$lesson/build_native.py" "$@"
