"""Synthetic v3 height round trips and frozen v2 mapper migration. Uses PATH sigma."""
import subprocess
import struct
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

def main():
    checks = 0
    with tempfile.TemporaryDirectory() as temporary:
        base = Path(temporary)
        state = (base / 'height.state').as_posix()
        script = base / 'check.fs'
        common = f'''INCLUDE emu/sega/sega.fs
INCLUDE emu/sega/cartridge.fs
INCLUDE emu/sega/state.fs
ALSO EXTENSION ALSO Z80 ALSO SEGA DEFINITIONS DECIMAL
: ASSERT 0= IF -4999 THROW THEN ;
CART-CLEAR 2 KIND !
S" {state}" DUP STATE-FILE# ! STATE-FILE SWAP MOVE
: OLD-OUT ( buffer -- ) V1-PARTS# @ 0 ?DO
 DUP V1-PARTS I 2* CELLS + 2@ >R SWAP R@ MOVE R> + LOOP DROP ;
: OLD-SAVE STATE-AREA DUP HEADER! MAGIC-SIZE + 2 SWAP !
 STATE-AREA HEADER-SIZE + OLD-OUT
 STATE-NAME W/O BIN CREATE-FILE THROW >R
 STATE-AREA V2-STATE-SIZE R@ WRITE-FILE THROW R> CLOSE-FILE THROW ;
'''
        def run(code):
            script.write_text(common + code + '\n." HEIGHT-OK" CR BYE\n')
            result = subprocess.run(['sigma', str(script)], cwd=ROOT,
                                    capture_output=True, text=True, timeout=45)
            assert result.returncode == 0 and 'HEIGHT-OK' in result.stdout, result.stdout + result.stderr
            return result.stdout
        for pal, height in ((False,192),(False,224),(True,192),(True,224),(True,240)):
            run(f'''5 MODEL-ID ! {int(pal) * -1} PAL? ! MACHINE-START
{height} DISPLAY-LINES ! DISPLAY-TIMES
12345 F-AT ! 99 LC ! 37 NEXT-LINE !
PIXELS MAX-PICTURE-BYTES 53 FILL STATE-SAVE
192 DISPLAY-LINES ! PIXELS MAX-PICTURE-BYTES ERASE
STATE-LOAD DISPLAY-LINES @ {height} = ASSERT
F-AT @ 12345 = ASSERT LC @ 99 = ASSERT NEXT-LINE @ 37 = ASSERT
PIXELS MAX-PICTURE-BYTES 1- + C@ 53 = ASSERT
VDP-KIND @ 2 = ASSERT BOOT-KIND @ 1 = ASSERT
''')
            run(f'''5 MODEL-ID ! {int(pal) * -1} PAL? ! MACHINE-START
STATE-LOAD DISPLAY-LINES @ {height} = ASSERT
F-AT @ 12345 = ASSERT LC @ 99 = ASSERT NEXT-LINE @ 37 = ASSERT
PIXELS MAX-PICTURE-BYTES 1- + C@ 53 = ASSERT
''')
            checks += 2
        for mapper in (1,2,3):
            run(f'''0 MODEL-ID ! {mapper} MAPPER-KIND ! MACHINE-START
12345 F-AT ! 99 LC ! 37 NEXT-LINE ! 81 CART-RAM C!
OLD-SAVE PIXELS MAX-PICTURE-BYTES 77 FILL
STATE-LOAD DISPLAY-LINES @ 192 = ASSERT
F-AT @ 12345 = ASSERT LC @ 99 = ASSERT NEXT-LINE @ 37 = ASSERT
PIXELS 49152 + C@ 0= ASSERT CART-RAM C@ 81 = ASSERT
''')
            checks += 1
        # Registers request the next height while the saved picture still has 192 rows.
        continuation = '''
FRAME DISPLAY-LINES @ 224 = ASSERT
: SUM-PARTS STATE-AREA PARTS-OUT $CBF29CE484222325
 STATE-AREA PARTS-SIZE @ BOUNDS ?DO I C@ XOR $100000001B3 * LOOP ;
SUM-PARTS . CR
'''
        setup = '''
5 MODEL-ID ! TRUE PAL? ! CART CART-SIZE @ ERASE MACHINE-START
6 VDP-REGS C! 80 VDP-REGS 1+ C!
192 DISPLAY-LINES ! STATE-SAVE
'''
        expected = run(setup + continuation)
        restored = run('5 MODEL-ID ! TRUE PAL? ! CART CART-SIZE @ ERASE MACHINE-START STATE-LOAD\n' + continuation)
        assert expected == restored, 'pending-height new-process continuation differs'
        same = run(setup + 'FRAME STATE-LOAD\n' + continuation)
        assert expected == same, 'pending-height same-process continuation differs'
        checks += 2
        for invalid in (0,191,193,240,241):
            run(f'''5 MODEL-ID ! FALSE PAL? ! MACHINE-START
{invalid} DISPLAY-LINES ! STATE-SAVE
192 DISPLAY-LINES ! 777 F-AT ! 29 LC ! 63 PIXELS C!
' STATE-LOAD CATCH BAD-STATE = ASSERT
DISPLAY-LINES @ 192 = ASSERT F-AT @ 777 = ASSERT
LC @ 29 = ASSERT PIXELS C@ 63 = ASSERT
''')
            checks += 1
        # A matching forged identity cannot make a short v2 body a late-VDP state.
        run('0 MODEL-ID ! 1 MAPPER-KIND ! MACHINE-START OLD-SAVE')
        old_v2 = Path(state).read_bytes()
        forged_v2 = bytearray(old_v2)
        for index, value in ((6, 5), (8, 2), (12, 1)):
            struct.pack_into('<Q', forged_v2, 10 + index * 8, value)
        old_v1 = bytearray(old_v2[:58] + old_v2[114:])
        struct.pack_into('<Q', old_v1, 10, 1)
        for payload in (old_v2, forged_v2, old_v1):
            Path(state).write_bytes(payload)
            run('''5 MODEL-ID ! TRUE PAL? ! MACHINE-START
777 F-AT ! 29 LC ! 63 PIXELS C!
' STATE-LOAD CATCH STATE-LEGACY = ASSERT
DISPLAY-LINES @ 192 = ASSERT F-AT @ 777 = ASSERT
LC @ 29 = ASSERT PIXELS C@ 63 = ASSERT
''')
            checks += 1
    print(f'{checks} height/migration scenarios, 0 failures')

if __name__ == '__main__':
    main()
