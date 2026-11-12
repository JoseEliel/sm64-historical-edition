#!/bin/zsh

set -euo pipefail

repo_dir="${0:a:h:h}"
job_count="$(getconf _NPROCESSORS_ONLN 2>/dev/null || true)"

if [[ -z "$job_count" ]]; then
    job_count=4
fi

cd "$repo_dir"
python3 scripts/import_athletic_assets.py
./extract_assets.py us
python3 scripts/render_historical_slides.py
gmake OSX_BUILD=1 BETTERCAMERA=1 TEXTURE_FIX=1 EXT_OPTIONS_MENU=1 -j"$job_count"
"$repo_dir/scripts/build_app_bundle.sh"
