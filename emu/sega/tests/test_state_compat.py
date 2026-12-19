"""Actual v1 fixtures from c2e3f57, and v2 fixtures from c40027a, and transactional v4 identity checks.
Run: python emu/sega/tests/test_state_compat.py (uses PATH sigma)
Only generated cartridges are used; no game ROM is copied.
"""
from pathlib import Path
import struct
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
SIGMA = 'sigma'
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


def archive_revision(destination, revision):
    files = ['emu/6502/bus.fs', 'emu/z80/cpu.fs', 'emu/z80/z80.fs',
             'emu/sega/sega.fs', 'emu/sega/tms9918.fs', 'emu/sega/mode4.fs',
             'emu/sega/psg.fs', 'emu/sega/cartridge.fs', 'emu/sega/state.fs']
    if revision != OLD_REV:
        files += ['emu/sega/profiles.fs']
    if subprocess.run(['git', 'cat-file', '-e', f'{revision}:emu/sega/io.fs'], cwd=ROOT, capture_output=True).returncode == 0:
        files += ['emu/sega/io.fs']
    for name in files:
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(subprocess.check_output(['git', 'show', f'{revision}:{name}'], cwd=ROOT))


def prelude(game, state, out, pal=False, legacy=False):
    dump_parts = (': FROZEN-OUT V1-PARTS# @ 0 ?DO DUP V1-PARTS I 2* CELLS + 2@ '
                  '>R SWAP R@ MOVE R> + LOOP DROP ;\n'
                  ': DUMP-PARTS FROZEN-OUT ; : DUMP-SIZE V1-SIZE @ ;\n' if legacy else
                  ': DUMP-PARTS PARTS-OUT ; : DUMP-SIZE PARTS-SIZE @ ;\n')
    return ('INCLUDE emu/sega/sega.fs\nINCLUDE emu/sega/cartridge.fs\nINCLUDE emu/sega/state.fs\n'
            'ALSO EXTENSION ALSO Z80 ALSO SEGA DEFINITIONS DECIMAL\n'
            f'S" {game.as_posix()}" LOAD-GAME ' + ('TRUE PAL? ! ' if pal else '') + 'MACHINE-START\n'
            f'S" {state.as_posix()}" DUP STATE-FILE# ! STATE-FILE SWAP MOVE\n'
            ': GO ( n -- ) 0 ?DO FRAME LOOP ;\n' + dump_parts +
            f': DUMP STATE-AREA DUMP-PARTS S" {out.as_posix()}" W/O BIN CREATE-FILE THROW >R '
            'STATE-AREA DUMP-SIZE R@ WRITE-FILE THROW R> CLOSE-FILE THROW ;\n')


def main():
    with tempfile.TemporaryDirectory(prefix='sms-state-') as temp:
        base = Path(temp)
        old = base / 'old'
        old.mkdir()
        archive_revision(old, OLD_REV)
        phase2 = base / 'phase2'
        archive_revision(phase2, 'c40027a')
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
            source = prelude(game, state, actual, pal, legacy=True)
            run(ROOT, source + 'STATE-LOAD 10 GO DUMP')
            check(expected.read_bytes() == actual.read_bytes(), f'{extension}: v1 new-process continuation')
            run(ROOT, source + '3 GO STATE-LOAD 10 GO DUMP')
            check(expected.read_bytes() == actual.read_bytes(), f'{extension}: v1 running-machine continuation')
            run(ROOT, source + f'{(1 if extension == "sg" else 0)} KIND ! STATE-LOAD 10 GO DUMP')
            check(expected.read_bytes() == actual.read_bytes(), f'{extension}: next-machine selection must not reject v1')
            # The v2 fixture is produced by the actual phase-2 implementation.
            run(phase2, prelude(game, state, expected, pal) + '5 GO STATE-SAVE 10 GO DUMP')
            old_v2 = state.read_bytes()
            check(struct.unpack_from('<Q', old_v2, 10)[0] == 2, 'fixture was not v2')
            for prefix in ('', '3 GO '):
                run(ROOT, source + prefix + 'STATE-LOAD 10 GO DUMP')
                check(expected.read_bytes() == actual.read_bytes(), f'{extension}: archived v2 continuation')
            source = prelude(game, state, actual, pal)
            run(ROOT, source + '5 GO STATE-SAVE 10 GO DUMP')
            v2 = state.read_bytes()
            check(struct.unpack_from('<Q', v2, 10)[0] == 8, 'save was not v8')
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
