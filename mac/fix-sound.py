#!/usr/bin/env python3
"""Stops a crash of the game on Macs: python3 mac/fix-sound.py [FOLDER]

FOLDER  where Hogs of War HD is installed, "~/Games/Hogs of War HD" if not given. install.py does this by itself.

The sound mixer of Mach9 0.4.0 (dsound.dll) sometimes writes one number, 4 bytes, past the end of its work buffer when a
sound plays above the rate of the device. That damages the memory next to it, and the game crashes some time later.
The buffer now gets 256 bytes to spare: one byte of the file changes. The old file stays beside it as dsound.dll.before-fix."""
import hashlib, os, pathlib, shutil, sys
OLD = 'f4feadce8db6e662eef0a5d48fa5b1663de007f68938a004768c8da81e6b1cc2'
NEW = '56460b8543b21b1e101a72c9ba06f06286c4d980f8681144d43036d223a5c0f5'
AT = 58397  # lea edi, [eax*4+0xFC] becomes [eax*4+0x1FC]


def fix(folder):
    p = pathlib.Path(folder) / 'wine/lib/wine/i386-windows/dsound.dll'
    if not p.is_file():
        sys.exit(f'There is no {p}')
    d = bytearray(p.read_bytes())
    have = hashlib.sha256(d).hexdigest()
    if have == NEW:
        return 'The sound fix is already there.'
    if have != OLD:
        sys.exit('This is not the dsound.dll of Mach9 0.4.0. Nothing was changed.')
    d[AT] = 1
    if hashlib.sha256(d).hexdigest() != NEW:
        sys.exit('dsound.dll with the fix has a wrong checksum. Nothing was changed.')
    new = p.with_name('dsound.dll.new')
    new.write_bytes(d)
    shutil.copymode(p, new)
    shutil.copy2(p, p.with_name('dsound.dll.before-fix'))
    os.replace(new, p)
    return 'The sound fix is installed.'


if __name__ == '__main__':
    if len(sys.argv) > 2 or sys.argv[1:] in (['-h'], ['--help']):
        sys.exit(__doc__)
    print(fix(pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else '~/Games/Hogs of War HD').expanduser()))
