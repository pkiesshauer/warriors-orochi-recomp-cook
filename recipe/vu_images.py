"""Rebuild the VU microcode images tools/generate_vu1.py translates, from the player's own ELF.

The port expects them captured while playing (OROCHI_VU1_CAPTURE=1), at about 3 fps. Each image is a stack of
VIF MPG uploads that are all in SLUS_216.62: UPLOADS lists, per image hash, the ELF file offsets in load order.
The result must match the hash (FNV-1a), so a wrong offset can only fail.
usage: vu_images.py <port folder>"""
import json, struct, sys
from pathlib import Path

UPLOADS = {
 "f54c9a26f516cc3b": ["0x1ed90c"],
 "f281b09085369080": ["0x1ef21c"],
 "69dce515cba46b01": ["0x1f1e8c"],
 "4a46f6979fc784b9": ["0x1ed90c", "0x1ef21c"],
 "9cea6c691d9d5574": ["0x1ef21c", "0x1f1e8c"],
 "ea3237ea77ab04fe": ["0x1ed90c", "0x1ef21c", "0x1f0afc"],
 "2f42644727f35853": ["0x1ed90c", "0x1ef21c", "0x1f113c"],
 "46a42285dcf89f55": ["0x1ed90c", "0x1ef21c", "0x1f1e8c"],
 "3f94ac252193108f": ["0x1ed90c", "0x1ef21c", "0x1f55ac"],
 "84d38dfedd7ae67e": ["0x1ed90c", "0x1ef21c", "0x218514"],
 "64f24864a71741ba": ["0x1ed90c", "0x1ef21c", "0x219614"],
 "e910d5a49400d5b9": ["0x1ed90c", "0x1ef21c", "0x21a714"],
 "e6220de0f45d4d3f": ["0x1ed90c", "0x1ef21c", "0x1f113c", "0x1f0d7c"],
 "b36eba3837b9886c": ["0x1ed90c", "0x1ef21c", "0x1f113c", "0x1f4afc"],
 "13a44471eb62d3ac": ["0x1ed90c", "0x1ef21c", "0x1f55ac", "0x1f1e8c"],
 "3a3f5fdfe3fd4168": ["0x1ed90c", "0x1ef21c", "0x1f55ac", "0x219614"],
 "0959fa4c0a3b2452": ["0x1ed90c", "0x1ef21c", "0x21a714", "0x1f113c"],
 "2668d7d5b2dd6f5d": ["0x217734"]
}

def fnv(data):
    h = 0xcbf29ce484222325
    for x in data:
        h = ((h ^ x) * 0x100000001b3) & 0xffffffffffffffff
    return h

def upload(elf, offset, memory):
    address = None
    while True:
        word = struct.unpack_from('<I', elf, offset)[0]
        if (word >> 24) & 0x7f != 0x4a or (address is not None and (word & 0xffff) * 8 != address):
            return
        size, address = ((word >> 16) & 0xff or 256) * 8, (word & 0xffff) * 8
        memory[address:address + size] = elf[offset + 4:offset + 4 + size]
        address += size
        # The next packet follows directly, or after VIF NOPs that align it.
        following = offset + 4 + size
        offset = next((following + d for d in (0, 4, 8, 12)
                       if struct.unpack_from('<I', elf, following + d)[0] >> 24 & 0x7f == 0x4a
                       and (struct.unpack_from('<I', elf, following + d)[0] & 0xffff) * 8 == address), None)
        if offset is None:
            return

def main():
    port = Path(sys.argv[1])
    elf = (port / 'local/SLUS_216.62').read_bytes()
    target = port / 'local/vu1'
    target.mkdir(parents=True, exist_ok=True)
    count = 0
    for program in json.loads((port / 'config/vu1_programs.json').read_text())['programs']:
        unit, code_hash = program.get('unit', 'vu1'), program['code_hash']
        if code_hash not in UPLOADS:
            print(f'{unit} image {code_hash}: no known offsets; it will run on the slow interpreter')
            continue
        memory = bytearray(0x1000 if unit == 'vu0' else 0x4000)
        for offset in UPLOADS[code_hash]:
            upload(elf, int(offset, 0), memory)
        if fnv(memory) != int(code_hash, 16):
            sys.exit(f'{unit} image {code_hash} does not match its hash')
        (target / f'{unit}code-{code_hash}.bin').write_bytes(memory)
        count += 1
    print(f'{count} VU images rebuilt')

if __name__ == '__main__':
    main()
