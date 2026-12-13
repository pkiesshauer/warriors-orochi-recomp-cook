# Warriors Orochi for Windows, built from your own disc

A [Recomp Cook](https://github.com/pkiesshauer/recomp-cook) recipe that turns your own copy of **Warriors Orochi** (PlayStation 2, USA, SLUS-21662) into a Windows program, with widescreen and sharper graphics. It builds Seugildinho's [WarriorsOrochi-PCPort](https://github.com/Seugildinho/WarriorsOrochi-PCPort) on your PC.

**No game files are included or downloaded.** You need your own disc as an `.iso` file. The game's code is translated on your PC, and the result stays there. Don't share the finished game folder: it contains the game's program code.

## What you need

- Windows 10 or 11, 64-bit, with a processor that has AVX2 (most since 2015) and a DirectX 11 graphics card
- Your Warriors Orochi disc (USA) as an `.iso`, about 2.5 GB
- Optional, for Japanese voices: your Musou Orochi disc (Japan) as an `.iso`, about 3.5 GB, plus about 680 MB more space for the game folder
- About 6 GB of free space on drive C: while building, and an internet connection
- Docker Desktop is optional. Without it, Recomp Cook downloads portable build tools (about 330 MB) and shows you the list first.

## With Recomp Cook

1. Download `warriors-orochi-<version>-windows-x64.zip` from [Releases](../../releases) and unzip it into a folder of its own, for example in Documents. Not in Program Files: Recomp Cook updates itself in that folder.
2. Open `RecompCook.exe`. Windows SmartScreen may warn about an unknown app: click **More info**, then **Run anyway**. The recipe next to it is added on its own.
3. Choose your `.iso` and an output folder, and click **Run**. The first build takes 10 to 20 minutes.

Start the game with `WarriorsOrochi.exe`. `WarriorsOrochi-Setup.exe` changes graphics, sound, controls and cheats. Saves are in `data\mc0` inside the game folder. Keep the `.iso` where it is: the game reads it while you play.

**Updates:** when a new version is out, Recomp Cook shows **Update available** at the top when it starts. Click **Update**: it shows what's new, downloads the new version (replacing itself too when the release has a newer Recomp Cook), and then you click **Run**. With the build files kept, an update builds only what changed, usually in a few minutes or less.

## With Quiver

1. In Quiver, add this repository as an app from GitHub: `pkiesshauer/warriors-orochi-recomp-cook`.
2. Press **Play** and choose your `.iso`.
3. The first build takes 10 to 20 minutes. Afterwards Recomp Cook asks whether to keep the build files or delete them (you get the space back). You can also tick **Open the game's settings before it starts** to set graphics, sound and controls first.
4. After an update, Quiver runs Recomp Cook again at the next **Play**. With the build files kept, it builds only what changed: often nothing, so the game starts after a short check, otherwise usually a few minutes. With them deleted, it builds everything again, like the first time.

The game's settings (window size, graphics, sound) appear in Quiver's **Settings** tab.

## Japanese voices (optional)

To hear the original Japanese voice acting while keeping English text and subtitles, tick **Japanese voice mod** in Recomp Cook and choose your own **Musou Orochi** disc (PS2, Japan, SLPM-66721, as an `.iso`) in the **Japanese disc image** row that appears, then click **Run**. If the disc is in the same folder as the US disc, the row fills in by itself; that is also how Quiver finds it. The voices are copied into `Warriors Orochi\mods\japanese-voices`. Neither disc is changed.

- To switch between Japanese and English voices: open `WarriorsOrochi-Setup.exe` and use the **Mods** tab (Recomp Cook offers to open it after a build). It applies the next time the game starts, without building again.
- The story dialogue and narration, the officers' shouts and battle lines, and the five story videos with speech are Japanese. The ending video keeps the English voices for now.
- Japanese lines are often longer than the English ones; the subtitles keep the English timing.

## What's in here

`recipe/` is the recipe:

| File | Does |
|---|---|
| `recipe.json` | What it builds, from which commit, and the checksum of the one disc it accepts |
| `build.sh` | The build steps. The same script runs in Docker and without it |
| `Dockerfile` | The build tools when Docker is used |
| `port_sources.py`, `port_cmake.py`, `llvm-mingw.cmake` | Let the port, which upstream builds with Visual Studio, build with the free llvm-mingw compiler |
| `vu_images.py` | Rebuilds the port's fast 3D programs from your disc. It holds only file offsets and checksums |
| `disc_overlay.py` | Lets the game read parts of the disc from mod files in `mods\` instead, listed in `mods\disc-overlay.txt`; a game setting can switch each mod |
| `jp_voices.py` | Makes the Japanese voices mod from your two discs. It holds only positions and sizes |
| `english.py` | Translates the port's setup program from Portuguese |
| `renderers.py` | Builds PCSX2's Direct3D 12, Vulkan and OpenGL renderers into the game beside Direct3D 11, and lets the setup program choose one |
| `gfx_deps.py` | Fetches what those need, at the versions and checksums PCSX2 pins: DirectX-Headers, and shaderc for Vulkan (built by `build.sh`) |
| `setup_mods.py` | Gives the setup program a Mods tab, from the list in `mods\mods.txt`, and makes it keep settings it doesn't know |
| `utf8.manifest` | Lets the game run from folders whose names have letters like ö |
| `recomplauncher.json` | Tells launchers how to start the game and where its settings are |

The release zip holds `RecompCook.exe`, the packed recipe and a `recomplauncher.json` that runs the build as Quiver's setup step. Recomp Cook's update check reads this repository's latest release.

Releases are made by GitHub Actions (`.github/workflows/release.yml`) when a tag like `v1.3.1` is pushed: it takes the Recomp Cook release named at the top of that file, checks its SHA-256, and packs it with this recipe. The tag must match `version` in `recipe.json`, and [CHANGELOG.md](CHANGELOG.md) must have a section for that version: it becomes the release's text, so every version's changes stay listed there. Since v1.3.3, a release that changes nothing the build uses (only the version, for example) starts the game after a short check, for players who kept their build files.

## About Recomp Cook

Recomp Cook is a small Windows app that builds console recompilation projects from recipes like this one, so players don't have to set up compilers. Its source and releases are at [pkiesshauer/recomp-cook](https://github.com/pkiesshauer/recomp-cook). Release v1.3.0 here includes version 0.6.0, built before that repository existed; later releases will take it from there. Problems with the app itself can go there too.

## Problems

If a build fails, Recomp Cook writes a report: `RecompCook-cache\report` in the game's folder with Quiver, or **Save bug report** in the app. Open an issue and attach `build.log` and `run-info.txt`. They contain your folder names but no game files.

## Credits and licence

- [WarriorsOrochi-PCPort](https://github.com/Seugildinho/WarriorsOrochi-PCPort) by Seugildinho, GPL-3.0. It uses [PS2Recomp](https://github.com/ran-j/PS2Recomp) and [PCSX2](https://github.com/PCSX2/pcsx2).
- Built with [llvm-mingw](https://github.com/mstorsjo/llvm-mingw), [CMake](https://cmake.org), [Ninja](https://ninja-build.org), [Python](https://www.python.org) and [Git for Windows](https://gitforwindows.org).
- The build downloads [DirectX-Headers](https://github.com/microsoft/DirectX-Headers) (MIT) for Direct3D 12 and builds [shaderc](https://github.com/google/shaderc) with glslang, SPIRV-Tools and SPIRV-Headers (Apache-2.0 and similar) for Vulkan, at the versions PCSX2 pins. `shaderc_shared.dll` goes into the game folder with its licences in `docs\shaderc-licenses`.
- Warriors Orochi is a trademark of its owners. This project isn't affiliated with them.

The recipe is licensed under GPL-3.0, like the port it changes. See [LICENSE](LICENSE).
