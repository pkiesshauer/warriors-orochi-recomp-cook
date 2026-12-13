# Makes the "Japanese voices" mod from the player's own discs (US Warriors Orochi + Japanese Musou Orochi):
#   python3 -I jp_voices.py <US iso> <JP iso> <game folder>/mods/japanese-voices
# The mod is the Japanese disc's LINKDATA.ANS (the voice acting), copied whole. overlay.txt tells the game to read
# it in place of the US LINKDATA.ANS (see disc_overlay.py). Nothing else is changed.
# Both discs are only read. Nothing here is from either disc; how it works: docs/orochi-jp-voices.md.
import json, os, pathlib, struct, sys

SECTOR = 2048
VERSION = 3  # raise when the files made here change
# Files earlier versions made, which this one no longer uses.
OLD = ['voices.bin', 'voice-table.bin', 'battle-banks.bin', 'battle-sounds.bin', 'ans-toc.bin',
       *[f'video-{i}.bin' for i in range(1, 6)]]


def iso_files(f):
    f.seek(16 * SECTOR)
    pvd = f.read(SECTOR)
    lba, size = struct.unpack_from('<I', pvd, 158)[0], struct.unpack_from('<I', pvd, 166)[0]
    f.seek(lba * SECTOR)
    data = f.read(size)
    files, i = {}, 0
    while i < len(data):
        n = data[i]
        if n == 0:
            i = (i // SECTOR + 1) * SECTOR
            continue
        name = data[i + 33:i + 33 + data[i + 32]].decode('ascii', 'replace').split(';')[0]
        files[name] = dict(lbn=struct.unpack_from('<I', data, i + 2)[0], size=struct.unpack_from('<I', data, i + 10)[0],
                           record=lba * SECTOR + i)
        i += n
    return files


def sectors(size):
    return (size + SECTOR - 1) // SECTOR


def copy(src, at, dst_path, length):
    tmp = dst_path.with_suffix('.tmp')
    with open(tmp, 'wb') as out:
        src.seek(at)
        while length:
            chunk = src.read(min(length, 1 << 22))
            if not chunk:
                sys.exit('A disc image ended early.')
            out.write(chunk)
            length -= len(chunk)
    os.replace(tmp, dst_path)


def main(us_path, jp_path, out_dir):
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for name in OLD:
        (out / name).unlink(missing_ok=True)
    with open(us_path, 'rb') as us, open(jp_path, 'rb') as jp:
        uf, jf = iso_files(us), iso_files(jp)
        if 'SLUS_216.62' not in uf or 'SLPM_667.21' not in jf:
            sys.exit('Expected the US disc (SLUS-21662) and the Japanese disc (SLPM-66721).')
        uans, jans = uf['LINKDATA.ANS'], jf['LINKDATA.ANS']

        # The Japanese file is bigger (647 MB, the US one 606 MB). Read from where the US one starts, it runs on into
        # DUMMY.BIN, which is only padding; it must not cover any other file, and must end inside the disc image.
        start, end = uans['lbn'], uans['lbn'] + sectors(jans['size'])
        if end > us.seek(0, 2) // SECTOR:
            sys.exit('The Japanese voices do not fit in the US disc image.')
        for name, f in uf.items():
            if name not in ('LINKDATA.ANS', 'DUMMY.BIN') and f['size'] and f['lbn'] < end and f['lbn'] + sectors(f['size']) > start:
                sys.exit(f'The Japanese voices would cover {name} on the US disc.')

        print('Copying LINKDATA.ANS from the Japanese disc (%d MB)' % (jans['size'] >> 20), flush=True)
        copy(jp, jans['lbn'] * SECTOR, out / 'LINKDATA.ANS', jans['size'])
        lines = ['# Japanese voices: US disc sectors read from these files instead (made by jp_voices.py).',
                 f'{start} {sectors(jans["size"])} "japanese-voices/LINKDATA.ANS"']

        # The disc's directory entry for LINKDATA.ANS, with the Japanese file's size.
        record = uans['record']
        us.seek(record // SECTOR * SECTOR)
        sector = bytearray(us.read(SECTOR))
        struct.pack_into('<I', sector, record % SECTOR + 10, jans['size'])
        struct.pack_into('>I', sector, record % SECTOR + 14, jans['size'])
        (out / 'directory.bin').write_bytes(sector)
        lines.append(f'{record // SECTOR} 1 "japanese-voices/directory.bin"')

    (out / 'overlay.txt').write_bytes(('\n'.join(lines) + '\n').encode('utf-8'))  # same bytes on every system
    (out / 'mod.json').write_bytes((json.dumps({
        'name': 'Japanese voices',
        'description': "The Japanese voice acting from your Musou Orochi disc: its LINKDATA.ANS, read in place of the US "
                       "one. Text stays English.",
        'version': VERSION,
    }, indent=2) + '\n').encode('utf-8'))
    print('Japanese voices mod ready', flush=True)


if __name__ == '__main__':
    if len(sys.argv) != 4:
        sys.exit('usage: jp_voices.py US.iso JP.iso OUT_DIR')
    main(*sys.argv[1:])
