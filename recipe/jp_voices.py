# Makes the "Japanese voices" mod from the player's own discs (US Warriors Orochi + Japanese Musou Orochi):
#   python3 -I jp_voices.py <US iso> <JP iso> <game folder>/mods/japanese-voices
# It copies the Japanese voice clips, their table, the battle voices, and the Japanese sound of five videos, and writes
# overlay.txt: which US disc sectors the game should read from these files instead (see disc_overlay.py).
# Both discs are only read. Nothing here is from either disc; how it works: docs/orochi-jp-voices.md.
import json, os, pathlib, struct, sys

SECTOR = 2048
MAGIC = 0x00033B59
VERSION = 2  # raise when the files made here change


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


def toc(f, lbn):
    f.seek(lbn * SECTOR)
    magic, count, block, _ = struct.unpack('<4I', f.read(16))
    if magic != MAGIC or block != SECTOR:
        sys.exit('This disc image has an unknown LINKDATA layout.')
    return [struct.unpack('<2I', f.read(8)) for _ in range(count)]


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
    with open(us_path, 'rb') as us, open(jp_path, 'rb') as jp:
        uf, jf = iso_files(us), iso_files(jp)
        if 'SLUS_216.62' not in uf or 'SLPM_667.21' not in jf:
            sys.exit('Expected the US disc (SLUS-21662) and the Japanese disc (SLPM-66721).')
        u = {k: uf['LINKDATA.' + k]['lbn'] for k in ('ANS', 'BNS', 'CNS')}
        j = {k: jf['LINKDATA.' + k]['lbn'] for k in ('ANS', 'BNS', 'CNS')}
        uans, jans = toc(us, u['ANS']), toc(jp, j['ANS'])
        ubns, jbns = toc(us, u['BNS']), toc(jp, j['BNS'])
        ucns, jcns = toc(us, u['CNS']), toc(jp, j['CNS'])
        image_sectors = us.seek(0, 2) // SECTOR

        # The voice clip table: entry 119 on the US disc, 118 on the Japanese one, 9243 clips in both.
        table = 184868
        if ubns[119][1] != table or jbns[118][1] != table or len(uans) != 39 or len(jans) != 39:
            sys.exit('These discs are laid out differently than expected.')
        jp.seek((j['BNS'] + jbns[118][0]) * SECTOR)
        if struct.unpack('<I', jp.read(4))[0] != 9243:
            sys.exit('The Japanese voice table has an unexpected size.')

        lines = ['# Japanese voices: US disc sectors read from these files instead (made by jp_voices.py).']

        def add(lbn, length, name):
            lines.append(f'{lbn} {(length + SECTOR - 1) // SECTOR} "japanese-voices/{name}"')

        # All voice clips: ANS entry 38, from the US block's first sector. The Japanese block is
        # 41 MB bigger, so it runs on into DUMMY.BIN, which is still inside the disc image.
        voice_lbn = u['ANS'] + uans[38][0]
        voice_size = jans[38][1]
        if voice_lbn + (voice_size + SECTOR - 1) // SECTOR > image_sectors:
            sys.exit('The Japanese voices do not fit in the US disc image.')
        print('Copying the Japanese voices (%d MB)' % (voice_size >> 20), flush=True)
        copy(jp, (j['ANS'] + jans[38][0]) * SECTOR, out / 'voices.bin', voice_size)
        add(voice_lbn, voice_size, 'voices.bin')

        print('Copying the voice table', flush=True)
        copy(jp, (j['BNS'] + jbns[118][0]) * SECTOR, out / 'voice-table.bin', table)
        add(u['BNS'] + ubns[119][0], table, 'voice-table.bin')

        # Battle voices (officers' shouts and battle lines): the sound banks, BNS entry 117 on the US disc and
        # 116 on the Japanese one (409 bank headers, the same size), then their sound data in the next entry.
        # Both entries are swapped whole; the Japanese sound data is a little smaller, so it fits.
        banks = 866304
        if ubns[117][1] != banks or jbns[116][1] != banks or jbns[117][1] > ubns[118][1]:
            sys.exit('The battle sound banks are laid out differently than expected.')
        for f, lbn in ((us, u['BNS'] + ubns[117][0]), (jp, j['BNS'] + jbns[116][0])):
            f.seek(lbn * SECTOR)
            if f.read(banks).count(b'IECSsreV') != 409:
                sys.exit('The battle sound banks are laid out differently than expected.')
        print('Copying the battle voices (%d MB)' % (jbns[117][1] >> 20), flush=True)
        copy(jp, (j['BNS'] + jbns[116][0]) * SECTOR, out / 'battle-banks.bin', banks)
        add(u['BNS'] + ubns[117][0], banks, 'battle-banks.bin')
        copy(jp, (j['BNS'] + jbns[117][0]) * SECTOR, out / 'battle-sounds.bin', jbns[117][1])
        add(u['BNS'] + ubns[118][0], jbns[117][1], 'battle-sounds.bin')

        # Sizes that grew: ANS's table of contents (entry 38) and the disc's directory record for LINKDATA.ANS.
        us.seek(u['ANS'] * SECTOR)
        sector = bytearray(us.read(SECTOR))
        struct.pack_into('<I', sector, 16 + 38 * 8 + 4, voice_size)
        (out / 'ans-toc.bin').write_bytes(sector)
        add(u['ANS'], SECTOR, 'ans-toc.bin')
        record = uf['LINKDATA.ANS']['record']
        ans_size = (voice_lbn + (voice_size + SECTOR - 1) // SECTOR - u['ANS']) * SECTOR
        us.seek(record // SECTOR * SECTOR)
        sector = bytearray(us.read(SECTOR))
        struct.pack_into('<I', sector, record % SECTOR + 10, ans_size)
        struct.pack_into('>I', sector, record % SECTOR + 14, ans_size)
        (out / 'directory.bin').write_bytes(sector)
        add(record // SECTOR, SECTOR, 'directory.bin')

        # Videos 1-5: the same picture, only the voices differ, and the files have the same size.
        for ui, ji in zip(range(1, 6), range(2, 7)):
            size = ucns[ui][1] & ~0x7FF
            if size != jcns[ji][1] & ~0x7FF:
                sys.exit('Video %d differs in size between the discs.' % ui)
            print('Copying video %d' % ui, flush=True)
            copy(jp, (j['CNS'] + jcns[ji][0]) * SECTOR, out / f'video-{ui}.bin', size)
            add(u['CNS'] + ucns[ui][0], size, f'video-{ui}.bin')

    (out / 'overlay.txt').write_bytes(('\n'.join(lines) + '\n').encode('utf-8'))  # same bytes on every system
    (out / 'mod.json').write_bytes((json.dumps({
        'name': 'Japanese voices',
        'description': 'The original Japanese voice acting from your Musou Orochi disc. Text stays English.',
        'version': VERSION,
        'notInThisVersion': 'The ending video (video 9) still has English voices.',
    }, indent=2) + '\n').encode('utf-8'))
    print('Japanese voices mod ready', flush=True)


if __name__ == '__main__':
    if len(sys.argv) != 4:
        sys.exit('usage: jp_voices.py US.iso JP.iso OUT_DIR')
    main(*sys.argv[1:])
