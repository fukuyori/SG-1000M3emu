"""v4 bus-latch continuation, frozen v3 migration and transactional rejection."""
from pathlib import Path
import struct
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]


def main():
    checks = 0
    with tempfile.TemporaryDirectory(prefix='sega-bus-state-') as folder:
        base = Path(folder)
        state = base / 'bus.state'
        dump = base / 'parts.dump'
        script = base / 'check.fs'
        prefix = f'''INCLUDE emu/sega/sega.fs
INCLUDE emu/sega/cartridge.fs
INCLUDE emu/sega/state.fs
ALSO EXTENSION ALSO Z80 ALSO SEGA DEFINITIONS DECIMAL
: ASSERT 0= IF -4999 THROW THEN ;
CART-CLEAR CART 49152 ERASE $F3 CART C! $18 CART 1+ C! $FE CART 2 + C!
2 KIND ! 1 MAPPER-KIND !
S" {state.as_posix()}" DUP STATE-FILE# ! STATE-FILE SWAP MOVE
: GO 0 ?DO FRAME LOOP ;
: DUMP STATE-AREA PARTS-OUT S" {dump.as_posix()}" W/O BIN CREATE-FILE THROW >R
 STATE-AREA PARTS-SIZE @ R@ WRITE-FILE THROW R> CLOSE-FILE THROW ;
'''

        def run(code):
            script.write_text(prefix + code + '\n." BUS-STATE-DONE" CR BYE\n', encoding='utf-8')
            r = subprocess.run(['sigma', str(script)], cwd=ROOT, capture_output=True, text=True, timeout=60)
            assert r.returncode == 0 and 'BUS-STATE-DONE' in r.stdout, r.stdout + r.stderr

        for model in (9, 10, 11):
            for pal in (False, True):
                setup = f'{model} MODEL-ID ! {-int(pal)} PAL? ! MACHINE-START\n'
                # Saved last instruction operand is FE in the generated JR -2 loop.
                run(setup + '20 GO DATA-BUS @ 254 = ASSERT STATE-SAVE 5 GO DUMP')
                expected = dump.read_bytes()
                payload = state.read_bytes()
                assert struct.unpack_from('<Q', payload, 10)[0] == 5
                assert struct.unpack_from('<Q', payload, 114 + 119820)[0] == 254
                run(setup + 'STATE-LOAD DATA-BUS @ 254 = ASSERT EMPTY-BUS@ 254 = ASSERT 5 GO DUMP')
                assert dump.read_bytes() == expected, (model, pal, 'new-process continuation')
                run(setup + '3 GO 73 DATA-BUS ! STATE-LOAD DATA-BUS @ 254 = ASSERT 5 GO DUMP')
                assert dump.read_bytes() == expected, (model, pal, 'same-process continuation')
                checks += 2
                # Invalid byte, including a negative signed cell, rejects before mutation.
                for value in (256, (1 << 64) - 1):
                    bad = bytearray(payload)
                    struct.pack_into('<Q', bad, len(bad) - 8, value)
                    state.write_bytes(bad)
                    run(setup + '777 LC ! 73 DATA-BUS ! DUMP')
                    before = dump.read_bytes()
                    run(setup + "777 LC ! 73 DATA-BUS ! ' STATE-LOAD CATCH BAD-STATE = ASSERT DUMP")
                    assert dump.read_bytes() == before, (model, pal, 'invalid byte mutated state')
                    checks += 1
                # Even a matching new identity cannot make old v3 contain a bus latch.
                old = bytearray(payload[:114 + 119820])
                struct.pack_into('<Q', old, 10, 3)
                state.write_bytes(old)
                run(setup + "777 LC ! 73 DATA-BUS ! ' STATE-LOAD CATCH STATE-LEGACY = ASSERT DUMP")
                assert dump.read_bytes() == before, (model, pal, 'forged v3 mutated state')
                checks += 1

        for model in (0, 4, 5, 6, 7, 8):
            setup = f'{model} MODEL-ID ! FALSE PAL? ! MACHINE-START\n'
            run(setup + '20 GO STATE-SAVE')
            old = bytearray(state.read_bytes()[:114 + 119820])
            struct.pack_into('<Q', old, 10, 3)
            state.write_bytes(old)
            run(setup + '73 DATA-BUS ! STATE-LOAD DATA-BUS @ 255 = ASSERT')
            checks += 1
    print(f'{checks} bus state continuation/migration/rejection checks, 0 wrong')


if __name__ == '__main__':
    main()
