#!/usr/bin/env bash
source "$RECOMP_LIB"

# Any PS2 game as a Windows program, with exoteric33's ps2-native-recomp (MIT): its own scripts do the work
# (scripts/setup.sh builds the translators, scripts/port.sh reads the disc, translates, test-runs and compiles).
# This recipe runs them with Recomp Cook's portable tools and packs the result into a folder that runs on its own.
# A recipe for one game puts a game.sh beside this file, which sets the GAME_* values below and may add a hook.
GAME_NAME=""         # port.sh's name for the game (folder names); empty = from the disc's boot program
GAME_FOLDER=""       # the folder in the output; empty = "PS2 <serial>"
GAME_ENTRIES=()      # extra entry points (hex) for games/<name>/entries.txt, found by hand
GAME_SECTION=""      # the PCSX2 patch section for the widescreen setting; empty = the first one that says 16:9
[[ -f "$RECIPE/game.sh" ]] && source "$RECIPE/game.sh"
TOTAL=5

DISC=$(input_path disc)
[[ -f "$DISC" ]] || fail "The disc image (.iso) could not be read."
DISC_HOST="${INPUT_DISC_HOST:-$DISC}"
export PS2_JOBS="$JOBS"
# port.sh and setup.sh are scripts of their own, so they don't see lib.sh's python3 function: give them the Python on the PATH.
command -v python > /dev/null || fail "Python is missing from the portable tools."
# Its download scripts unpack zips with unzip, or else with Windows' own tar; the portable tools have neither (Git's tar is GNU
# tar, which can't read zips). This stand-in takes the one form they use: unzip -o -q FILE -d DIR.
unzip() {
    local file="" dir="."
    while [[ $# -gt 0 ]]; do case "$1" in -o|-q) ;; -d) dir="$2"; shift ;; *) file="$1" ;; esac; shift; done
    python -X utf8 -I -c 'import sys, zipfile; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])' "$file" "$dir"
}
export -f unzip

SOURCE_KEY=$(stage_key source 1 "${RECIPE_COMMIT:-}" "${REPO_REF:-}")

step 1 $TOTAL "Getting ps2-native-recomp"
if stage_fresh source "$SOURCE_KEY" && [[ -d "$SRC/.git" ]]; then
    info "The recompiler's source is as in the last build: kept"
    echo "##source $(git -C "$SRC" rev-parse HEAD)" >&2
else
    stage_start source; stage_start setup # a fresh checkout has nothing built in it
    fetch_source
    stage_done source "$SOURCE_KEY"
fi
cd "$SRC"

step 2 $TOTAL "Building the recompiler"
SETUP_KEY=$(stage_key setup 1 "$SOURCE_KEY")
if stage_fresh setup "$SETUP_KEY" && [[ -f build/tools/eerecomp.exe ]]; then
    info "The recompiler is as in the last build: kept"
else
    stage_start setup
    # Downloads wgpu-native, SDL2 and DXC from their own release pages (checked against the checksums in the script).
    bash scripts/setup.sh --native-only
    stage_done setup "$SETUP_KEY"
fi

# The disc's boot program (SYSTEM.CNF's BOOT2 line), read the way port.sh reads it.
PEEK="$WORK/peek"
rm -rf "$PEEK"; mkdir -p "$PEEK"
python -X utf8 -I scripts/disc.py extract "$DISC" "$PEEK" SYSTEM.CNF > /dev/null 2>&1 || true
[[ -f "$PEEK/SYSTEM.CNF" ]] || fail "This disc image has no SYSTEM.CNF: it isn't a PlayStation 2 game disc, or the image is damaged."
BOOT=$(tr '\r' '\n' < "$PEEK/SYSTEM.CNF" | awk -f scripts/boot2.awk)
PROGRAM=${BOOT#*:}; PROGRAM=${PROGRAM#"${PROGRAM%%[!\\/]*}"}; PROGRAM=${PROGRAM%;*}
[[ -n "$PROGRAM" ]] || fail "This disc doesn't name a PlayStation 2 boot program. PlayStation 1 discs can't be built with this recipe."
[[ "$PROGRAM" =~ ^[A-Za-z0-9._-]+$ ]] || fail "The disc names an unusual boot program ($BOOT), so it isn't used."
SERIAL=$(tr '_.' '-' <<< "${PROGRAM^^}" | sed -E 's/^([A-Z]+)-([0-9]+)-([0-9]+)$/\1-\2\3/')
NAME="${GAME_NAME:-${PROGRAM,,}}"
FOLDER="${GAME_FOLDER:-PS2 $SERIAL}"
info "Game: $SERIAL (boot program $PROGRAM)"

step 3 $TOTAL "Looking for a widescreen patch"
PORT_ARGS=()
if [[ "${WIDESCREEN:-true}" == "true" ]]; then
    PNACH_DIR="$WORK/pnach/$NAME"
    rm -rf "$PNACH_DIR"; mkdir -p "$PNACH_DIR"
    # From PCSX2's public patch collection (github.com/PCSX2/pcsx2_patches), downloaded on this PC only.
    if FOUND=$(python -X utf8 -I scripts/pnach.py fetch "$DISC" --out "$PNACH_DIR" --json 2> "$PNACH_DIR/fetch.log"); then
        PICK=$(python -X utf8 -I -c '
import json, sys
d = json.loads(sys.argv[1]); want = sys.argv[2]
file = d.get("name") or ""
names = [s["name"] for s in d.get("sections", []) if (s["name"] == want if want else s.get("widescreen"))]
print(file); print(names[0] if names else "")' "$FOUND" "$GAME_SECTION" 2>> "$PNACH_DIR/fetch.log") || PICK=""
        PFILE=$(sed -n 1p <<< "$PICK"); PSECTION=$(sed -n 2p <<< "$PICK")
        PFILE="$PNACH_DIR/$PFILE"
        if [[ -n "$PSECTION" && -f "$PFILE" ]]; then
            info "Using PCSX2's patch \"$PSECTION\""
            PORT_ARGS=(--pnach "$PFILE" --pnach-section "$PSECTION" --widescreen)
        else
            warn "PCSX2's patch collection has no widescreen patch for this game: it is built in 4:3."
        fi
    else
        warn "Couldn't get PCSX2's patches for this game (no file for it, or no connection): it is built in 4:3."
        sed 's/^/    /' "$PNACH_DIR/fetch.log" >&2 || true
    fi
else
    info "Widescreen is off: the game is built in 4:3"
fi

step 4 $TOTAL "Recompiling your game (several minutes)"
ROUNDS="${EXPLORE_ROUNDS:-16}"
PORT_KEY=$(stage_key "port-$NAME" 1 "$SETUP_KEY" "${INPUT_DISC_SHA1:-$DISC}" "${PORT_ARGS[*]##*/}" "$ROUNDS" "${GAME_ENTRIES[*]}")
GAME_DIR="$SRC/games/$NAME"
if stage_fresh "port-$NAME" "$PORT_KEY" && [[ -f "build/native-$NAME/ps2run.exe" ]]; then
    info "Your disc and the recompiler are as in the last build: the game is kept"
else
    stage_start "port-$NAME"
    mkdir -p "$GAME_DIR"
    for e in "${GAME_ENTRIES[@]}"; do grep -qix "$e" "$GAME_DIR/entries.txt" 2> /dev/null || echo "$e" >> "$GAME_DIR/entries.txt"; done
    # Its steps: read the disc, translate the boot program to C++, run it without a window to find code the first pass
    # missed (up to $ROUNDS times), compile the vector unit programs those runs saw, and build ps2run.exe.
    bash scripts/port.sh "$NAME" "$DISC" --native-only --rounds "$ROUNDS" "${PORT_ARGS[@]}" 2>&1 | tee "$WORK/port-$NAME.log" >&2 \
        || fail "The recompiler stopped while building this game. The log above says where; this game may not work with ps2-native-recomp yet."
    [[ -f "build/native-$NAME/ps2run.exe" ]] || fail "The recompiler finished without a program for this game."
    stage_done "port-$NAME" "$PORT_KEY"
fi

step 5 $TOTAL "Copying the game to your output folder"
DEST="$OUT/$FOLDER"
mkdir -p "$DEST/game"
cp "build/native-$NAME"/*.exe "build/native-$NAME"/*.dll "$DEST/"
# The game's folder without what only the build needed. Saves, keys and what was translated while playing stay.
for f in "$GAME_DIR"/*; do
    case "$(basename "$f")" in
        disc.iso|shots|explore*|misses.txt|logs|states|*.ps2) ;;
        *) cp -r "$f" "$DEST/game/" ;;
    esac
done
# The program to start: the patched one when patches were applied, the joined one for games that need it, else the disc's.
if [[ -f "$GAME_DIR/patched/$PROGRAM" ]]; then ELF="game\\patched\\$PROGRAM"
elif [[ -f "$GAME_DIR/core.elf" ]]; then ELF="game\\core.elf"
else ELF="game\\disc\\$PROGRAM"; fi
EXTRA=""
[[ " ${PORT_ARGS[*]} " == *" --widescreen "* ]] && EXTRA+=" --widescreen"
[[ -f "$GAME_DIR/patches.txt" && ${#PORT_ARGS[@]} -gt 0 ]] && EXTRA+=" --patches \"%~dp0game\\patches.txt\""

# The compiler for code the test runs didn't reach, translated while playing (ps2run looks in compiler\ beside itself).
# Only the parts for 64-bit Windows programs: about 410 MB instead of 740.
LLVM="${LLVM_MINGW_DIR:?}"
if [[ "$(cat "$DEST/compiler/version.txt" 2> /dev/null)" != "$(basename "$LLVM")" ]]; then
    info "Copying the compiler the game uses while playing"
    rm -rf "$DEST/compiler"; mkdir -p "$DEST/compiler/bin"
    cp -r "$LLVM/include" "$LLVM/lib" "$LLVM/x86_64-w64-mingw32" "$LLVM/LICENSE.TXT" "$DEST/compiler/"
    for f in clang.exe clang++.exe clang-[0-9]*.exe clang-target-wrapper.exe ld.lld.exe lld.exe libLLVM-*.dll libclang-cpp.dll \
             libc++.dll libunwind.dll libwinpthread-1.dll mingw32-common.cfg llvm-ar.exe llvm-dlltool.exe x86_64-w64-mingw32-* x86_64-*.cfg; do
        for g in "$LLVM"/bin/$f; do [[ -f "$g" ]] && cp "$g" "$DEST/compiler/bin/"; done
    done
    basename "$LLVM" > "$DEST/compiler/version.txt"
fi

SCALE="${SCALE:-2}"
WIN_DISC=$(sed 's#/#\\#g' <<< "$DISC_HOST")
cat > "$DEST/Play.cmd" <<EOF
@echo off
rem Starts $SERIAL. The disc image has to stay where it was when the game was built:
rem $WIN_DISC
rem PS2_SCALE: 1 = PlayStation 2 resolution, 2 to 4 = sharper (needs a stronger graphics card).
set PS2_SCALE=$SCALE
cd /d "%~dp0"
start "" "%~dp0ps2run.exe" "%~dp0$ELF" --disc "$WIN_DISC" --window --game-dir "%~dp0game" --memcard "%~dp0game\\memory-card.ps2"$EXTRA
EOF
sed -i 's/$/\r/' "$DEST/Play.cmd"
cp "$RECIPE/README-player.txt" "$DEST/README.txt"
echo "##published $FOLDER" >&2
info "Start the game with Play.cmd in $FOLDER. F1 in the game shows the keys."
done_ok
