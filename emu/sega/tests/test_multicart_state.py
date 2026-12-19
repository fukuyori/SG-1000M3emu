"""Current Korean multicart state and frozen-v6 migration; generated data only.

PowerShell: python emu/sega/tests/test_multicart_state.py --baseline DIR
DIR is the main agent's private historical 35f644d v6 source checkout.
Uses PATH sigma. No source downloads or private game copies.
"""
import argparse
from pathlib import Path
import struct
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, required=True)
    baseline = parser.parse_args().baseline.resolve()
    assert (baseline / 'emu/sega/state.fs').exists()
    checks = 0
    with tempfile.TemporaryDirectory(prefix='sega-multicart-state-') as folder:
        base = Path(folder)
        game, small = base / 'generated.sms', base / 'small.sms'
        state, dump, script = base / 'generated.state', base / 'parts.bin', base / 'check.fs'
        program = bytes.fromhex('F3 21 00 C1 34 18 FD')
        pages = [program + bytes([page]) * (8192 - len(program)) for page in range(256)]
        game.write_bytes(b''.join(pages))
        small.write_bytes(b''.join(pages[:64]))
        protected = bytes(range(256)) * 128
        for rom in (game, small):
            rom.with_suffix('.sav').write_bytes(protected)
        common = f'''INCLUDE emu/sega/sega.fs
INCLUDE emu/sega/cartridge.fs
INCLUDE emu/sega/state.fs
ALSO EXTENSION ALSO Z80 ALSO SEGA DEFINITIONS DECIMAL
: ASSERT 0= IF -4999 THROW THEN ;
: LOAD ( mapper -- ) CHOICES-RESET CHOOSE-MAPPER S" {game.as_posix()}" LOAD-GAME
 S" {state.as_posix()}" DUP STATE-FILE# ! STATE-FILE SWAP MOVE ;
VARIABLE PCM-HASH
: GO $CBF29CE484222325 PCM-HASH ! 0 ?DO FRAME
 SAMPLES SAMPLE# @ 2* BOUNDS ?DO PCM-HASH @ I C@ XOR $100000001B3 * PCM-HASH ! LOOP LOOP ;
: TRACE ." PCM " PCM-HASH @ . CR ;
: DUMP STATE-AREA PARTS-OUT S" {dump.as_posix()}" W/O BIN CREATE-FILE THROW >R
 STATE-AREA PARTS-SIZE @ R@ WRITE-FILE THROW R> CLOSE-FILE THROW ;
: REG! $F0 OUT-NOW $F1 OUT-NOW ;
: TONE $85 $7F OUT-NOW 2 $7F OUT-NOW $90 $7F OUT-NOW
 FM-KIND @ IF $10 $30 REG! $AD $10 REG! $19 $20 REG! 1 $F2 OUT-NOW THEN ;
'''

        def run(code, prefix=common, cwd=ROOT):
            script.write_text(prefix + code + '\n." MULTICART-STATE-DONE" CR BYE\n', encoding='utf8')
            result = subprocess.run(['sigma', str(script)], cwd=cwd, capture_output=True,
                                    text=True, timeout=60)
            assert result.returncode == 0 and 'MULTICART-STATE-DONE' in result.stdout, result.stdout + result.stderr
            return [line for line in result.stdout.splitlines() if line.startswith('PCM ')]

        def mapping(values):
            return ' '.join(f'${address:04X} READ {value} = ASSERT'
                            for address, value in zip((0x1FFF, 0x3FFF, 0x5FFF, 0x7FFF, 0x9FFF, 0xBFFF), values)) + '\n'

        selections = {
            5: ('165 $2000 WRITE\n', (0, 0, 186, 187, 184, 185)),
            6: ('99 $0000 WRITE 100 $0100 WRITE 101 $0200 WRITE 102 $0300 WRITE\n', (0, 101, 100, 102, 99, 101)),
            7: ('33 $2000 WRITE\n', (132, 133, 134, 135, 132, 133)),
            8: ('33 $FFFF WRITE WRAM $1FFF + C@ 33 = ASSERT\n', (132, 133, 134, 135, 0, 1)),
        }
        # Compat, held-bus export, Japanese FM, and Mark III FM; PAL only where supported.
        for model in (0, 9, 13, 15):
            for pal in ((False, True) if model < 12 else (False,)):
                for mapper, (select, tags) in selections.items():
                    setup = f'{mapper} LOAD {model} MODEL-ID ! {-int(pal)} PAL? ! MACHINE-START TONE CART-RAM 1+ C@ 0= ASSERT\n'
                    prepare = setup + select + mapping(tags) + '99 BANKS ! 100 BANKS CELL+ ! 101 BANKS 2 CELLS + ! 7 GO STATE-SAVE\n'
                    pcm = run(prepare + '8 GO DUMP TRACE SAVE-STORE')
                    expected = dump.read_bytes()
                    assert struct.unpack_from('<Q', state.read_bytes(), 10)[0] == 8
                    for lead in ('', '3 GO '):
                        assert run(setup + lead + 'STATE-LOAD\n' + mapping(tags) + '8 GO DUMP TRACE SAVE-STORE') == pcm
                        assert dump.read_bytes() == expected, (model, pal, mapper, 'continuation')
                        assert game.with_suffix('.sav').read_bytes() == protected
                        checks += 1

        # Same reg2 value has two states: initial fixed 2000 page1 vs linked page5.
        setup = '6 LOAD 9 MODEL-ID ! FALSE PAL? ! MACHINE-START\n'
        for select, linked, tags in (('', 0, (0, 1, 2, 3, 4, 5)),
                                     ('5 $0200 WRITE\n', 1, (0, 5, 2, 3, 4, 5))):
            pcm = run(setup + select + f'MAPPER 2 + C@ 5 = ASSERT MAPPER-LINKED @ {linked} = ASSERT\n'
                      + mapping(tags) + 'STATE-SAVE 5 GO DUMP TRACE')
            expected = dump.read_bytes()
            assert run(setup + '8 $0200 WRITE STATE-LOAD\n' + f'MAPPER-LINKED @ {linked} = ASSERT\n'
                       + mapping(tags) + '5 GO DUMP TRACE') == pcm
            assert dump.read_bytes() == expected
            checks += 1
        run(setup + '5 $0200 WRITE $E8 MEMORY-CONTROL! STATE-SAVE $A8 MEMORY-CONTROL! 5 GO DUMP TRACE')
        expected = dump.read_bytes()
        run(setup + 'STATE-LOAD 9 $0200 WRITE $A8 MEMORY-CONTROL! MAPPER 2 + C@ 5 = ASSERT 5 GO DUMP TRACE')
        assert dump.read_bytes() == expected
        checks += 1

        # Invalid link flags cannot change any machine byte or an existing save.
        for mapper, invalid in ((5, 1), (6, 2), (7, 1), (8, 1)):
            setup = f'{mapper} LOAD 0 MODEL-ID ! MACHINE-START\n'
            run(setup + '3 GO STATE-SAVE')
            valid = bytearray(state.read_bytes())
            struct.pack_into('<Q', valid, len(valid) - 8, invalid)
            state.write_bytes(valid)
            run(setup + '777 LC ! DUMP')
            before = dump.read_bytes()
            run(setup + "777 LC ! ' STATE-LOAD CATCH BAD-STATE = ASSERT DUMP SAVE-STORE")
            assert dump.read_bytes() == before and game.with_suffix('.sav').read_bytes() == protected
            checks += 1

        sizes = {1: 58 + 107524, 2: 114 + 107524, 3: 114 + 119820,
                 4: 114 + 119828, 5: 114 + 127516, 6: 114 + 127516}
        # Both new mapper identities and newly accepted ROM sizes are outside every old domain.
        for mapper in (1, 4, 5, 6, 7, 8):
            setup = f'{mapper} LOAD 0 MODEL-ID ! MACHINE-START\n'
            run(setup + '3 GO STATE-SAVE')
            valid = state.read_bytes()
            for version, size in sizes.items():
                old = bytearray(valid[:58] + valid[114:114 + 107524] if version == 1 else valid[:size])
                struct.pack_into('<Q', old, 10, version)
                state.write_bytes(old)
                run(setup + '777 LC ! DUMP')
                before = dump.read_bytes()
                run(setup + "777 LC ! ' STATE-LOAD CATCH STATE-LEGACY = ASSERT DUMP SAVE-STORE")
                assert dump.read_bytes() == before and game.with_suffix('.sav').read_bytes() == protected
                checks += 1

        # Isolate the mapper-domain guard from the ROM-capacity guard as well.
        small_common = common.replace(game.as_posix(), small.as_posix())
        for mapper in (5, 6, 7, 8):
            setup = f'{mapper} LOAD 0 MODEL-ID ! MACHINE-START\n'
            run(setup + '3 GO STATE-SAVE', small_common)
            valid = state.read_bytes()
            for version, size in sizes.items():
                old = bytearray(valid[:58] + valid[114:114 + 107524] if version == 1 else valid[:size])
                struct.pack_into('<Q', old, 10, version)
                state.write_bytes(old)
                run(setup + '777 LC ! DUMP', small_common)
                before = dump.read_bytes()
                run(setup + "777 LC ! ' STATE-LOAD CATCH STATE-LEGACY = ASSERT DUMP SAVE-STORE", small_common)
                assert dump.read_bytes() == before and small.with_suffix('.sav').read_bytes() == protected
                checks += 1

        # True historical v6 files are generated from the supplied source-only baseline.
        old_common = common.replace(game.as_posix(), small.as_posix())
        for model, mapper in ((0, 1), (5, 2), (9, 4), (13, 4), (15, 3)):
            setup = f'{mapper} LOAD {model} MODEL-ID ! FALSE PAL? ! MACHINE-START TONE\n'
            pcm = run(setup + '3 GO STATE-SAVE 8 GO DUMP TRACE', old_common, baseline)
            expected = dump.read_bytes()
            assert struct.unpack_from('<Q', state.read_bytes(), 10)[0] == 6
            for lead in ('', '2 GO '):
                assert run(setup + lead + 'STATE-LOAD MAPPER-LINKED @ 0= ASSERT 8 GO DUMP TRACE', old_common) == pcm
                assert dump.read_bytes()[:len(expected)] == expected
                assert len(dump.read_bytes()) == len(expected) + 8
                assert small.with_suffix('.sav').read_bytes() == protected
                checks += 1
    print(f'{checks} multicart v7 state/link/capacity/old-v6 checks, 0 wrong')


if __name__ == '__main__':
    main()
