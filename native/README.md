# Warriors Orochi, native recomp (experimental)

A second, experimental recipe for Warriors Orochi (PS2, USA, SLUS-21662). Instead of the Brazilian PC port that the main recipe builds, it uses exoteric33's [ps2-native-recomp](https://github.com/exoteric33/ps2-native-recomp) (MIT): a recompiler for any PS2 game, with no code written for this game.

- Battles run at 60 frames per second (tested up to the first battle, Ueda Castle).
- Widescreen comes from PCSX2's community patch for this game (by ElHecht), downloaded during the build. The 3D is correct in 16:9; menus and the HUD are stretched.
- Recomp Cook 0.11.0 or newer is needed. The build takes 5 to 20 minutes.
- No game files are included or downloaded: you need your own disc as an `.iso`. Don't share the finished folder.

Start the game with `Play.cmd` in the `Warriors Orochi (native)` folder. **F1** shows the keys; in this game **Triangle** (T on the keyboard after you set it in F1 → Change keys, or the right mouse button) is Back in the menus. Saves are in `game\memory-card.ps2`.

This folder is not released yet: the main recipe's releases and updates are unaffected. The recipe is the same `build.sh` as the [PS2: try any game](https://github.com/pkiesshauer/ps2-any-game-recomp-cook) recipe, plus `game.sh` with what Warriors Orochi needs beyond the defaults: five startup routines the test runs don't reach on their own.
