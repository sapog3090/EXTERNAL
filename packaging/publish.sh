#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
: "${CORE_EXE:?Set CORE_EXE to the portable vodka.exe}"
: "${CORE_SOURCE:?Set CORE_SOURCE to upstream v0.7.7 tar.gz}"
gh=${GH_BIN:-gh}
repo=sapog3090/EXTERNAL
tag=v0.2.0-beta.1
commit=$(git rev-parse HEAD)
test "$("$gh" api repos/$repo/commits/main --jq .sha)" = "$commit"
cp "$CORE_EXE" dist/EXTERNAL-Core.exe
llvm-strip --strip-debug dist/EXTERNAL-Core.exe
cp "$CORE_SOURCE" dist/VODKA-0.7.7-source.tar.gz
(
 cd dist
 sha256sum EXTERNAL.exe EXTERNAL-Core.exe EXTERNAL-x86_64.AppImage VODKA-0.7.7-source.tar.gz >SHA256SUMS
)
"$gh" release create "$tag" -R "$repo" --target "$commit" --prerelease --title 'EXTERNAL 0.2 Beta 1' --notes-file RELEASE.md dist/{EXTERNAL.exe,EXTERNAL-Core.exe,EXTERNAL-x86_64.AppImage,VODKA-0.7.7-source.tar.gz,SHA256SUMS}
