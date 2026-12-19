"""Codemasters state continuation and .sav protection using generated data only.
Run: python emu/sega/tests/test_mapper_state.py (uses PATH sigma)
"""
from pathlib import Path
import struct
import subprocess
import tempfile
from test_state_compat import archive_revision, run as archive_run

ROOT = Path(__file__).resolve().parents[3]
SIGMA = 'sigma'


def run(base, source):
    script = base / 'check.fs'
    script.write_text(source + '\n." MAPPER-TEST-DONE" CR BYE\n', encoding='utf-8')
    result = subprocess.run([SIGMA, str(script)], cwd=ROOT, capture_output=True,
                            text=True, timeout=45)
    assert result.returncode == 0 and 'MAPPER-TEST-DONE' in result.stdout, (
        result.returncode, result.stdout, result.stderr)


def main():
    checks = 0
    with tempfile.TemporaryDirectory(prefix='sms-mapper-state-') as temp:
        base = Path(temp)
        phase2 = base / 'phase2'
        archive_revision(phase2, 'c40027a')
        game = base / 'generated.sms'
        program = bytes.fromhex('F3 31 F0 DF 21 00 C1 34 18 FD')
        game.write_bytes(b''.join(program + bytes([bank]) * (16384 - len(program))
                                  for bank in range(8)))
        sav = game.with_suffix('.sav')
        protected = b'original save of another size'
        sav.write_bytes(protected)
        for mapper in (2, 3):
            for pal in (False, True):
                state = base / 'generated.state'
                dump = base / 'actual.dump'
                source = ('INCLUDE emu/sega/sega.fs\nINCLUDE emu/sega/cartridge.fs\n'
                          'INCLUDE emu/sega/state.fs\nALSO EXTENSION ALSO Z80 ALSO SEGA DEFINITIONS DECIMAL\n'
                          f'CHOICES-RESET {mapper} CHOOSE-MAPPER\n'
                          f'S" {game.as_posix()}" LOAD-GAME '
                          f'{"TRUE" if pal else "FALSE"} PAL? ! MACHINE-START\n'
                          f'S" {state.as_posix()}" DUP STATE-FILE# ! STATE-FILE SWAP MOVE\n'
                          ': GO 0 ?DO FRAME LOOP ;\n'
                          f': DUMP STATE-AREA PARTS-OUT S" {dump.as_posix()}" '
                          'W/O BIN CREATE-FILE THROW >R STATE-AREA PARTS-SIZE @ '
                          'R@ WRITE-FILE THROW R> CLOSE-FILE THROW ;\n')
                bank_setup = '3 $0000 WRITE 4 $4000 WRITE 5 $8000 WRITE '
                if mapper == 3:
                    bank_setup += '132 $4000 WRITE 66 $A000 WRITE 154 $BFFF WRITE '
                run(base, source + bank_setup + '20 GO STATE-SAVE 10 GO DUMP SAVE-STORE')
                expected = dump.read_bytes()
                v2 = state.read_bytes()
                run(base, source + 'STATE-LOAD 10 GO DUMP SAVE-STORE')
                assert dump.read_bytes() == expected, 'new-process continuation differs'
                checks += 1
                run(base, source + '3 GO 6 $0000 WRITE 17 $A000 WRITE STATE-LOAD 10 GO DUMP SAVE-STORE')
                assert dump.read_bytes() == expected, 'same-process continuation differs'
                checks += 1
                assert sav.read_bytes() == protected, 'Codemasters touched existing .sav'
                checks += 1
                # v1 cannot identify CM hardware: reject before copying its parts.
                # Produce a real frozen v2 body with archived phase-2 code, then
                # remove only its identity fields for a correctly sized v1 rejection.
                archive_run(phase2, source + bank_setup + '20 GO STATE-SAVE 10 GO DUMP')
                archived_v2 = state.read_bytes()
                expected_old = dump.read_bytes()
                legacy_source = source.replace(': DUMP STATE-AREA PARTS-OUT',
                    ': FROZEN-OUT V1-PARTS# @ 0 ?DO DUP V1-PARTS I 2* CELLS + 2@ '
                    '>R SWAP R@ MOVE R> + LOOP DROP ; : DUMP STATE-AREA FROZEN-OUT')
                legacy_source = legacy_source.replace('STATE-AREA PARTS-SIZE @', 'STATE-AREA V1-SIZE @')
                for prefix in ('', '3 GO 6 $0000 WRITE '):
                    run(base, legacy_source + prefix + 'STATE-LOAD 10 GO DUMP SAVE-STORE')
                    assert dump.read_bytes() == expected_old, 'archived v2 mapper continuation differs'
                    assert sav.read_bytes() == protected
                    checks += 1
                v1 = bytearray(archived_v2[:58] + archived_v2[114:])
                struct.pack_into('<Q', v1, 10, 1)
                state.write_bytes(v1)
                run(base, source + 'DUMP')
                before = dump.read_bytes()
                run(base, source + ': REJECT [\'] STATE-LOAD CATCH STATE-LEGACY <> '
                    'IF -99 THROW THEN ; REJECT DUMP SAVE-STORE')
                assert dump.read_bytes() == before and sav.read_bytes() == protected
                checks += 1
                state.write_bytes(v2)
                # A bad Sega save must not replace an already loaded CM game.
                run(base, source + ': TRY-SEGA 1 CHOOSE-MAPPER '
                    f'S" {game.as_posix()}" LOAD-GAME ;\n'
                    ': REJECT [\'] TRY-SEGA CATCH BAD-SAVE <> IF -99 THROW THEN '
                    f'MAPPER-KIND @ {mapper} <> IF -98 THROW THEN ; REJECT DUMP')
                assert dump.read_bytes() == before and sav.read_bytes() == protected
                checks += 1
    print(f'{checks} mapper state/save checks, 0 wrong')


if __name__ == '__main__':
    main()
