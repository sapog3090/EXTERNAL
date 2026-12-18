#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
: "${CORE_EXE:?Set CORE_EXE to the portable vodka.exe}"
: "${CORE_SOURCE:?Set CORE_SOURCE to upstream v0.7.7 tar.gz}"
: "${CORE_DLLS:?Set CORE_DLLS to EXTERNAL-Core-DLLs.zip}"
gh=${GH_BIN:-gh}
repo=sapog3090/EXTERNAL
tag=v1.0.0-super
commit=$(git rev-parse HEAD)
test "$("$gh" api repos/$repo/commits/main --jq .sha)" = "$commit"
cp "$CORE_EXE" dist/EXTERNAL-Core.exe
llvm-strip --strip-debug dist/EXTERNAL-Core.exe
cp "$CORE_SOURCE" dist/VODKA-0.7.7-source.tar.gz
cp "$CORE_DLLS" dist/EXTERNAL-Core-DLLs.zip
git archive --format=tar.gz --prefix=EXTERNAL-1.0-SUPER/ "$commit" -o dist/EXTERNAL-1.0-SUPER-source.tar.gz
(
 cd dist
 sha256sum EXTERNAL.exe EXTERNAL-Core.exe EXTERNAL-Core-DLLs.zip EXTERNAL-x86_64.AppImage EXTERNAL-1.0-SUPER-source.tar.gz VODKA-0.7.7-source.tar.gz >SHA256SUMS
)
"$gh" release create "$tag" -R "$repo" --target "$commit" --prerelease --title 'EXTERNAL 1.0 SUPER' --notes-file RELEASE.md dist/{EXTERNAL.exe,EXTERNAL-Core.exe,EXTERNAL-Core-DLLs.zip,EXTERNAL-x86_64.AppImage,EXTERNAL-1.0-SUPER-source.tar.gz,VODKA-0.7.7-source.tar.gz,SHA256SUMS}
