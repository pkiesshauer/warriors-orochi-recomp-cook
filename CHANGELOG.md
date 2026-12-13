# Warriors Orochi recipe: what changed

Each section is one release; the newest is at the top. A release's text on GitHub is its section here.

## 1.5.1

- **The Japanese voice mod is now only the Japanese disc's voice file.** `mods\japanese-voices` holds its `LINKDATA.ANS`, which the game reads in place of the US one, and nothing else. The battle sound banks and the five videos are no longer swapped, so they're as on the US disc. The game is also told the Japanese file's size.
- **Japanese voices in Quiver.** Quiver's build now asks for your Musou Orochi disc (Japan) in a small Recomp Cook window. It's filled in when the disc is next to the US disc. Choose it, or **Skip** (you're asked again with the next update). The choice is kept, so later updates don't switch the voices off again.
- **Recomp Cook:** when **Put the result in** is the game folder itself (`…\Warriors Orochi`), Recomp Cook now offers to use the folder above. Before, it built a second copy inside it that Quiver never starts.
- Ships Recomp Cook 0.10.0. This update compiles the game once (5–15 minutes), because the disc reading changed, and remakes the voice mod.

## 1.5.0

- **Mods tab in the setup program.** `WarriorsOrochi-Setup.exe` has a new **Mods** tab. Its **Voices** row switches between **Japanese** and **English**, and applies the next time the game starts, with no build. All game settings are now in the setup program: graphics, renderer, sound, controls, cheats and mods.
- **All of PCSX2's renderers.** The setup program's **Renderer** row now offers **PCSX2 Direct3D 11** (recommended, as before), **Direct3D 12**, **Vulkan**, **OpenGL**, **Software** and **Built-in**. Every build includes all of them, so switching needs no **Run**. If the chosen one can't start (for example, no Vulkan driver), the game uses Direct3D 11.
- For Vulkan, the build also makes PCSX2's shader compiler (`shaderc_shared.dll`) from source, and for Direct3D 12 it downloads Microsoft's DirectX headers. Both are the versions PCSX2 itself uses, checked against PCSX2's checksums. The shader compiler is built once and kept.
- The Recomp Cook setting is now called **Japanese voice mod**. It decides whether the mod is made from your Japanese disc; switching the voices no longer needs a **Run**.
- **Quiver:** the setting Sound > Japanese Voices is gone; use the setup program's Mods tab instead.
- Fixed: saving in the setup program removed settings it didn't know, so the Japanese voices came back on after Quiver had switched them off.
- This update compiles the game once (5–15 minutes, plus about a minute for the shader compiler), because the game and the setup program changed. Recomp Cook says so before you click **Run**. Your settings and saves are kept.

## 1.4.4

- Comes with Recomp Cook 0.9.1: from now on, the update dialog also shows what's new in Recomp Cook itself, not just in this recipe.
- Nothing about the game changes. Recomp Cook will say "Already built": no build needed.

## 1.4.3

- Tells Recomp Cook which changes need the game compiled again and which only take a quick build, for its new overview of what Run will do.
- Needs Recomp Cook 0.9.0. Nothing about the game changes: building this update takes about 30 seconds.

## 1.4.2

- **The Japanese disc has its own field.** When **Japanese voices** is ticked, a row **Japanese disc image** appears under Files and folders, with its own **Browse…** button. The disc can be in any folder now. **Run** waits until it is chosen and recognized.
- If the Japanese disc is already next to the US disc, the row fills in by itself.
- **Japanese voices is now off by default,** so players without the Japanese disc aren't asked for it. If you used the Japanese voices before, tick the box again and click **Run** (about 30 seconds: the mod is kept, nothing is compiled).
- Needs Recomp Cook 0.8.0, which is included in the release package. The **Update** button installs both.

## 1.4.1

- **Battle voices are Japanese too.** In 1.4.0 the officers' shouts and battle lines stayed English. They are in the game's battle sound banks, which the mod now also takes from your Japanese disc (about 28 MB more).
- **Switch in Quiver:** Settings > Sound > Japanese Voices, On or Off. It applies the next time the game starts, with no build. Without Quiver: put `japanese_voices=off` in `orochi-settings.ini` in the game folder.
- **Updates in Recomp Cook.** Recomp Cook now checks this repository for new versions when it starts and shows an **Update** button: it downloads the new recipe and, when needed, a new Recomp Cook, which replaces itself. No Quiver needed. This works from this version on; to get here, download this release once by hand.
- Switching the Japanese voices in Recomp Cook: untick or tick **Japanese voices** and click **Run** (about 30 seconds, nothing is compiled).
- Needs Recomp Cook 0.7.0, which is included in the release package.
- This update changes the port's code, so the first build after it compiles the game once more (about 5–15 minutes). The mod is made again from your discs in the same run.

## 1.4.0

- **Japanese voices (optional).** Put your own Japanese disc (Musou Orochi, PS2, SLPM-66721) as an .iso in the same folder as the US disc. The game then plays the original Japanese voice acting, while all text and subtitles stay English.
  - It uses the voices of all characters, the story narration, and the five story videos that have speech.
  - The ending video still has the English voices.
- The setting "Japanese voices" switches them on and off. Switching it doesn't build the game again.
- How it works: the recipe copies the Japanese voices from your disc into `Warriors Orochi\mods\japanese-voices` (about 650 MB). A small addition to the port then reads those parts of the disc from there. Neither disc is changed, and nothing from either disc is in this recipe or its releases.
- If the mod's files or its list (`mods\disc-overlay.txt`) go missing, the next Play makes them again in about 30 seconds.
- Needs Recomp Cook 0.6.3, which is included in the release package.
- This update changes the port's code, so the first build after it compiles the whole game once (about 5–15 minutes). Later updates are quick again.

## 1.3.4

- Version number only, to test that an update with no build changes starts the game at once.

## 1.3.3

- Updates rebuild only what changed (Recomp Cook 0.6.2). If you kept the build files, an update usually takes seconds to a few minutes instead of a full build.
- After the build you can tick "Open the game's settings before it starts".

## 1.3.2

- Recomp Cook 0.6.1: says plainly when the disc is the wrong one.

## 1.3.1

- Releases are made by GitHub Actions, with Recomp Cook 0.6.0 from its own releases.

## 1.3.0

- First version in this repository.
