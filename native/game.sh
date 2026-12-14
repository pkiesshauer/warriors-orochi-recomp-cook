# Warriors Orochi (USA, SLUS-21662) on ps2-native-recomp: what this game needs beyond the defaults.
GAME_NAME="orochi"
GAME_FOLDER="Warriors Orochi (native)"
# The last five of the 13 startup routines the game runs before main (its constructor list at 0x357F20).
# port.sh's test runs find only one per run; these are the ones its 8 runs didn't reach.
GAME_ENTRIES=(356700 3568e0 357960 357b00 357ec0)
GAME_SECTION="Widescreen 16:9"
