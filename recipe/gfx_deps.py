"""Fetch the sources the extra PCSX2 renderers need, at the versions PCSX2 itself pins.

The port carries PCSX2's own Windows dependency script (build-dependencies.bat). Its versions, download
addresses and SHA-256 checksums are read from there, so they always match the port's PCSX2:
  - DirectX-Headers (MIT, header-only), for the Direct3D 12 renderer
  - shaderc with glslang, SPIRV-Headers and SPIRV-Tools (Apache-2.0 / BSD), for the Vulkan renderer,
    which compiles its shaders while the game runs. PCSX2's patch to shaderc (shaderc-changes.patch) is applied.
Nothing from a game disc is involved. Downloads are kept in <dest>/downloads and checked every time.

usage: gfx_deps.py <port folder> <dest folder>
The sources end up in <dest>/src/DirectX-Headers and <dest>/src/shaderc."""
import hashlib, os, re, shutil, subprocess, sys, urllib.request, zipfile
from pathlib import Path

port, dest = Path(sys.argv[1]), Path(sys.argv[2])
scripts = port / 'thirdparty/pcsx2/.github/workflows/scripts'
bat = (scripts / 'windows/build-dependencies.bat').read_text(encoding='utf8', errors='replace')
patch = scripts / 'common/shaderc-changes.patch'

names = dict(re.findall(r'^set (\w+)=(\S+)\s*$', bat, re.M))
expand = lambda s: re.sub(r'%(\w+)%', lambda m: names[m[1]], s)
files = {}
for name, url, sha in re.findall(r'call :downloadfile "([^"]+)" "?([^" ]+)"? ([0-9a-f]{64})', bat):
    files[expand(name)] = (expand(url), sha)


def fetch(name):
    url, sha = files[name]
    path = dest / 'downloads' / name
    path.parent.mkdir(parents=True, exist_ok=True)
    def ok():
        return path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == sha
    if not ok():
        print(f'Downloading {name}', flush=True)
        tmp = path.with_suffix('.part')
        with urllib.request.urlopen(url, timeout=120) as r, open(tmp, 'wb') as f:
            shutil.copyfileobj(r, f)
        tmp.replace(path)
        if not ok():
            path.unlink()
            sys.exit(f'{name} from {url} does not match the checksum PCSX2 pins for it.')
    return path


def unzip(name, into):
    with zipfile.ZipFile(fetch(name)) as z:
        top = z.namelist()[0].split('/')[0]
        z.extractall(into)
    return into / top


src = dest / 'src'
shutil.rmtree(src, ignore_errors=True)
src.mkdir(parents=True)
dx = unzip(f"DirectX-Headers-{names['DXHEADERS']}.zip", src)
shaderc = unzip(f"shaderc-{names['SHADERC']}.zip", src)
third = shaderc / 'third_party'
for part, short in (('glslang', 'SHADERC_GLSLANG'), ('spirv-headers', 'SHADERC_SPIRVHEADERS'), ('spirv-tools', 'SHADERC_SPIRVTOOLS')):
    folder = unzip(f'shaderc-{part}-{names[short]}.zip', third)
    folder.rename(third / part)
subprocess.run(['git', 'apply', '--whitespace=nowarn', str(patch.resolve())], cwd=shaderc, check=True)
dx.rename(src / 'DirectX-Headers')
shaderc.rename(src / 'shaderc')
print(f"DirectX-Headers {names['DXHEADERS']} and shaderc {names['SHADERC']} ready")
