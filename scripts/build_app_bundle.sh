#!/bin/zsh

set -euo pipefail

repo_dir="${0:a:h:h}"
output_dir="${SM64_APP_OUTPUT_DIR:-$repo_dir/dist}"
app_dir="$output_dir/Super Mario 64 Historical Edition.app"
exe_src="$repo_dir/build/us_pc/sm64.us.f3dex2e"
exe_dst="$app_dir/Contents/MacOS/sm64-historical"
libs_dir="$app_dir/Contents/libs"

if [[ ! -x "$exe_src" ]]; then
    print -u2 "Missing game executable. Build the project first."
    exit 1
fi

mkdir -p "$output_dir"
rm -rf "$app_dir"
mkdir -p "$app_dir/Contents/MacOS" "$app_dir/Contents/Resources"
cp "$exe_src" "$exe_dst"
cp "$repo_dir/macos/Info.plist" "$app_dir/Contents/Info.plist"
mkdir -p "$app_dir/Contents/Resources/session"
cp "$repo_dir/session/rendered/"{page,play}-*.png "$app_dir/Contents/Resources/session/"
cp "$repo_dir/session/rendered/historical-logo.png" "$app_dir/Contents/Resources/session/"

dylibbundler -b -cd -x "$exe_dst" -d "$libs_dir"

# Homebrew's current SDL2 package is sdl2-compat. It loads SDL3 dynamically,
# so dylibbundler cannot discover that dependency through the normal load list.
cp "$(brew --prefix sdl3)/lib/libSDL3.0.dylib" "$libs_dir/libSDL3.dylib"
chmod +w "$libs_dir/libSDL3.dylib"
install_name_tool -id "@loader_path/libSDL3.dylib" "$libs_dir/libSDL3.dylib"

# dylibbundler may add an rpath that the Homebrew-linked executable already
# contains. Modern dyld rejects duplicate LC_RPATH entries.
while (( $(otool -l "$exe_dst" | grep -c 'path @executable_path/../libs/') > 1 )); do
    install_name_tool -delete_rpath "@executable_path/../libs/" "$exe_dst"
done

xattr -cr "$app_dir"
# Libraries in the custom Contents/libs directory are not always discovered by
# codesign --deep. Sign every copied binary explicitly before sealing the app.
for library in "$libs_dir"/*.dylib; do
    codesign --force --sign - "$library"
done
codesign --force --sign - "$exe_dst"
codesign --force --deep --sign - "$app_dir"

print "$app_dir"
