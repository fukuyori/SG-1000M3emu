"""Actual v1 fixtures from c2e3f57, and transactional v2 identity checks.
Run: python emu/sega/tests/test_state_compat.py SIGMA
Only generated cartridges are used; no game ROM is copied.
"""
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
SIGMA = str(Path(sys.argv[1]).resolve())
OLD_REV = 'c2e3f57'
checks = 0


def run(folder, text):
    with tempfile.TemporaryDirectory(prefix='sms-state-run-') as script_folder:
        script = Path(script_folder) / 'check.fs'
        script.write_text(text + '\n." TEST-FINISHED" CR BYE\n', encoding='utf-8')
        r = subprocess.run([SIGMA, str(script)], cwd=folder, capture_output=True, text=True, timeout=45)
    if r.returncode or 'TEST-FINISHED' not in r.stdout or any(s in r.stdout for s in ('UNDER FLOW', 'UNDEFINED', 'THROW', 'ERROR', 'BACKTRACE')):
        raise AssertionError((r.returncode, r.stdout[-1800:], r.stderr[-500:]))
    return r.stdout


def check(flag, message):
    global checks
    checks += 1
    if not flag:
        raise AssertionError(message)


def prelude(game, state, out, pal=False):
    return ('INCLUDE emu/sega/sega.fs\nINCLUDE emu/sega/cartridge.fs\nINCLUDE emu/sega/state.fs\n'
            'ALSO EXTENSION ALSO Z80 ALSO SEGA DEFINITIONS DECIMAL\n'
            f'S" {game.as_posix()}" LOAD-GAME ' + ('TRUE PAL? ! ' if pal else '') + 'MACHINE-START\n'
            f'S" {state.as_posix()}" DUP STATE-FILE# ! STATE-FILE SWAP MOVE\n'
            ': GO ( n -- ) 0 ?DO FRAME LOOP ;\n'
            f': DUMP STATE-AREA PARTS-OUT S" {out.as_posix()}" W/O BIN CREATE-FILE THROW >R '
            'STATE-AREA PARTS-SIZE @ R@ WRITE-FILE THROW R> CLOSE-FILE THROW ;\n')


def main():
    with tempfile.TemporaryDirectory(prefix='sms-state-') as temp:
        base = Path(temp)
        old = base / 'old'
        old.mkdir()
        files = ['emu/6502/bus.fs', 'emu/z80/cpu.fs', 'emu/z80/z80.fs',
                 'emu/sega/sega.fs', 'emu/sega/tms9918.fs', 'emu/sega/mode4.fs',
                 'emu/sega/psg.fs', 'emu/sega/cartridge.fs', 'emu/sega/state.fs']
        for name in files:
            p = old / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(subprocess.check_output(['git', 'show', f'{OLD_REV}:{name}'], cwd=ROOT))
        for extension, pal in ((e, p) for e in ('sg', 'sc', 'sms') for p in (False, True)):
            game = base / f'synthetic.{extension}'
            game.write_bytes(bytes([0x21, 0, 0xc0, 0x34, 0x18, 0xfd]) + bytes(32762))
            sav = game.with_suffix('.sav')
            sav.write_bytes(bytes(range(256)) * 128)
            protected = sav.read_bytes()
            state = base / f'{extension}.state'
            expected = base / f'{extension}-old.dump'
            run(old, prelude(game, state, expected, pal) + '5 GO STATE-SAVE 10 GO DUMP')
            v1 = state.read_bytes()
            check(struct.unpack_from('<Q', v1, 10)[0] == 1, 'fixture was not v1')
            actual = base / f'{extension}-new.dump'
            source = prelude(game, state, actual, pal)
            run(ROOT, source + 'STATE-LOAD 10 GO DUMP')
            check(expected.read_bytes() == actual.read_bytes(), f'{extension}: v1 new-process continuation')
            run(ROOT, source + '3 GO STATE-LOAD 10 GO DUMP')
            check(expected.read_bytes() == actual.read_bytes(), f'{extension}: v1 running-machine continuation')
            run(ROOT, source + f'{(1 if extension == "sg" else 0)} KIND ! STATE-LOAD 10 GO DUMP')
            check(expected.read_bytes() == actual.read_bytes(), f'{extension}: next-machine selection must not reject v1')
            run(ROOT, source + '5 GO STATE-SAVE 10 GO DUMP')
            v2 = state.read_bytes()
            check(struct.unpack_from('<Q', v2, 10)[0] == 2, 'save was not v2')
            expected_v2 = actual.read_bytes()
            run(ROOT, source + 'STATE-LOAD 10 GO DUMP')
            check(expected_v2 == actual.read_bytes(), f'{extension}: v2 continuation')
            run(ROOT, source + '3 GO STATE-LOAD 10 GO DUMP')
            check(expected_v2 == actual.read_bytes(), f'{extension}: v2 running-machine continuation')
            # A failed read must preserve every serialized machine byte and the .sav.
            rejection = (': REJECT ( expected -- ) >R STATE-AREA DUP PARTS-OUT '
                         'PARTS-SIZE @ ALLOCATE THROW DUP >R PARTS-SIZE @ MOVE '
                         "['] STATE-LOAD CATCH R> R> ROT <> IF -99 THROW THEN "
                         'STATE-AREA PARTS-OUT DUP PARTS-SIZE @ STATE-AREA PARTS-SIZE @ COMPARE '
                         'SWAP FREE THROW IF -98 THROW THEN ;\n')
            mutations = [('version', 0, 99, -4615), ('cell', 1, 4, -4615),
                         ('machine', 2, 99, -4616), ('pal', 3, 99, -4616),
                         ('size', 4, 99, -4616), ('hash', 5, 99, -4616)]
            mutations += [(f'config{i}', i, 99, -4616) for i in range(6, 13)]
            for label, cell, value, error in mutations:
                bad = bytearray(v2)
                struct.pack_into('<Q', bad, 10 + cell * 8, value)
                state.write_bytes(bad)
                run(ROOT, source + rejection + f'3 GO {error} REJECT')
                check(sav.read_bytes() == protected, f'{extension} {label}: .sav changed')
            for bad in (v2[:-1], v2 + b'x', b'BAD!' + v2[4:]):
                state.write_bytes(bad)
                run(ROOT, source + rejection + '3 GO -4615 REJECT')
                check(sav.read_bytes() == protected, 'corrupt state changed .sav')
            state.write_bytes(v1)
            run(ROOT, source + rejection + '1 MODEL-ID ! -4619 REJECT')
            check(sav.read_bytes() == protected, 'legacy rejection changed .sav')
            for var in ('IO-KIND', 'VDP-KIND', 'FM-KIND', 'MAPPER-KIND', 'CART-RAM-SIZE', 'BOOT-KIND'):
                run(ROOT, source + rejection + f'99 {var} ! -4619 REJECT')
                check(sav.read_bytes() == protected, f'legacy {var} changed .sav')
    print(f'{checks} state compatibility checks, 0 wrong')


if __name__ == '__main__':
    main()
