#!/usr/bin/env python3
"""Checks of emu/sega/cartridge.fs with files made here: the endings, the header of 512 bytes, the sizes, ZIP files,
CHOOSE-KIND, the Mark III mapper on a loaded game, game.sav, and the RAM at $8000 of small SG-1000 cartridges.
From the repository root: python3 emu/sega/tests/test_cart.py SIGMA"""
import subprocess, sys, tempfile, zipfile
from pathlib import Path

NOT_A_GAME, TOO_LARGE, NOT_ONE_GAME, BAD_SAVE = -4610, -4611, -4612, -4613


def main():
    sigma = sys.argv[1]; bad = 0; checks = 0
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)

        def game(name, size, first=0x11, header=False):
            data = bytes((first + k // 16384) & 255 for k in range(size))
            if header: data = bytes([0xEE]) * 512 + data
            (d / name).write_bytes(data); return data

        game('a.sg', 16384); game('b.SC', 49152, 0x21, header=True); game('c.sms', 262144, 0x31)
        game('d.sg', 65536); game('e.txt', 16384); game('f.sms', 32768, 0x41); game('g.sms', 1048576 + 16384)
        game('h.bin', 8192, 0x51); game('i.sms', 32768, 0x61)
        with zipfile.ZipFile(d / 'one.zip', 'w') as z:
            z.writestr('dir/Game.SMS', bytes(range(256)) * 512); z.writestr('__MACOSX/dir/._Game.SMS', b'x' * 10)
            z.writestr('readme.txt', b'hello')
        with zipfile.ZipFile(d / 'two.zip', 'w') as z: z.writestr('a.sg', b'1' * 100); z.writestr('b.sc', b'2' * 100)
        with zipfile.ZipFile(d / 'none.zip', 'w') as z: z.writestr('a.txt', b'1' * 100)
        (d / 'f.sav').write_bytes(bytes(k & 255 for k in range(32768)))
        (d / 'c.sav').write_bytes(bytes(32769))   # one byte too many

        # name, chosen kind, expected: (throw code, kind, size, first byte, byte at 16384)
        cases = [('a.sg', -1, (0, 0, 16384, 0x11, 255)), ('b.SC', -1, (0, 1, 49152, 0x21, 0x22)),
                 ('c.sms', -1, (BAD_SAVE,)), ('d.sg', -1, (TOO_LARGE,)),
                 ('e.txt', -1, (NOT_A_GAME,)), ('e.txt', 1, (0, 1, 16384, 0x11, 255)), ('d.sg', 2, (0, 2, 65536, 0x11, 0x12)),
                 ('g.sms', -1, (TOO_LARGE,)), ('h.bin', 0, (0, 0, 8192, 0x51, 255)), ('one.zip', -1, (0, 2, 131072, 0, 0)),
                 ('two.zip', -1, (NOT_ONE_GAME,)), ('none.zip', -1, (NOT_ONE_GAME,)), ('a.sg', 2, (0, 2, 16384, 0x11, 255))]
        lines = []
        for name, kind, _ in cases:
            lines.append(f'{kind} CHOOSE-KIND 99 KIND ! S" {d / name}" [\'] LOAD-GAME CATCH DUP . 0= IF KIND @ . CART-SIZE @ . CART C@ . CART 16384 + C@ . THEN CR')
        # f.sms (32 KiB): its save is read; slot 1 shows bank 1, then bank 0; slot 2 bank 2, that is 0; then the RAM
        lines.append(f'-1 CHOOSE-KIND S" {d / "f.sms"}" LOAD-GAME MACHINE-START CART-RAM 5 + C@ . $4000 READ . $FFFF READ .'
                     f' 0 $FFFE WRITE $4000 READ . $8000 READ . 8 $FFFC WRITE $8005 READ . 77 $8005 WRITE SAVE-STORE CR')
        # c.sms with a bad save: f.sms goes on as it was
        lines.append(f'-1 CHOOSE-KIND S" {d / "c.sms"}" [\'] LOAD-GAME CATCH . KIND @ . CART-SIZE @ . CART-RAM 5 + C@ . SAVE-FILE# @ 0<> . CR')
        # a.sg (16 KiB): RAM at $8000; b.SC (48 KiB): ROM there; neither has a save file
        lines.append(f'-1 CHOOSE-KIND S" {d / "a.sg"}" LOAD-GAME MACHINE-START 99 $8005 WRITE $8005 READ . $4000 READ . SAVE-FILE# @ .'
                     f' S" {d / "b.SC"}" LOAD-GAME MACHINE-START 99 $8005 WRITE $8005 READ . SAVE-FILE# @ . CR')
        # i.sms has no save; one of another size comes while it runs, and SAVE-STORE leaves it
        lines.append(f'S" {d / "i.sms"}" LOAD-GAME MACHINE-START 8 $FFFC WRITE 1 $8000 WRITE'
                     f' S" {d / "i.sav"}" W/O BIN CREATE-FILE THROW >R S" 0123456789" R@ WRITE-FILE THROW R> CLOSE-FILE THROW'
                     f' [\'] SAVE-STORE CATCH . CR')
        script = d / 'run.fs'
        script.write_text('INCLUDE emu/sega/sega.fs\nINCLUDE emu/sega/cartridge.fs\nALSO Z80 ALSO SEGA DECIMAL\n'
                          + '\n'.join(f': CHECK{k} {x} ; CHECK{k}' for k, x in enumerate(lines)) + '\nBYE\n')
        r = subprocess.run([sigma, str(script)], capture_output=True, text=True)
        out = [x.split() for x in r.stdout.strip().splitlines()]
        if any(not all(v.lstrip('-').isdigit() for v in x) for x in out): print(r.stdout[-600:], r.stderr[-300:]); sys.exit(1)
        for (name, kind, want), got in zip(cases, out):
            checks += 1
            if tuple(int(v) for v in got) != want: bad += 1; print(f'{name} (kind {kind}): {got} not {list(want)}')
        last = out[len(cases):]
        want = [[5, 0x42, 0, 0x41, 0x41, 5], [BAD_SAVE, 2, 32768, 77, -1], [99, 255, 0, 0x23, 0], [BAD_SAVE]]
        for g, w in zip(last, want):
            checks += 1
            if [int(v) for v in g] != w: bad += 1; print(f'mapper and save: {g} not {w}')
        checks += 1
        saved = (d / 'f.sav').read_bytes()
        if len(saved) != 32768 or saved[5] != 77 or saved[6] != 6: bad += 1; print('f.sav was not written again')
        checks += 1
        if (d / 'i.sav').read_bytes() != b'0123456789': bad += 1; print('i.sav was changed')
        checks += 1
        if r.returncode: bad += 1; print('sigma ended with', r.returncode, r.stderr[-300:])
        checks += 1
        if (d / 'c.sav').read_bytes() != bytes(32769): bad += 1; print('c.sav was changed')
        if len(out) < len(cases) + 4: bad += 1; print('the Forth output ends early:', r.stdout[-300:], r.stderr[-300:])
    print(f'{checks} checks, {bad} wrong'); sys.exit(bad != 0)


if __name__ == '__main__': main()
