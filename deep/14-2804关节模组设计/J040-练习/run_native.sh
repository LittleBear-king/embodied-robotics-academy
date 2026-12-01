#!/bin/bash
set -euo pipefail
runtime=${1:?pass the already extracted FreeCAD AppImage directory}
shift
run_home=$(mktemp -d)
trap 'rm -rf -- "$run_home"' EXIT
source_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
env -u DISPLAY -u WAYLAND_DISPLAY HOME="$run_home" XDG_CONFIG_HOME="$run_home/config" XDG_CACHE_HOME="$run_home/cache" \
    PYTHONHOME="$runtime/usr" PYTHONPATH="$runtime/usr/lib:$source_dir" QT_QPA_PLATFORM=offscreen \
    LD_LIBRARY_PATH="$runtime/usr/lib" "$runtime/usr/bin/python" -Bs "$source_dir/native.py" "$@"
