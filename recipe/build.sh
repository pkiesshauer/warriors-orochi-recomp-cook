#!/usr/bin/env bash
source "$RECOMP_LIB"

# Follows the port's own steps (tools/workflow.py, tools/make_helper.py), which expect
# Visual Studio on Windows, with clang + MinGW in this container instead.
PS2RECOMP_REPO=https://github.com/ran-j/PS2Recomp.git
PS2RECOMP_CACHE=$WORK/PS2Recomp.git
# Programs that run during the build. On Windows the one compiler does both.
if [[ -n "${RECOMP_DIRECT:-}" ]]; then HOST_CC=x86_64-w64-mingw32-clang; HOST_CXX=x86_64-w64-mingw32-clang++; EXE=.exe; HOST_LINK=(-DCMAKE_EXE_LINKER_FLAGS=-static)
else HOST_CC=clang; HOST_CXX=clang++; EXE=; HOST_LINK=(); fi
HOST_TOOLS=$WORK/build-host      # recompiler, runs here
DUMP_BUILD=$WORK/build-dump      # VU1 decode exporter, runs here (path also in port_cmake.py)
WIN_BUILD=$WORK/build-win        # the Windows programs
DEST="Warriors Orochi"
STAGE="$WORK/$DEST"
TOTAL=8

LLVM_MINGW_DIR="${LLVM_MINGW_DIR:-/opt/llvm-mingw}"
export LLVM_MINGW_DIR
DIRECT="${RECOMP_DIRECT:-}"

DISC=$(input_path disc)
[[ -f "$DISC" ]] || fail "The Warriors Orochi disc image (.iso) could not be read."

# Building with one job per CPU thread can run out of memory: allow 1.5 GB per job.
MEM_MB=$(awk '/MemAvailable|MemFree/ {if ($2 > m) m = $2} END {print int(m / 1024)}' /proc/meminfo)
MAX_JOBS=$((MEM_MB / 1536))
(( MAX_JOBS >= 1 )) || MAX_JOBS=1
(( JOBS <= MAX_JOBS )) || JOBS=$MAX_JOBS
info "Memory available: $MEM_MB MB; using $JOBS parallel jobs"
(( MEM_MB >= 3500 )) || warn "Only $MEM_MB MB of memory is free. If the build fails, close other programs and try again."

# Each stage below runs only when something it depends on changed since the last good build (lib.sh's stage_*).
# Untouched files keep their dates, so the compile after them redoes only what changed.
# Raise the number in a key when its step's commands here change.
SOURCE_KEY=$(stage_key source 1 "${RECIPE_COMMIT:-}" "${REPO_REF:-}" "$DIRECT" "${ENGLISH_SETUP:-true}" \
    @"$RECIPE/port_cmake.py" @"$RECIPE/port_sources.py" @"$RECIPE/english.py" @"$RECIPE/utf8.manifest" @"$RECIPE/disc_overlay.py" @"$RECIPE/setup_mods.py" @"$RECIPE/renderers.py")
toolchain_commit() { python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1]))["ps2recomp_commit"])' "$SRC/config/toolchain.json"; }

step 1 $TOTAL "Getting the port's source"
if stage_fresh source "$SOURCE_KEY" && [[ -d "$SRC/.git" && -d "$SRC/vendor/PS2Recomp/.git" ]]; then
    info "The port's source and this recipe's changes to it are as in the last build: kept"
    echo "##source $(git -C "$SRC" rev-parse HEAD)" >&2
    PS2RECOMP_COMMIT=$(toolchain_commit)
else
    stage_start source; stage_start translate; stage_start vu # a fresh checkout has no translation in it
    fetch_source
    PS2RECOMP_COMMIT=$(toolchain_commit)
    [[ "$PS2RECOMP_COMMIT" =~ ^[0-9a-f]{40}$ ]] || fail "The port doesn't name a valid PS2Recomp version."
    [[ -d "$PS2RECOMP_CACHE" ]] || { git clone --quiet --bare "$PS2RECOMP_REPO" "$PS2RECOMP_CACHE.tmp"; mv "$PS2RECOMP_CACHE.tmp" "$PS2RECOMP_CACHE"; }
    git -C "$PS2RECOMP_CACHE" cat-file -e "$PS2RECOMP_COMMIT^{commit}" 2>/dev/null \
        || git -C "$PS2RECOMP_CACHE" fetch --quiet origin "$PS2RECOMP_COMMIT"
    mkdir -p "$SRC/vendor" "$SRC/local" "$SRC/logs" "$SRC/relatorios"
    rm -rf "$SRC/vendor/PS2Recomp"
    git clone --quiet --no-checkout "$PS2RECOMP_CACHE" "$SRC/vendor/PS2Recomp"
    git -C "$SRC/vendor/PS2Recomp" -c advice.detachedHead=false checkout --quiet "$PS2RECOMP_COMMIT"
    cd "$SRC"
    python3 -I -c "
import sys; sys.path.insert(0, 'tools')
import workflow; workflow.apply_runtime_patches()"
    python3 -I "$RECIPE/port_cmake.py" "$SRC"
    python3 -I "$RECIPE/port_sources.py" "$SRC"
    python3 -I "$RECIPE/disc_overlay.py" "$SRC"
    if [[ "${ENGLISH_SETUP:-true}" == "true" ]]; then
        python3 -I "$RECIPE/english.py" "$SRC"
    fi
    python3 -I "$RECIPE/setup_mods.py" "$SRC" # after english.py, which rewrites the setup from git
    python3 -I "$RECIPE/renderers.py" "$SRC"
    if [[ -n "$DIRECT" ]]; then
        # The scripts expect the disc beside the port's folder under this exact name. Links need admin rights
        # on Windows, and a copy takes 2.5 GB: point the scripts at the disc instead.
        sed -i -E "s#(ROOT|PORT\.parent)/'Warriors Orochi \(USA\)\.iso'#Path(__import__('os').environ['INPUT_DISC'])#" tools/inspect_game.py tools/analyze_overlay.py
    fi
    stage_done source "$SOURCE_KEY"
fi
info "PS2Recomp $PS2RECOMP_COMMIT"

step 2 $TOTAL "Building the recompiler"
cd "$SRC"
CC=$HOST_CC CXX=$HOST_CXX cmake -S vendor/PS2Recomp -B "$HOST_TOOLS" -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DPS2X_BUILD_TEST=OFF -DPS2X_BUILD_STUDIO=OFF -DPS2X_ENABLE_DEBUG_UI=OFF -DPS2X_BUILD_RUNTIME=OFF -Wno-dev "${HOST_LINK[@]}"
cmake --build "$HOST_TOOLS" --target ps2_analyzer ps2_recomp --parallel "$JOBS"
# The port's scripts look for the Visual Studio output names.
mkdir -p build-tools/ps2xRecomp/Release build-tools/ps2xAnalyzer/Release
cp "$HOST_TOOLS/ps2xRecomp/ps2_recomp$EXE" build-tools/ps2xRecomp/Release/ps2_recomp.exe
cp "$HOST_TOOLS/ps2xAnalyzer/ps2_analyzer$EXE" build-tools/ps2xAnalyzer/Release/ps2_analyzer.exe

step 3 $TOTAL "Recompiling your game"
# The scripts expect the disc beside the port's folder under this exact name (without Docker see step 1).
[[ -n "$DIRECT" ]] || ln -sfn "$DISC" "$(dirname "$SRC")/Warriors Orochi (USA).iso"
TRANSLATE_KEY=$(stage_key translate 1 "$SOURCE_KEY" "${INPUT_DISC_SHA1:-$(input_variant disc)}")
if stage_fresh translate "$TRANSLATE_KEY" && [[ -d generated ]]; then
    info "The recompiler and your disc are as in the last build: the translated code is kept"
else
    stage_start translate; stage_start vu
    python3 -I -c "
import sys; sys.path.insert(0, 'tools')
import inspect_game; inspect_game.main()" >/dev/null || fail "This disc image isn't the unmodified Warriors Orochi (USA, SLUS-21662)."
    python3 tools/workflow.py analyze
    python3 tools/workflow.py generate
    python3 -I -c "
import sys; sys.path.insert(0, 'tools')
import generate_supplemental, apply_game_patches
generate_supplemental.ensure(); apply_game_patches.ensure()"
    stage_done translate "$TRANSLATE_KEY"
fi
info "$(find generated -name '*.cpp' | wc -l) source files generated"

step 4 $TOTAL "Preparing the fast 3D code"
# Without these, every battle runs on an interpreter at about 3 fps.
VU_KEY=$(stage_key vu 1 "$TRANSLATE_KEY" @"$RECIPE/vu_images.py")
if stage_fresh vu "$VU_KEY"; then
    info "The fast 3D programs are as in the last build: kept"
else
    stage_start vu
    python3 -I "$RECIPE/vu_images.py" "$SRC"
    stage_done vu "$VU_KEY"
fi
if [[ -z "$DIRECT" ]]; then # on Windows the main build makes and runs it
CC=clang CXX=clang++ cmake -S vendor/PS2Recomp -B "$DUMP_BUILD" -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_CXX_FLAGS=-msse4.2 -DPS2X_BUILD_TEST=OFF -DPS2X_BUILD_STUDIO=OFF -DPS2X_BUILD_RUNTIME=ON \
    -DPS2X_ENABLE_DEBUG_UI=OFF -DPS2X_ENABLE_FFMPEG=ON -DOROCHI_PCSX2_GS=OFF \
    -DCMAKE_PROJECT_TOP_LEVEL_INCLUDES="$SRC/config/attach_game.cmake" -Wno-dev
cmake --build "$DUMP_BUILD" --target orochi_vu1_dump --parallel "$JOBS"
fi

step 5 $TOTAL "Compiling the game for Windows (this takes a few minutes)"
# Direct3D 12 needs DirectX-Headers; Vulkan needs shaderc_shared.dll, which compiles its shaders while the game
# runs. Both at the versions the port's PCSX2 pins, fetched and checked by gfx_deps.py; shaderc is built once.
GFX=$WORK/gfx
GFX_PINS="$SRC/thirdparty/pcsx2/.github/workflows/scripts"
GFX_KEY=$(stage_key gfx 1 "$DIRECT" @"$RECIPE/gfx_deps.py" @"$RECIPE/llvm-mingw.cmake" \
    @"$GFX_PINS/windows/build-dependencies.bat" @"$GFX_PINS/common/shaderc-changes.patch")
if stage_fresh gfx "$GFX_KEY" && [[ -f "$GFX/shaderc_shared.dll" && -d "$GFX/src/DirectX-Headers" ]]; then
    info "The Vulkan shader compiler and the Direct3D 12 headers are as in the last build: kept"
else
    stage_start gfx
    rm -rf "$GFX/build-shaderc" "$GFX/shaderc_shared.dll"
    python3 -I "$RECIPE/gfx_deps.py" "$SRC" "$GFX"
    info "Building the Vulkan shader compiler (shaderc), once"
    cmake -S "$GFX/src/shaderc" -B "$GFX/build-shaderc" -G Ninja -DCMAKE_BUILD_TYPE=Release \
        -DCMAKE_TOOLCHAIN_FILE="$RECIPE/llvm-mingw.cmake" -DSHADERC_SKIP_TESTS=ON -DSHADERC_SKIP_EXAMPLES=ON \
        -DSHADERC_SKIP_COPYRIGHT_CHECK=ON -DSHADERC_SKIP_INSTALL=ON "-DCMAKE_SHARED_LINKER_FLAGS=-static -s" \
        -DPython3_EXECUTABLE="$(python3 -I -c 'import sys; print(sys.executable)')" -Wno-dev
    cmake --build "$GFX/build-shaderc" --target shaderc_shared --parallel "$JOBS"
    cp "$GFX/build-shaderc/libshaderc/libshaderc_shared.dll" "$GFX/shaderc_shared.dll"
    stage_done gfx "$GFX_KEY"
fi
cmake -S vendor/PS2Recomp -B "$WIN_BUILD" -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_TOOLCHAIN_FILE="$RECIPE/llvm-mingw.cmake" \
    -DPS2X_BUILD_TEST=OFF -DPS2X_BUILD_STUDIO=OFF -DPS2X_BUILD_RUNTIME=ON -DPS2X_ENABLE_DEBUG_UI=OFF \
    -DPS2X_ENABLE_FFMPEG=ON -DPS2X_ENABLE_AGRESSIVE_LOGS=OFF -DOROCHI_PCSX2_GS=ON \
    -DPS2X_ENABLE_RUNNER_UNITY_BUILD=ON -DPS2X_RUNNER_UNITY_BUILD_BATCH_SIZE=16 \
    -DCMAKE_PROJECT_TOP_LEVEL_INCLUDES="$SRC/config/attach_game.cmake" -Wno-dev \
    -DOROCHI_DXHEADERS="$GFX/src/DirectX-Headers" -DOROCHI_SHADERC="$GFX/src/shaderc"
cmake --build "$WIN_BUILD" --target ps2EntryRunner orochi_setup --parallel "$JOBS"
TRANSLATED=$(grep -c '^void VU1TranslationAccess::program<' "$WIN_BUILD/vu1/generated/vu1_translated.cpp" || true)
(( TRANSLATED > 0 )) || fail "The fast 3D code was not generated, so battles would be unplayably slow."
info "$TRANSLATED fast 3D programs built in"

step 6 $TOTAL "Putting the game folder together"
BIN=$WIN_BUILD/ps2xRuntime
rm -rf "$STAGE"
mkdir -p "$STAGE/shader-cache-seed"
# FFmpeg's DLLs are downloaded by the build without a checksum; the port's config has one.
FFMPEG_ZIP=$(find "$WIN_BUILD" -name 'ffmpeg-*-shared.zip' -print -quit)
FFMPEG_SHA=$(python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1]))["sha256"])' "$SRC/config/ffmpeg-windows.json")
[[ -n "$FFMPEG_ZIP" ]] || fail "The FFmpeg download was not found."
echo "$FFMPEG_SHA  $FFMPEG_ZIP" | sha256sum --quiet -c - || fail "The FFmpeg download doesn't match its checksum. Try again with Clean build ticked."
cp "$BIN/WarriorsOrochi.exe" "$BIN/WarriorsOrochi-Setup.exe" "$BIN"/*.dll "$STAGE/"
cp -r "$BIN/pcsx2-resources" "$STAGE/"
cp "$GFX/shaderc_shared.dll" "$STAGE/" # for the Vulkan renderer
# Ready-made shaders, so the first battle doesn't stutter while compiling them.
python3 -I - "$SRC/assets/shader-cache-seed.zip" "$STAGE/shader-cache-seed" <<'PY'
import sys, zipfile
from pathlib import Path
with zipfile.ZipFile(sys.argv[1]) as z:
    for i in z.infolist():
        if not i.is_dir(): (Path(sys.argv[2]) / Path(i.filename).name).write_bytes(z.read(i))
PY
# Texts go into docs/: launchers take loose files that a build changed for saves.
mkdir -p "$STAGE/docs"
cp "$SRC/LICENSE" "$SRC/NOTICES.md" "$STAGE/docs/"
# shaderc_shared.dll is built from these; their licences go with it.
mkdir -p "$STAGE/docs/shaderc-licenses"
cp "$GFX/src/shaderc/LICENSE" "$STAGE/docs/shaderc-licenses/shaderc.txt"
cp "$GFX/src/shaderc/third_party/glslang/LICENSE.txt" "$STAGE/docs/shaderc-licenses/glslang.txt"
cp "$GFX/src/shaderc/third_party/spirv-tools/LICENSE" "$STAGE/docs/shaderc-licenses/spirv-tools.txt"
cp "$GFX/src/shaderc/third_party/spirv-headers/LICENSE" "$STAGE/docs/shaderc-licenses/spirv-headers.txt"
# Lets launchers such as Quiver show the game's settings.
cp "$RECIPE/recomplauncher.json" "$STAGE/"
sed 's/$/\r/' "$RECIPE/README-player.txt" > "$STAGE/docs/README.txt"
printf 'WarriorsOrochi-PCPort %s\r\nPS2Recomp %s\r\nBuilt with the Recomp Cook recipe "warriors-orochi"\r\n' \
    "$(git -C "$SRC" rev-parse HEAD)" "$PS2RECOMP_COMMIT" > "$STAGE/docs/BUILD_INFO.txt"

# Everything the programs need must be in the folder or part of Windows.
for f in "$STAGE"/*.exe "$STAGE"/*.dll; do
    while IFS= read -r dll; do
        case "${dll,,}" in
            libc++.dll|libunwind.dll|libwinpthread*|libgcc*|libstdc++*|vcruntime*|msvcp*)
                [[ -f "$STAGE/$dll" ]] || fail "$(basename "$f") needs $dll, which isn't part of Windows." ;;
        esac
    done < <("$LLVM_MINGW_DIR/bin/llvm-objdump" -p "$f" | sed -n 's/^[[:space:]]*DLL Name: //p' | tr -d '\r')
done

step 7 $TOTAL "Copying the game to your output folder"
# data/ (saves) and orochi-settings.ini belong to the player: never replaced. Only the disc's
# location is filled in, so the game finds it without asking.
rm -rf "${OUT:?}/$DEST/pcsx2-resources" "${OUT:?}/$DEST/shader-cache-seed"
# Where recipe 1.1.0 and earlier put the texts.
rm -f "${OUT:?}/$DEST"/{README.txt,BUILD_INFO.txt,LICENSE,NOTICES.md}
publish "$STAGE"
python3 -I - "$OUT/$DEST/orochi-settings.ini" "${INPUT_DISC_HOST:-}" <<'PY'
import sys
from pathlib import Path
path, host = Path(sys.argv[1]), sys.argv[2]
lines = path.read_text(encoding='utf8').splitlines() if path.exists() else []
if host:
    lines = [line for line in lines if not line.startswith('disc=')] + ['disc=' + host]
    path.write_text('\n'.join(lines) + '\n', encoding='utf8')
PY
rm -rf "$STAGE"

step 8 $TOTAL "Japanese voices"
# A mod made from the player's own Japanese disc, read by the game through mods/disc-overlay.txt (see
# disc_overlay.py). The setup program's Mods tab (setup_mods.py) switches it with japanese_voices in
# orochi-settings.ini, so switching needs no build; the recipe setting JAPANESE_VOICES decides whether it is made.
MODS="$OUT/$DEST/mods"
JP_VOICES="$MODS/japanese-voices"
mkdir -p "$MODS"
JP_ABOUT="The voice acting from your Musou Orochi disc (Japan): its LINKDATA.ANS, read in place of the US one. Text stays English."
mods_list() { # the Mods tab's list; $1 = why the mod isn't made, or empty when it is
    echo "# The setup program's Mods tab (WarriorsOrochi-Setup.exe). Written by the recipe on every build."
    echo "[japanese_voices]"
    echo "name=Voices"
    echo "on=Japanese"
    echo "off=English"
    echo "default=on"
    echo "about=$JP_ABOUT"
    [[ -z "$1" ]] || echo "missing=$1"
}
if [[ "${JAPANESE_VOICES:-true}" != "true" ]]; then
    rm -f "$MODS/disc-overlay.txt"
    mods_list "Japanese voices aren't made. In Recomp Cook, tick \"Japanese voice mod\", choose your Musou Orochi disc (Japan) and Run. In Quiver, choose the disc when Recomp Cook asks during the next update." > "$MODS/mods.txt"
    info "The Japanese voice mod is off (the setting). The game uses the English voices."
elif [[ -z "${INPUT_JPDISC:-}" ]]; then
    rm -f "$MODS/disc-overlay.txt"
    mods_list "Japanese voices aren't made: they need your Musou Orochi disc (Japan). Choose it in Recomp Cook and Run, or put it next to the US disc." > "$MODS/mods.txt"
    info "For Japanese voices, choose your Japanese disc (Musou Orochi, SLPM-66721) under Files and folders."
else
    JP_VOICES_KEY=$(stage_key jp-voices 1 "${INPUT_DISC_SHA1:-}" "${INPUT_JPDISC_SHA1:-}" @"$RECIPE/jp_voices.py")
    mod_files() { sed -n 's/^[0-9]* [0-9]* "\(.*\)".*/\1/p' "$JP_VOICES/overlay.txt"; }
    mod_complete() {
        [[ -f "$JP_VOICES/overlay.txt" && "$(cat "$JP_VOICES/.made-from" 2>/dev/null)" == "$JP_VOICES_KEY" ]] || return 1
        local f; while read -r f; do [[ -f "$MODS/$f" ]] || return 1; done < <(mod_files)
    }
    if mod_complete; then
        info "The Japanese voices are already made from your discs: kept"
    else
        rm -f "$JP_VOICES/.made-from"
        python3 -I "$RECIPE/jp_voices.py" "$INPUT_DISC" "$INPUT_JPDISC" "$JP_VOICES"
        printf '%s' "$JP_VOICES_KEY" > "$JP_VOICES/.made-from"
    fi
    # The game skips the ranges after [when japanese_voices] when orochi-settings.ini has japanese_voices=off.
    { echo "# Disc sectors the game reads from mod files instead of the disc. Written by the recipe on every build."
      echo 'settings "../orochi-settings.ini"'
      echo "[when japanese_voices]"
      cat "$JP_VOICES/overlay.txt"; } > "$MODS/disc-overlay.txt"
    mods_list "" > "$MODS/mods.txt"
    # Reported as built, so an update check finds a deleted list or mod file and runs this step again.
    echo "##published $DEST/mods/disc-overlay.txt" >&2
    mod_files | while read -r f; do echo "##published $DEST/mods/$f" >&2; done
    info "The Japanese voice mod is made. Switch between Japanese and English voices in WarriorsOrochi-Setup.exe, on the Mods tab."
fi
echo "##published $DEST/mods/mods.txt" >&2
info "Play with WarriorsOrochi.exe in \"$DEST\"."
done_ok
