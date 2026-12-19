"""SG additional-RAM state v8 and actual frozen-v7 migration; generated data only.

PowerShell: python emu/sega/tests/test_sg_ram_state.py --baseline DIR
DIR is the main agent's source-only 8e410a6 v7 checkout. Uses PATH sigma.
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
    with tempfile.TemporaryDirectory(prefix='sega-sg-ram-state-') as folder:
        base = Path(folder)
        game = base / 'generated.sg'
        state, dump, script = base / 'generated.state', base / 'parts.bin', base / 'check.fs'
        # The loop runs below the Type-A overlay and modifies internal RAM only.
        program = bytes.fromhex('F3 21 00 C3 34 18 FD')
        rom = b''.join(program + bytes([page]) * (8192 - len(program)) for page in range(4))
        game.write_bytes(rom)
        protected = bytes(range(256)) * 128
        game.with_suffix('.sav').write_bytes(protected)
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
: SEED 32768 0 DO I 17 * 91 + CART-RAM I + C! LOOP
 8192 0 DO I 11 * 37 + WRAM I + C! LOOP ;
: CART-CLEAR? 8192 0 DO CART-RAM I + C@ 0= ASSERT LOOP ;
: EXTRA-BASE MAPPER-KIND @ 9 = IF $8000 ELSE $2000 THEN ;
: SG-MAP? EXTRA-BASE READ 91 = ASSERT EXTRA-BASE 1+ READ 108 = ASSERT
 EXTRA-BASE $1FFF + READ 74 = ASSERT
 $C123 READ 166 = ASSERT $C523 READ 166 = ASSERT $FFFF READ 26 = ASSERT
 MAPPER-KIND @ CASE
  9 OF $A123 READ 1 = ASSERT $BFFF READ 1 = ASSERT ENDOF
  10 OF $8123 READ 0= ASSERT $A123 READ 1 = ASSERT ENDOF
  -4999 THROW ENDCASE ;
: SG-WRITE? 77 EXTRA-BASE WRITE CART-RAM C@ 77 = ASSERT
 $C000 READ 37 = ASSERT WRAM C@ 37 = ASSERT
 91 EXTRA-BASE WRITE CART-RAM C@ 91 = ASSERT SG-MAP? ;
: REG! $F0 OUT-NOW $F1 OUT-NOW ;
: TONE $85 $7F OUT-NOW 2 $7F OUT-NOW $90 $7F OUT-NOW
 FM-KIND @ IF $10 $30 REG! $AD $10 REG! $19 $20 REG! 1 $F2 OUT-NOW THEN ;
'''

        def run(code, prefix=common, cwd=ROOT):
            script.write_text(prefix + code + '\n." SG-RAM-STATE-DONE" CR BYE\n', encoding='utf8')
            result = subprocess.run(['sigma', str(script)], cwd=cwd, capture_output=True,
                                    text=True, timeout=60)
            assert result.returncode == 0 and 'SG-RAM-STATE-DONE' in result.stdout, result.stdout + result.stderr
            return [line for line in result.stdout.splitlines() if line.startswith('PCM ')]

        for mapper in (9, 10):
            for pal in (False, True):
                setup = f'{mapper} LOAD {-int(pal)} PAL? ! MACHINE-START\n'
                prepare = setup + ('CART-RAM-SIZE @ 8192 = ASSERT CART-RAM 1+ C@ 0= ASSERT\n'
                                   'SEED SG-MAP? SG-WRITE? 7 GO STATE-SAVE\n')
                pcm = run(prepare + '8 GO DUMP TRACE SAVE-STORE')
                expected = dump.read_bytes()
                payload = state.read_bytes()
                assert len(payload) == 127638 and struct.unpack_from('<Q', payload, 10)[0] == 8
                # Same-process restore after the machine has advanced beyond the save point.
                traces = run(prepare + '8 GO TRACE STATE-LOAD SG-MAP? SG-WRITE? 8 GO DUMP TRACE SAVE-STORE')
                assert traces == pcm + pcm and dump.read_bytes() == expected
                checks += 1
                # Fresh process; no dependence on pointers or the prior RAM contents.
                assert run(setup + 'STATE-LOAD SG-MAP? SG-WRITE? 8 GO DUMP TRACE SAVE-STORE') == pcm
                assert dump.read_bytes() == expected
                assert game.with_suffix('.sav').read_bytes() == protected
                checks += 1
                # Reset retains active RAM, while a fresh power clears the new active 8K only.
                run(setup + '77 CART-RAM ! RESET CART-RAM @ 77 = ASSERT\n'
                    'MACHINE-START CART-CLEAR?\n')
                checks += 1

        sizes = {1: 58 + 107524, 2: 114 + 107524, 3: 114 + 119820,
                 4: 114 + 119828, 5: 114 + 127516, 6: 114 + 127516, 7: 114 + 127524}
        for mapper in (9, 10):
            setup = f'{mapper} LOAD FALSE PAL? ! MACHINE-START\n'
            run(setup + 'SEED 3 GO STATE-SAVE')
            valid = state.read_bytes()

            def reject(payload, error, extra=''):
                nonlocal checks
                state.write_bytes(payload)
                run(setup + extra + '777 LC ! DUMP')
                before = dump.read_bytes()
                run(setup + extra + f"777 LC ! ' STATE-LOAD CATCH {error} = ASSERT DUMP SAVE-STORE")
                assert dump.read_bytes() == before
                assert game.with_suffix('.sav').read_bytes() == protected
                checks += 1

            # Every old domain rejects the new SG identity even with correct historical length.
            for version, size in sizes.items():
                old = bytearray(valid[:58] + valid[114:114 + 107524] if version == 1 else valid[:size])
                struct.pack_into('<Q', old, 10, version)
                reject(old, 'STATE-LEGACY')
            for cell in range(13):
                bad = bytearray(valid)
                value = struct.unpack_from('<Q', bad, 10 + cell * 8)[0]
                struct.pack_into('<Q', bad, 10 + cell * 8, value ^ (32 if cell == 0 else 1))
                reject(bad, 'BAD-STATE' if cell < 2 else 'STATE-OTHER')
            for bad in (b'X' + valid[1:], valid[:-1], valid + b'X'):
                reject(bad, 'BAD-STATE')
            bad = bytearray(valid)
            struct.pack_into('<Q', bad, len(bad) - 8, 1)
            reject(bad, 'BAD-STATE')
            # Matching a manually corrupted live capacity must not bypass pre-power validation.
            bad = bytearray(valid)
            struct.pack_into('<Q', bad, 10 + 11 * 8, 999)
            reject(bad, 'STATE-OTHER', '999 CART-RAM-SIZE ! ')
            state.write_bytes(valid)
            run(setup + "999 CART-RAM-SIZE ! ' STATE-SAVE CATCH STATE-OTHER = ASSERT")
            assert state.read_bytes() == valid
            checks += 1
            # Identical ROM and RAM size, but a different SG decoder, is still a different machine.
            state.write_bytes(valid)
            other = 19 - mapper
            run(f'{other} LOAD MACHINE-START 777 LC ! DUMP')
            before = dump.read_bytes()
            run(f"{other} LOAD MACHINE-START 777 LC ! ' STATE-LOAD CATCH STATE-OTHER = ASSERT DUMP")
            assert dump.read_bytes() == before
            checks += 1

        # Real v7 saves from the historical source: SG, SC, and SMS mapper/FM domains.
        for suffix, model, mapper in (('sg', 0, 0), ('sc', 0, 0), ('sms', 0, 1),
                                     ('sms', 0, 4), ('sms', 0, 6), ('sms', 0, 8),
                                     ('sms', 13, 2)):
            historical_game = base / f'legacy.{suffix}'
            historical_game.write_bytes(rom)
            historical_game.with_suffix('.sav').write_bytes(protected)
            legacy = common.replace(game.as_posix(), historical_game.as_posix())
            if mapper == 0:
                legacy = legacy.replace('CHOICES-RESET CHOOSE-MAPPER', 'DROP CHOICES-RESET')
            setup = f'{mapper} LOAD {model} MODEL-ID ! FALSE PAL? ! MACHINE-START TONE\n'
            pcm = run(setup + 'SEED 3 GO STATE-SAVE 8 GO DUMP TRACE', legacy, baseline)
            expected = dump.read_bytes()
            assert struct.unpack_from('<Q', state.read_bytes(), 10)[0] == 7
            assert len(expected) == 127524
            # Same/new process migration use the complete frozen body, including inactive backing.
            for lead in ('', '2 GO '):
                assert run(setup + lead + 'STATE-LOAD 8 GO DUMP TRACE', legacy) == pcm
                assert dump.read_bytes() == expected
                assert historical_game.with_suffix('.sav').read_bytes() == protected
                checks += 1

        # Freeze the v7 capacity boundary and the non-default Korean link state too.
        # Tagged 8K pages distinguish fixed page1 from register2's initial page5.
        large = base / 'legacy-2m.sms'
        large.write_bytes(b''.join(program + bytes([page]) * (8192 - len(program))
                                   for page in range(256)))
        large.with_suffix('.sav').write_bytes(protected)
        legacy = common.replace(game.as_posix(), large.as_posix())
        cases = (
            (6, '$3FFF READ 1 = ASSERT $BFFF READ 5 = ASSERT\n5 $0200 WRITE\n',
             'MAPPER-LINKED @ 1 = ASSERT MAPPER 2 + C@ 5 = ASSERT\n'
             '$3FFF READ 5 = ASSERT $BFFF READ 5 = ASSERT\n'),
            (5, '165 $2000 WRITE\n',
             'MAPPER C@ 165 = ASSERT MAPPER-LINKED @ 0= ASSERT\n'
             '$5FFF READ 186 = ASSERT $BFFF READ 185 = ASSERT\n'),
            (8, '33 $FFFF WRITE\n',
             'MAPPER C@ 33 = ASSERT MAPPER-LINKED @ 0= ASSERT\n'
             '$1FFF READ 132 = ASSERT $7FFF READ 135 = ASSERT $BFFF READ 1 = ASSERT\n'),
        )
        for mapper, select, verify in cases:
            setup = f'{mapper} LOAD 0 MODEL-ID ! FALSE PAL? ! MACHINE-START TONE\n'
            pcm = run(setup + 'SEED\n' + select + verify
                      + '3 GO STATE-SAVE 8 GO DUMP TRACE', legacy, baseline)
            expected = dump.read_bytes()
            payload = state.read_bytes()
            assert struct.unpack_from('<Q', payload, 10)[0] == 7
            assert struct.unpack_from('<Q', payload, 10 + 4 * 8)[0] == 2097152
            assert len(expected) == 127524
            # First restore starts in a fresh process; the second restores again after eight frames.
            traces = run(setup + 'STATE-LOAD\n' + verify + '8 GO TRACE STATE-LOAD\n'
                         + verify + '8 GO DUMP TRACE', legacy)
            assert traces == pcm + pcm and dump.read_bytes() == expected
            assert large.with_suffix('.sav').read_bytes() == protected
            checks += 2
    print(f'{checks} SG RAM v8/old-v7 state, rejection and continuation checks, 0 wrong')


if __name__ == '__main__':
    main()
