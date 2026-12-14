Warriors Orochi, recompiled with ps2-native-recomp
================================================

Start:      Play.cmd
Keys:       F1 in the game (keys, quick save and load, full screen). Keys can be changed there.
            W A S D = left stick, Enter/Space = Cross, E = Circle, mouse buttons = Square/Triangle,
            Esc = Start, arrow keys = d-pad. A game controller works too.
            In Warriors Orochi, Triangle is Back in the menus.
Saves:      game\memory-card.ps2 (keep it when you rebuild).
Quick save: F5 saves, F8 loads.
Sharper:    open Play.cmd in Notepad and change PS2_SCALE (1 to 4).

The disc image has to stay where it was when the game was built: the game reads it while you play.

Parts of the game the build didn't reach are translated while you play, which can pause the game
for a few seconds the first time. They are kept for the next start.

This is experimental. If the game stops or looks wrong, that game may not work with
ps2-native-recomp yet. Never share this folder: it holds a translation of the game's own code.

ps2-native-recomp: https://github.com/exoteric33/ps2-native-recomp (MIT licence)
