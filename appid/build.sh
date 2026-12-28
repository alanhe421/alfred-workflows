#!/bin/sh
set -eu

cd "$(dirname "$0")"
root=$(pwd -P)
build=$(mktemp -d "$root/.appid-build.XXXXXX")
trap 'rm -rf "$build"' EXIT
trap 'exit 1' HUP INT TERM

mkdir "$build/workflow"
cd "$build/workflow"
cp "$root/src/info.plist" "$root/src/icon.png" "$root/src/index.js" "$root/src/package.json" .
cp "$root/package-lock.json" .
npm ci --omit=dev --ignore-scripts --no-audit --no-fund
plutil -lint info.plist

# Start a new archive outside the staging directory on every build.
export LC_ALL=C TZ=UTC
find . \( -iname '*.alfredworkflow' -o -name '.DS_Store' -o -name '._*' \
    -o -name '__MACOSX' -o -name '.package-lock.json' -o -name '*.tmp' \
    -o -name '*~' -o -name '*.swp' \) -prune -o \( -type f -o -type l \) -print \
    > "$build/files"
sort "$build/files" > "$build/sorted"
# Normalize timestamps so consecutive releases from the same inputs compare directly.
while IFS= read -r file; do touch -t 200001010000 "$file"; done < "$build/sorted"
zip -q -X "$build/AppID.zip" -@ < "$build/sorted"
unzip -tq "$build/AppID.zip"
mv -f "$build/AppID.zip" "$root/AppID.alfredworkflow"
