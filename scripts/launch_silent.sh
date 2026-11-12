#!/bin/zsh

set -euo pipefail

repo_dir="${0:a:h:h}"
executable="$repo_dir/dist/Super Mario 64 Historical Edition.app/Contents/MacOS/sm64-historical"

if [[ ! -x "$executable" ]]; then
    print -u2 "Missing app executable. Build and package the project first."
    exit 1
fi

# Keep automated development checks silent without changing the player's
# audio settings or muting the rest of the Mac.
SDL_AUDIODRIVER=dummy "$executable" "$@"
