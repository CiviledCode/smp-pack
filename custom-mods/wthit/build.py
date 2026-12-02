#!/usr/bin/env python3
"""Patch exactly one field access flag in the pinned upstream WTHIT artifact."""
import hashlib
import io
import json
from pathlib import Path
import struct
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[2]
URL = 'https://cdn.modrinth.com/data/6AQIaxuO/versions/ot3ZTp9V/wthit-1.20.1-fabric-8.21.1.jar'
SHA512 = 'cfb92f510ba4894d4836814f155a5b441558382ed3f3a4ad465018a2430578d6fd2c12d5ddbd26b1bdf93a058f08e13bc91f51c99e0bee3a153dfc45f184d385'
CLASS = 'mcp/mobius/waila/config/WailaConfig$Formatter.class'
VERSION = '8.21.1+grxm.1'
OUTPUT = ROOT / 'mods' / f'wthit-1.20.1-fabric-{VERSION}.jar'


def patch_cache(data):
    """Parse the class file, retaining every byte except styles' ACC_TRANSIENT."""
    if data[:4] != b'\xca\xfe\xba\xbe':
        raise ValueError('Not a Java class')
    count = struct.unpack_from('>H', data, 8)[0]
    pool, offset, index = {}, 10, 1
    widths = {3: 4, 4: 4, 5: 8, 6: 8, 7: 2, 8: 2, 9: 4, 10: 4,
              11: 4, 12: 4, 15: 3, 16: 2, 17: 4, 18: 4, 19: 2, 20: 2}
    while index < count:
        tag = data[offset]
        offset += 1
        if tag == 1:
            size = struct.unpack_from('>H', data, offset)[0]
            offset += 2
            pool[index] = data[offset:offset + size]
            offset += size
        else:
            offset += widths[tag]
        index += 2 if tag in (5, 6) else 1
    interface_count = struct.unpack_from('>H', data, offset + 6)[0]
    offset += 8 + 2 * interface_count
    field_count = struct.unpack_from('>H', data, offset)[0]
    offset += 2
    result, matches = bytearray(data), 0
    for _ in range(field_count):
        flags, name, descriptor, attributes = struct.unpack_from('>HHHH', data, offset)
        if pool[name] == b'styles' and pool[descriptor] == b'Ljava/util/Map;':
            if flags != 0x0012:  # private final; reject changed upstream layouts.
                raise ValueError(f'Unexpected styles access flags: {flags:#x}')
            struct.pack_into('>H', result, offset, flags | 0x0080)
            matches += 1
        offset += 8
        for _ in range(attributes):
            size = struct.unpack_from('>I', data, offset + 2)[0]
            offset += 6 + size
    if matches != 1:
        raise ValueError(f'Expected one styles map, found {matches}')
    return bytes(result)


def main():
    with urllib.request.urlopen(URL, timeout=120) as response:
        original = response.read()
    if hashlib.sha512(original).hexdigest() != SHA512:
        raise ValueError('Upstream SHA512 mismatch')
    with zipfile.ZipFile(io.BytesIO(original)) as source:
        with zipfile.ZipFile(OUTPUT, 'w') as target:
            for entry in source.infolist():
                data = source.read(entry.filename)
                if entry.filename == CLASS:
                    data = patch_cache(data)
                elif entry.filename == 'fabric.mod.json':
                    meta = json.loads(data)
                    meta['version'] = VERSION
                    data = json.dumps(meta, ensure_ascii=False, separators=(',', ':')).encode()
                target.writestr(entry, data)
            notice = zipfile.ZipInfo('GRXM-PATCH.txt', (1980, 1, 1, 0, 0, 0))
            notice.compress_type = zipfile.ZIP_DEFLATED
            target.writestr(notice,
                'Unofficial WTHIT 8.21.1+grxm.1, based on WTHIT 8.21.1 by deirn, TehNut and ProfMobius.\n'
                'Source: https://github.com/badasintended/wthit\n'
                'License: CC-BY-NC-SA-4.0 https://creativecommons.org/licenses/by-nc-sa/4.0/\n'
                'Modification: WailaConfig.Formatter.styles is transient, not persistent config.\n'
                'Rebuild and regression sources: custom-mods/wthit in CiviledCode/smp-pack.\n')
    print(f'{OUTPUT}\nSHA256 {hashlib.sha256(OUTPUT.read_bytes()).hexdigest()}')


if __name__ == '__main__':
    main()
