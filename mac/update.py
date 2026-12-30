#!/usr/bin/env python3
"""Brings an installed Hogs of War HD on a Mac up to date: python3 mac/update.py [FOLDER]

FOLDER  where it is installed, "~/Games/Hogs of War HD" if not given. install.py does this by itself.
Close the game first. Saves and settings stay; the old files stay beside the new ones as *.before-update.

Crashes: the sound mixer of Mach9 0.4.0 (dsound.dll) sometimes writes one number, 4 bytes, past the end of its work buffer
when a sound plays above the rate of the device. That damages the memory next to it, and the game crashes some time later.
The buffer now gets 256 bytes to spare.
The sight: the camera distance of the HD mod (ddraw.dll) also changed the tilt of the camera, so with the camera moved away
the sight of a mortar or a rocket launcher looked at the ground. Now only the distance changes.
Ctrl: both keys fire (ddraw.dll)."""
import hashlib, os, pathlib, shutil, sys
NOP = bytes.fromhex('0f1f440000')
FILES = [
    # file, checksums it may have, checksum afterwards, {offset: new bytes}
    ('wine/lib/wine/i386-windows/dsound.dll', ['f4feadce8db6e662eef0a5d48fa5b1663de007f68938a004768c8da81e6b1cc2'],
     '56460b8543b21b1e101a72c9ba06f06286c4d980f8681144d43036d223a5c0f5',
     {58397: b'\x01'}),  # lea edi, [eax*4+0xFC] becomes [eax*4+0x1FC]
    ('game/ddraw.dll', ['bd66f5c383790fc9c81b962e2b595f74ff9448e130e59550ccc18cd2f8d22fd9',   # the mod 1.0
                        'c12ee6a13194b0e013a8349a8272421e8d97ce0c593b42552806bf7d4ebcdb80'],  # the same with fire on Ctrl
     '76f6d5ea0bf047c603f01a85a0558a5699940c85ae5d54c09efcbb8adfe70d7c',
     {524590: b'\x05', 524592: b'\x05',           # the table of extra keys: 8 = look through the sight, 5 = fire
      263617: NOP, 263985: NOP, 264337: NOP})]    # zoom_camera(): mov [table + 2], dx, the tilt


def sha(data):
    return hashlib.sha256(data).hexdigest()


def update(folder):
    todo = []
    for name, old, new, changes in FILES:  # everything is checked before anything is written
        p = folder / name
        if not p.is_file():
            sys.exit(f'There is no {p}')
        d = bytearray(p.read_bytes())
        if sha(d) == new:
            continue
        if sha(d) not in old:
            sys.exit(f'{p.name} is not a version this project knows. Nothing was changed.')
        for at, b in changes.items():
            d[at:at + len(b)] = b
        if sha(d) != new:
            sys.exit(f'{p.name} would get a wrong checksum. Nothing was changed.')
        todo.append((p, d))
    for p, d in todo:
        t = p.with_name(p.name + '.new')
        t.write_bytes(d)
        shutil.copymode(p, t)
        shutil.copy2(p, p.with_name(p.name + '.before-update'))
        os.replace(t, p)
        print('Updated', p.name)
    print('Hogs of War HD is up to date.')


if __name__ == '__main__':
    if len(sys.argv) > 2 or sys.argv[1:] in (['-h'], ['--help']):
        sys.exit(__doc__)
    update(pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else '~/Games/Hogs of War HD').expanduser())
