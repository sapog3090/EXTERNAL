#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
: "${LLVM_MINGW:?Set LLVM_MINGW to the extracted LLVM-MinGW directory}"
: "${APPIMAGETOOL:?Set APPIMAGETOOL to appimagetool}"
: "${APPIMAGE_RUNTIME:?Set APPIMAGE_RUNTIME to type2 runtime-x86_64}"
export PATH="$LLVM_MINGW/bin:$PATH"
export CARGO_TARGET_X86_64_PC_WINDOWS_GNULLVM_LINKER=x86_64-w64-mingw32-clang
export CC_x86_64_pc_windows_gnullvm=x86_64-w64-mingw32-clang
export CXX_x86_64_pc_windows_gnullvm=x86_64-w64-mingw32-clang++
mkdir -p target/static dist
cp "$LLVM_MINGW/x86_64-w64-mingw32/lib/libunwind.a" target/static/libunwind.dll.a
cargo build --locked --release --target x86_64-unknown-linux-gnu
(cd packaging && x86_64-w64-mingw32-windres external.rc -O coff -o ../target/static/external-icon.o)
cargo rustc --locked --release --target x86_64-pc-windows-gnullvm -- -L native=target/static -C link-arg=target/static/external-icon.o
cp target/x86_64-pc-windows-gnullvm/release/external.exe dist/EXTERNAL.exe
app=$(mktemp -d)
trap 'rm -rf "$app"' EXIT
cp packaging/external.{desktop,svg,png} COPYING NOTICES.txt packaging/LLVM-LICENSE.txt "$app/"
cp target/x86_64-unknown-linux-gnu/release/external "$app/AppRun"
chmod 755 "$app"
ln -s external.svg "$app/.DirIcon"
ARCH=x86_64 "$APPIMAGETOOL" --runtime-file "$APPIMAGE_RUNTIME" "$app" dist/EXTERNAL-x86_64.AppImage
