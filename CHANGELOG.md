# Warriors Orochi recipe: what changed

Each section is one release; the newest is at the top. A release's text on GitHub is its section here.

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
