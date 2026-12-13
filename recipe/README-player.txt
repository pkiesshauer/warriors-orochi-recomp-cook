WARRIORS OROCHI - PC PORT

HOW TO PLAY
Open WarriorsOrochi.exe. To change graphics, sound, controls or cheats, open
WarriorsOrochi-Setup.exe and click "Save and play".
The game reads your .iso while you play. If you move it, open the setup program
and choose it again.

KEYBOARD
Enter = Start, arrows = D-pad, X = confirm, C = back, WASD = move.
Left click = normal attack, right click = charge attack, middle click = Musou.
The full list is in the setup program under Controls.
F10 = full screen / window, F12 = screenshot (saved in the data folder),
Alt+F4 = close the game.
Game controllers connected to Windows work too.

JAPANESE VOICES
Tick Japanese voice mod in Recomp Cook and choose your own Japanese disc (Musou
Orochi, SLPM-66721, as an .iso) in the row that appears, then Run. Text stays English.
Its voice file (LINKDATA.ANS) is copied to mods\japanese-voices and read in
place of the US one.
In Quiver, Recomp Cook asks for the Japanese disc in a small window while the game
is built (it's filled in when the disc is next to the US disc). Choose it, or Skip:
you're asked again with the next update. Your choice is kept for later updates.
To switch between Japanese and English voices, open WarriorsOrochi-Setup.exe and use
the Mods tab. It applies the next time the game starts, without building again.

RENDERERS
WarriorsOrochi-Setup.exe > Graphics > Renderer: PCSX2 Direct3D 11 is the safe
choice. Direct3D 12 and Vulkan can be faster on some graphics cards, OpenGL is
another option, Software is slow but closest to the PS2, and Built-in is the
port's own renderer at 640x448. If the chosen one can't start, the game uses
Direct3D 11.

SAVES
In data\mc0. Before each automatic save the previous one is copied to
data\mc0-backup. Building again keeps the data folder and your settings.

PROBLEMS
The log of the last run is data\port.log.

Built from https://github.com/Seugildinho/WarriorsOrochi-PCPort (GPL-3.0), which uses
PS2Recomp and PCSX2. See LICENSE and NOTICES.md. The exact versions are in BUILD_INFO.txt.
