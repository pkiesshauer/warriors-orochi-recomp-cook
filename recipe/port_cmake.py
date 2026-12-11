"""Rewrite the port's MSVC-only CMake options for clang + MinGW (idempotent: starts from git's copy)."""
import subprocess, sys
root = sys.argv[1]
def original(name):
    return subprocess.run(['git', '-C', root, 'show', f'HEAD:config/{name}'], check=True, capture_output=True, text=True).stdout
def swap(text, old, new):
    assert old in text, old
    return text.replace(old, new)

t = original('attach_game.cmake')
t = swap(t, 'target_compile_options(orochi_setup PRIVATE $<$<COMPILE_LANGUAGE:CXX>:/utf-8>)', '')
t = swap(t, 'target_link_options(orochi_setup PRIVATE /ENTRY:mainCRTStartup)', '')
t = swap(t, 'set_target_properties(ps2EntryRunner PROPERTIES OUTPUT_NAME "WarriorsOrochi")',
 '''set_target_properties(ps2EntryRunner PROPERTIES OUTPUT_NAME "WarriorsOrochi")
    if(MINGW)
        # Same floating-point contract as /fp:strict: no contraction, rounding mode respected.
        target_compile_options(ps2EntryRunner PRIVATE -O2 -ffp-model=strict -Wno-everything)
        target_link_options(ps2EntryRunner PRIVATE -mwindows)
        target_link_libraries(ps2EntryRunner PRIVATE gdiplus)
    endif()''')
# In Docker the decode exporter must run on Linux, so a separate build makes it.
import os
if not os.environ.get('RECOMP_DIRECT'): t = swap(t, '"$<TARGET_FILE:orochi_vu1_dump>" "${WARRIORS_VU1_OUT}"', '"/work/build-dump/vu1/orochi_vu1_dump" "${WARRIORS_VU1_OUT}"')
t = swap(t, 'SKIP_PRECOMPILE_HEADERS TRUE)\n    if(MSVC)', '''SKIP_PRECOMPILE_HEADERS TRUE)
    if(MINGW)
        set_property(SOURCE "${WARRIORS_VU1_OUT}/vu1_translated.cpp" TARGET_DIRECTORY ps2EntryRunner APPEND PROPERTY COMPILE_OPTIONS -O3)
    endif()
    if(MSVC)''')
open(f'{root}/config/attach_game.cmake', 'w').write(t)

g = original('pcsx2_gs.cmake')
g = swap(g, 'target_compile_options(pcsx2_fmt PRIVATE /utf-8)', '')
g = swap(g, 'target_compile_options(pcsx2_fmt PUBLIC /utf-8)', '')
g = swap(g, '/Z7 /arch:AVX2 /fp:contract /GS- /Zc:__cplusplus /Zc:preprocessor /utf-8 /W0 /MP',
         '-O2 -mavx2 -mfma -mbmi -mbmi2 -mlzcnt -mpopcnt -ffp-contract=fast -fno-strict-aliasing -fms-extensions -w -include orochi_std.h -isystem ${WARRIORS_ROOT}/local/win-headers')
g = g.replace('/Zc:__cplusplus /Zc:preprocessor /utf-8 /arch:AVX2', '-mavx2 -mfma -mbmi -mbmi2 -fms-extensions -w -include orochi_std.h -isystem ${WARRIORS_ROOT}/local/win-headers')
g = swap(g, 'target_link_options(pcsx2_gs_probe PRIVATE /DEBUG)', '')
open(f'{root}/config/pcsx2_gs.cmake', 'w').write(g)
