"""MSX v6 state continuation and real v5 migration; generated cartridges only.

PowerShell: python emu/sega/tests/test_msx_state.py --baseline DIR
DIR is a private historical fe8d381/3cef453 checkout prepared by the main agent.
Uses PATH sigma; never downloads sources or copies a game ROM.
"""
import argparse
from pathlib import Path
import struct
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
MODELS = (0, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, required=True)
    baseline = parser.parse_args().baseline.resolve()
    assert (baseline / 'emu/sega/state.fs').exists(), 'Prepare the historical v5 source directory first'
    checks = 0
    with tempfile.TemporaryDirectory(prefix='sega-msx-state-') as folder:
        base = Path(folder)
        game = base / 'generated.sms'
        state = base / 'generated.state'
        dump = base / 'parts.bin'
        script = base / 'check.fs'
        # The executing code stays in the fixed first 16 KiB. Each 8 KiB page
        # has its own tag, including pages 32..63, so 16 KiB bank confusion fails.
        program = bytes.fromhex('F3 21 00 C1 34 18 FD')
        game.write_bytes(b''.join(program + bytes([page]) * (8192 - len(program)) for page in range(64)))
        sav = game.with_suffix('.sav')
        protected = b'existing save belongs to another cartridge layout'
        sav.write_bytes(protected)
        common = f'''INCLUDE emu/sega/sega.fs
INCLUDE emu/sega/cartridge.fs
INCLUDE emu/sega/state.fs
ALSO EXTENSION ALSO Z80 ALSO SEGA DEFINITIONS DECIMAL
: ASSERT 0= IF -4999 THROW THEN ;
: LOAD CHOICES-RESET 4 CHOOSE-MAPPER S" {game.as_posix()}" LOAD-GAME ;
S" {state.as_posix()}" DUP STATE-FILE# ! STATE-FILE SWAP MOVE
VARIABLE PCM-HASH
: GO $CBF29CE484222325 PCM-HASH ! 0 ?DO FRAME
 SAMPLES SAMPLE# @ 2* BOUNDS ?DO PCM-HASH @ I C@ XOR $100000001B3 * PCM-HASH ! LOOP LOOP ;
: TRACE ." PCM " PCM-HASH @ . CR ;
: DUMP STATE-AREA PARTS-OUT S" {dump.as_posix()}" W/O BIN CREATE-FILE THROW >R
 STATE-AREA PARTS-SIZE @ R@ WRITE-FILE THROW R> CLOSE-FILE THROW ;
: SELECT 33 0 WRITE 34 1 WRITE 35 2 WRITE 36 3 WRITE ;
: MAP-CHECK $9FFF READ 33 = ASSERT $BFFF READ 34 = ASSERT
 $5FFF READ 35 = ASSERT $7FFF READ 36 = ASSERT ;
: REG! $F0 OUT-NOW $F1 OUT-NOW ;
: TONE $85 $7F OUT-NOW 2 $7F OUT-NOW $90 $7F OUT-NOW
 FM-KIND @ IF $10 $30 REG! $AD $10 REG! $19 $20 REG! 1 $F2 OUT-NOW THEN ;
'''

        def run(code, prefix=common, cwd=ROOT):
            script.write_text(prefix + code + '\n." MSX-STATE-DONE" CR BYE\n', encoding='utf8')
            result = subprocess.run(['sigma', str(script)], cwd=cwd, text=True,
                                    capture_output=True, timeout=60)
            assert result.returncode == 0 and 'MSX-STATE-DONE' in result.stdout, result.stdout + result.stderr
            return [line for line in result.stdout.splitlines() if line.startswith('PCM ')]

        for model in MODELS:
            for pal in ((False, True) if model < 12 else (False,)):
                setup = f'LOAD {model} MODEL-ID ! {-int(pal)} PAL? ! MACHINE-START TONE\n'
                run(setup + 'MAPPER C@ 2 = ASSERT MAPPER 1+ C@ 3 = ASSERT '
                    'MAPPER 2 + C@ 0= ASSERT MAPPER 3 + C@ 1 = ASSERT '
                    'BANKS @ BANKS CELL+ @ OR BANKS 2 CELLS + @ OR 0= ASSERT')
                # The unused BANKS cells deliberately contain nonzero values.
                # Loading/remapping must preserve them without using them as pages.
                prepare = setup + 'SELECT MAP-CHECK 99 BANKS ! 100 BANKS CELL+ ! 101 BANKS 2 CELLS + ! 7 GO STATE-SAVE\n'
                pcm = run(prepare + '8 GO MAP-CHECK DUMP TRACE SAVE-STORE')
                expected = dump.read_bytes()
                payload = state.read_bytes()
                assert struct.unpack_from('<Q', payload, 10)[0] == 8
                assert struct.unpack_from('<Q', payload, 10 + 10 * 8)[0] == 4
                for lead in ('', '3 GO 1 0 WRITE 2 1 WRITE 3 2 WRITE 4 3 WRITE '):
                    assert run(setup + lead + 'STATE-LOAD MAP-CHECK 8 GO DUMP TRACE SAVE-STORE') == pcm
                    assert dump.read_bytes() == expected, (model, pal, 'MSX continuation')
                    assert sav.read_bytes() == protected
                    checks += 1
                if 6 <= model <= 13:
                    disabled = setup + 'SELECT $E8 MEMORY-CONTROL! STATE-SAVE\n'
                    wanted = run(disabled + '$A8 MEMORY-CONTROL! MAP-CHECK 5 GO DUMP TRACE')
                    expected = dump.read_bytes()
                    assert run(setup + 'STATE-LOAD 9 0 WRITE 10 1 WRITE $A8 MEMORY-CONTROL! MAP-CHECK 5 GO DUMP TRACE') == wanted
                    assert dump.read_bytes() == expected, (model, pal, 'disabled mapper write or restore')
                    checks += 1

        # A v5-looking header cannot make the old format identify mapper 4,
        # even though the v5 and v6 bodies currently have exactly the same size.
        setup = 'LOAD 0 MODEL-ID ! FALSE PAL? ! MACHINE-START\n'
        run(setup + 'SELECT 3 GO STATE-SAVE')
        valid = state.read_bytes()
        sizes = {1: 58 + 107524, 2: 114 + 107524, 3: 114 + 119820,
                 4: 114 + 119828, 5: 114 + 127516}
        for version, size in sizes.items():
            old = bytearray(valid[:58] + valid[114:114 + 107524] if version == 1 else valid[:size])
            struct.pack_into('<Q', old, 10, version)
            state.write_bytes(old)
            run(setup + '777 LC ! DUMP')
            before = dump.read_bytes()
            run(setup + "777 LC ! ' STATE-LOAD CATCH STATE-LEGACY = ASSERT DUMP SAVE-STORE")
            assert dump.read_bytes() == before and sav.read_bytes() == protected
            checks += 1

        for bad in (valid[:-1], valid + b'x', b'BAD!' + valid[4:]):
            state.write_bytes(bad)
            run(setup + '777 LC ! DUMP')
            before = dump.read_bytes()
            run(setup + "777 LC ! ' STATE-LOAD CATCH BAD-STATE = ASSERT DUMP")
            assert dump.read_bytes() == before and sav.read_bytes() == protected
            checks += 1

        # The historical implementation produces the actual v5 files. Mapper2
        # avoids .sav reads because the protected file deliberately has another size.
        old_common = common.replace('4 CHOOSE-MAPPER', '2 CHOOSE-MAPPER')
        frozen_common = old_common.replace('DUMP STATE-AREA PARTS-OUT', 'DUMP STATE-AREA V5-PARTS-OUT').replace('STATE-AREA PARTS-SIZE @ R@ WRITE-FILE', 'STATE-AREA V5-SIZE @ R@ WRITE-FILE')
        for model in MODELS:
            for pal in ((False, True) if model < 12 else (False,)):
                setup = f'LOAD {model} MODEL-ID ! {-int(pal)} PAL? ! MACHINE-START TONE\n'
                pcm = run(setup + '3 GO STATE-SAVE 8 GO DUMP TRACE', old_common, baseline)
                expected = dump.read_bytes()
                assert struct.unpack_from('<Q', state.read_bytes(), 10)[0] == 5
                for lead in ('', '2 GO '):
                    assert run(setup + lead + 'STATE-LOAD 8 GO DUMP TRACE', frozen_common) == pcm
                    assert dump.read_bytes() == expected, (model, pal, 'historical v5 continuation')
                    assert sav.read_bytes() == protected
                    checks += 1
    print(f'{checks} MSX v6 state/old-v5 continuation/rejection checks, 0 wrong')


if __name__ == '__main__':
    main()
