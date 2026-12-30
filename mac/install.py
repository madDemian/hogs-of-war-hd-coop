#!/usr/bin/env python3
"""Hogs of War HD for Apple silicon Macs, from your own copy of the game.

  python3 mac/install.py GAME_FOLDER [--to FOLDER] [--russian] [--full] [--name NAME] [--server ADDRESS]

GAME_FOLDER  the folder with warhogs_.exe: from Steam, or from GOG 2.0.0.6. It is only read.
--to         where to install, "~/Games/Hogs of War HD" if not given
--russian    Russian text and voices (the translation by the hogs-of-war-ru project, 327 MB more)
--full       the shaders of the mod as they are: finer grass and shadows, fewer frames per second
--name       your name in network games
--server     the computer where hogs-server.py runs; without it this Mac runs one while you play
--cache      where the downloads are kept until the installation is complete

It downloads the HD mod and the Wine engine from their own pages and checks every file against a known SHA-256."""
import argparse, hashlib, json, os, pathlib, plistlib, re, shutil, struct, subprocess, sys, zipfile
HERE = pathlib.Path(__file__).resolve().parent
MOD = 'https://github.com/nlylov/hogs-of-war-hd/releases/download/v1.0/'
RAW = 'https://raw.githubusercontent.com/nlylov/hogs-of-war-hd/f57f7494ca92766ea3772c4be76364b0c0f522d7/installer/res/'
SETUP = ('HogsOfWarHD-Setup.exe', MOD, 'd36073fb5a9e45769685bf5df256ac80258790429e6d40fe85a82d8961a1d0f5')
PARTS = [(f'HogsOfWarHD-1.0-part{i}.zip', MOD, h) for i, h in enumerate((
    '3c0a7e69036eee23766ba3870694819b87f1d0b30725d0ec515e23ec37fa473b',
    'd53d91d75f3fc9941406b7e73ed0967d0e933ef89e886d5653832c9fd0e52ae1',
    '4f4a89435091b6d4b7af108f989001bc404b656ba68c626eadf43ba303b54120',
    '673251013cf537d929fb629f4986dbd75f57221c0078c05d2e5b6f7af12c3575',
    'c4e6b0f52fec89d83bf1d8e8cbdfc24bf500246674a70fcce485caf24b5b24f0',
    '02c079e5bf5097f99eeb733945dce2cedfe047eccf310f66a24a954bf900ac30'), 1)]
ENGINE = ('wine-v0.4.0-macos-arm64.tar.xz', 'https://github.com/athei/mach9/releases/download/v0.4.0/',
          '3b81aac9b93d5652872673b400769ec525f3bc2f1f7e2ec82c9f851d0a0db05d')
RUSSIAN = ('hogs-of-war-ru-1.1.1.zip', 'https://github.com/accidev/hogs-of-war-ru/releases/download/v1.1.1/',
           'b319afc625668656e6cea4e15a2b9e78bfa1cf8051709dadb09b60e9448a762a')
DDRAW = 'bd66f5c383790fc9c81b962e2b595f74ff9448e130e59550ccc18cd2f8d22fd9'
WINMM = '9d2bf7f573b195947cef8f83145748f9170ed15289888f6d731de67fb51dcdd5'

CTRL = 524590  # in ddraw.dll, the table of extra keys: what both Ctrl do, here and two bytes on; 8 = look through the sight, 5 = fire
DDRAW_CTRL = 'c12ee6a13194b0e013a8349a8272421e8d97ce0c593b42552806bf7d4ebcdb80'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def sha_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


def get(what, cache):
    name, url, want = what
    p = cache / name
    if p.exists() and sha_file(p) == want:
        return p
    print('Downloading', name, flush=True)
    for again in (True, False):  # once more from the start when what was there cannot be continued
        r = subprocess.run(['curl', '-fL', '--progress-bar', '--retry', '5', '-C', '-', '-o', str(p), url + name])
        if p.exists() and sha_file(p) == want:
            return p
        if r.returncode and p.exists() and not again:
            break
        if again and (r.returncode in (0, 33, 36) or not p.exists()):
            p.unlink(missing_ok=True)
        elif again:
            break
    sys.exit(f'{name} could not be downloaded. Check the connection and run this again: it goes on from where it stopped.')


def inside(root, name):
    """The place of a file from a zip under root, whatever the case of the folders already there."""
    at = root
    for part in name.replace('\\', '/').split('/'):
        if part in ('', '.', '..') or ':' in part:
            sys.exit('unexpected name in a zip: ' + name)
        at = at / part
    return at


def unzip(p, root, folders):
    with zipfile.ZipFile(p) as z:
        for i in z.infolist():
            if i.is_dir():
                continue
            to = inside(root, i.filename)
            if i.filename.replace('\\', '/').split('/')[0].lower() not in folders:
                sys.exit('unexpected name in a zip: ' + i.filename)
            to.parent.mkdir(parents=True, exist_ok=True)
            with z.open(i) as a, open(to, 'wb') as b:
                shutil.copyfileobj(a, b, 1 << 20)


def resources(setup):
    """ddraw.dll and hogs.ini of the mod: .NET resources of its installer, each behind its length."""
    b = setup.read_bytes()
    ddraw = ini = None
    for m in re.finditer(rb'MZ', b):
        n, = struct.unpack_from('<I', b, m.start() - 4) if m.start() > 3 else (0,)
        if n == 652800 and sha(b[m.start():m.start() + n]) == DDRAW:
            ddraw = b[m.start():m.start() + n]
    for m in re.finditer(rb'\[Display\]', b):
        for back in range(4, 4096):
            n, = struct.unpack_from('<I', b, m.start() - back)
            if 3000 < n < 20000 and b'[Network]' in b[m.start():m.start() - back + 4 + n] and b[m.start() - back + 4:][:1] in b';[':
                ini = b[m.start() - back + 4:][:n]
                break
        if ini:
            break
    if not ddraw or not ini:
        sys.exit('ddraw.dll was not found in the installer of the mod')
    ddraw = bytearray(ddraw)
    ddraw[CTRL] = ddraw[CTRL + 2] = 5
    if sha(ddraw) != DDRAW_CTRL:
        sys.exit('ddraw.dll with fire on Ctrl has a wrong checksum')
    return bytes(ddraw), ini.decode('latin1').replace('\r\n', '\n')


def patched(exe, table):
    """The game's program with the changes of the HD mod and then of this project."""
    d = bytearray(exe)
    if sha(d) == table['input_sha256'].lower():
        for c in table['changes']:
            old, new, at = bytes.fromhex(c['old']), bytes.fromhex(c['new']), c['offset']
            if d[at:at + len(old)] != old:
                sys.exit('unexpected bytes in warhogs_.exe')
            d[at:at + len(new)] = new
    p = json.loads((HERE / 'patch.json').read_text())
    if sha(d) == p['new']:
        return bytes(d)
    if sha(d) not in p['old']:
        sys.exit('This warhogs_.exe is not a version this project knows (Steam 1.2 or GOG 2.0.0.6). Nothing was changed.')
    for at, new in p['changes']:
        new = bytes.fromhex(new)
        d[at:at + len(new)] = new
    d += bytes.fromhex(p['tail'])
    if sha(d) != p['new']:
        sys.exit('the patched program has a wrong checksum')
    return bytes(d)


def main():
    a = argparse.ArgumentParser(usage=__doc__)
    a.add_argument('game', type=lambda s: pathlib.Path(s).expanduser().resolve())
    a.add_argument('--to', type=lambda s: pathlib.Path(s).expanduser().resolve(), default=pathlib.Path.home() / 'Games/Hogs of War HD')
    a.add_argument('--russian', action='store_true')
    a.add_argument('--full', action='store_true')
    a.add_argument('--name', default='')
    a.add_argument('--server', default='127.0.0.1')
    a.add_argument('--cache', type=lambda s: pathlib.Path(s).expanduser().resolve())
    o = a.parse_args()
    if sys.platform != 'darwin' or os.uname().machine != 'arm64':
        sys.exit('This installer is for Macs with Apple silicon (M1 and later).')
    if not re.fullmatch(r'[\w .-]{0,15}', o.name, re.A) or not re.fullmatch(r'[\w.:-]+', o.server, re.A):
        sys.exit('--name: up to 15 Latin letters and digits; --server: an address without spaces')
    exe = o.game / 'warhogs_.exe'
    if not exe.is_file():
        sys.exit(f'There is no warhogs_.exe in {o.game}')
    game = o.to / 'game'
    if o.game == game or game in o.game.parents or o.game in o.to.parents:
        sys.exit('Install into another folder than the one of the game.')
    if (o.to / 'installed').exists():
        sys.exit(f'There is a finished installation in {o.to}. Move it away first (your saves are in it).')
    if o.to.exists() and any(o.to.iterdir()) and not (o.to / 'unfinished').exists():
        sys.exit(f'{o.to} is not empty.')
    cache = o.cache or o.to / 'downloads'
    o.to.mkdir(parents=True, exist_ok=True)
    (o.to / 'unfinished').touch()
    cache.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(o.to).free < 9e9:
        print('Note: the installation needs up to 9 GB while it runs, and about 5 GB afterwards.')
    raw = {n: get((n, RAW, h), cache).read_bytes() for n, h in (
        ('warhogs_v12.json', 'a581d46af34402e0ad5fc47fac5695c2c6f674b891eae7077c066a58a4aaa7e2'), ('winmm.dll', WINMM), ('winmm.ini', 'cd6be6bb8bd0346cef44430c5daad53e4b1d1d966e5d3d8d98febd5f10122be7'))}
    program = patched(exe.read_bytes(), json.loads(raw['warhogs_v12.json']))  # before the big downloads
    ddraw, ini = resources(get(SETUP, cache))
    files = [get(p, cache) for p in PARTS]
    engine = get(ENGINE, cache)
    ru = get(RUSSIAN, cache) if o.russian else None

    print('Copying the game', flush=True)
    shutil.copytree(o.game, game, dirs_exist_ok=True, ignore=shutil.ignore_patterns('HogsHD', 'hd', '__support', '*.log'))
    if ru:
        unzip(ru, game, ('fetext', 'language', 'speech'))
    for p in files:
        print('Unpacking', p.name, flush=True)
        unzip(p, game, ('hd',))
    if not o.full:
        hlsl = game / 'hd/hd.hlsl'
        shutil.copy(hlsl, o.to / 'hd-original.hlsl')
        (game / 'hd/shaders.bin').unlink(missing_ok=True)  # the compiled form of the original
        subprocess.run([sys.executable, str(HERE / 'light-shaders.py'), str(o.to / 'hd-original.hlsl'), str(hlsl)], check=True, stdout=subprocess.DEVNULL)
    (game / 'warhogs_.exe').write_bytes(program)
    (game / 'ddraw.dll').write_bytes(ddraw)
    (game / 'winmm.dll').write_bytes(raw['winmm.dll'])
    (game / 'winmm.ini').write_bytes(raw['winmm.ini'])
    for k, v in dict(Borderless='1', Picture='900', Server=o.server, Name=o.name, Language='ru' if ru else 'en').items():
        ini, n = re.subn(rf'(?m)^{k}=.*$', f'{k}={v}', ini)
        if n != 1:
            sys.exit('unexpected hogs.ini: ' + k)
    (game / 'hogs.ini').write_bytes(ini.replace('\n', '\r\n').encode('latin1'))
    print('Unpacking the Wine engine', flush=True)
    subprocess.run(['tar', '-xf', str(engine), '-C', str(o.to)], check=True)
    if not (o.to / 'wine/bin/wine').exists():
        sys.exit('the Wine engine has an unexpected layout')
    subprocess.run([sys.executable, str(HERE / 'fix-sound.py'), str(o.to)], check=True)
    for f in ('run.sh', '../server/hogs-server.py'):
        shutil.copy(HERE / f, o.to)
    app = o.to / 'Hogs of War HD.app/Contents'
    (app / 'MacOS').mkdir(parents=True, exist_ok=True)
    (app / 'Resources').mkdir(exist_ok=True)
    shutil.copy(HERE / 'icon.icns', app / 'Resources')
    (app / 'Info.plist').write_bytes(plistlib.dumps(dict(CFBundleExecutable='run', CFBundleIconFile='icon', CFBundlePackageType='APPL',
        CFBundleIdentifier='local.hogs-of-war-hd-coop', CFBundleName='Hogs of War HD', CFBundleShortVersionString='1.1')))
    (app / 'MacOS/run').write_text('#!/bin/bash\nexec bash "$(dirname "$0")/../../../run.sh"\n')
    (app / 'MacOS/run').chmod(0o755)
    (o.to / 'unfinished').rename(o.to / 'installed')
    if not o.cache:
        shutil.rmtree(cache)
    print(f'\nDone. Start "{o.to}/Hogs of War HD.app". The first start takes a minute longer.')


main()
