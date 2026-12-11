"""Make the PCSX2 pieces of the port compile with clang + MinGW. Starts from git's copy of each file."""
import subprocess, sys
from pathlib import Path
root = Path(sys.argv[1])
MS = '#if defined(_MSC_VER) || defined(__MINGW32__)'
def patch(name, *swaps):
    path = 'thirdparty/pcsx2/' + name
    text = subprocess.run(['git', '-C', str(root), 'show', 'HEAD:' + path], check=True, capture_output=True).stdout.decode('utf8')
    for old, new in swaps:
        assert old in text, (name, old)
        text = text.replace(old, new)
    target = root / path
    if target.read_bytes() != text.encode('utf8'):
        target.write_bytes(text.encode('utf8'))
# The Windows C library has the aligned allocator these fall back to on MSVC.
patch('common/BitUtils.h', ('#ifdef _MSC_VER', MS))
patch('common/HeapArray.h', ('#ifdef _MSC_VER', MS))
patch('common/AlignedMalloc.h', ('#ifdef _MSC_VER', MS), ('#if !defined(_MSC_VER)', '#if !defined(_MSC_VER) && !defined(__MINGW32__)'))
# MinGW's headers are lower case; Linux file names are case sensitive. On Windows these would include themselves.
shim = root / 'local/win-headers'
shim.mkdir(parents=True, exist_ok=True)
for name in () if sys.platform == 'win32' else ('Windows.h', 'DbgHelp.h', 'KnownFolders.h', 'ShlObj.h', 'VersionHelpers.h', 'WinSock2.h', 'WeakReference.h', 'Psapi.h', 'Unknwn.h', 'Inspectable.h'):
    (shim / name).write_text(f'#include <{name.lower()}>\n')
# MinGW's d3d11.h leaves out this C++ helper.
patch('pcsx2/GS/Renderers/DX11/GSTexture11.cpp', ('CD3D11_BOX', 'D3D11_BOX'))
(shim / 'orochi_std.h').write_text('''#pragma once
#ifdef __cplusplus
// Standard headers MSVC pulls in by itself; before winwil, whose copy of libc++'s traits reuses its include guards.
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <functional>
#include <memory>
#include <ranges>
#endif
// Before PCSX2 redefines __forceinline without 'inline': Windows' own inline functions would become duplicate symbols.
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
''')
# As on MSVC, __forceinline implies inline; without it every Windows and winwil inline function is defined once per file.
patch('common/Pcsx2Defs.h',
      ('#define __forceinline __attribute__((always_inline, unused))', '#define __forceinline inline __attribute__((always_inline, unused))'),
      ('#define __forceinline_odr __forceinline inline', '#define __forceinline_odr __forceinline'))
# The port takes every path as UTF-8, but Windows gives programs the PC's own code page unless they ask for UTF-8:
# without this the game quits at once in a folder with an umlaut. Number 24 is the resource type for a manifest.
(root / 'local/utf8.manifest').write_bytes((Path(__file__).parent / 'utf8.manifest').read_bytes())
rc = root / 'src/orochi.rc'
text = subprocess.run(['git', '-C', str(root), 'show', 'HEAD:src/orochi.rc'], check=True, capture_output=True).stdout.decode('utf8')
rc.write_bytes((text.rstrip() + '\n1 24 "../local/utf8.manifest"\n').encode('utf8'))
