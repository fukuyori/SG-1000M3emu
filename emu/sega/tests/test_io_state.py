"""Stage4 state remapping and CPU continuation; generated data only, PATH sigma."""
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]


def main():
    count = 0
    with tempfile.TemporaryDirectory(prefix='sega-io-state-') as folder:
        base = Path(folder)
        state = base / 'generated.state'
        dump = base / 'generated.dump'
        script = base / 'run.fs'
        common = f'''INCLUDE emu/sega/sega.fs
INCLUDE emu/sega/cartridge.fs
INCLUDE emu/sega/state.fs
ALSO EXTENSION ALSO Z80 ALSO SEGA DEFINITIONS DECIMAL
: ASSERT 0= IF -4999 THROW THEN ;
CART-CLEAR CART 49152 ERASE
$F3 CART C! $18 CART 1+ C! $FE CART 2 + C!
2 KIND !
S" {state.as_posix()}" DUP STATE-FILE# ! STATE-FILE SWAP MOVE
: DUMP STATE-AREA PARTS-OUT S" {dump.as_posix()}" W/O BIN CREATE-FILE THROW >R
 STATE-AREA PARTS-SIZE @ R@ WRITE-FILE THROW R> CLOSE-FILE THROW ;
: NO-CART 0 READ DROP ; : NO-RAM $C100 READ DROP ; : NO-PAD $DC IN-NOW DROP ;
: CONTINUE $A8 MEMORY-CONTROL! 0 R.PC ! 0 HALTED ! 3 0 DO FRAME LOOP DUMP ;
'''

        def run(code, cwd=ROOT, prefix=common):
            script.write_text(prefix + code + '\n." IO-STATE-DONE" CR BYE\n', encoding='utf-8')
            r = subprocess.run(['sigma', str(script)], cwd=cwd, capture_output=True,
                               text=True, timeout=45)
            assert r.returncode == 0 and 'IO-STATE-DONE' in r.stdout, r.stdout + r.stderr
            return r.stdout

        for model in (6, 7, 8):
            for mapper in (1, 2, 3):
                for control in (0xA8, 0xE8, 0xB8, 0xAC, 0xF8, 0xFC):
                    setup = f'{model} MODEL-ID ! {mapper} MAPPER-KIND ! FALSE PAL? ! MACHINE-START\n'
                    if model == 8 and control & 4:
                        run(setup + 'DUMP')
                        before = dump.read_bytes()
                        run(setup + f': REJECT {control} MEMORY-CONTROL! ; '
                            "' REJECT CATCH -4626 = ASSERT MEMORY-CONTROL @ $A8 = ASSERT DUMP")
                        assert dump.read_bytes() == before, ('JP rejected write changed state', mapper, control)
                        count += 1
                        # Bypass the runtime setter to create a corrupt v3 fixture.
                        # Loader validation must reject before copying any machine byte.
                        run(setup + f'{control} MEMORY-CONTROL ! STATE-SAVE')
                        run(setup + '777 LC ! DUMP')
                        before = dump.read_bytes()
                        run(setup + "777 LC ! ' STATE-LOAD CATCH BAD-STATE = ASSERT DUMP")
                        assert dump.read_bytes() == before, ('JP invalid saved control changed state', mapper, control)
                        count += 1
                        continue
                    check = f'MEMORY-CONTROL @ {control} = ASSERT BOOT-KIND @ 2 = ASSERT\n'
                    check += ('\' NO-CART CATCH -4625 = ASSERT\n' if control & 64 else '0 READ $F3 = ASSERT\n')
                    check += ('\' NO-RAM CATCH -4625 = ASSERT\n' if control & 16 else '$C100 READ 71 = ASSERT\n')
                    check += ('\' NO-PAD CATCH -4625 = ASSERT\n' if control & 4 else '$DC IN-NOW 255 = ASSERT\n')
                    prepare = (setup + '71 $C100 WRITE 79 CART-RAM C! '
                               f'{control} MEMORY-CONTROL! STATE-SAVE DUMP\n')
                    run(prepare)
                    expected = dump.read_bytes()
                    run(setup + 'STATE-LOAD\n' + check + 'DUMP')
                    assert dump.read_bytes() == expected, (model, mapper, control, 'new process')
                    run(prepare + '$A8 MEMORY-CONTROL! 92 $C100 WRITE 93 CART-RAM C! '
                        'STATE-LOAD\n' + check + 'DUMP')
                    assert dump.read_bytes() == expected, (model, mapper, control, 'same process')
                    run(prepare + 'CONTINUE')
                    continuation = dump.read_bytes()
                    run(setup + 'STATE-LOAD CONTINUE')
                    assert dump.read_bytes() == continuation, (model, mapper, control, 'continuation')
                    count += 3
        # Actual pre-stage4 v3 fixtures, not newly synthesized old headers.
        old = base / 'stage3'
        files = ['emu/6502/bus.fs', 'emu/z80/cpu.fs', 'emu/z80/z80.fs',
                 'emu/sega/sega.fs', 'emu/sega/tms9918.fs', 'emu/sega/mode4.fs',
                 'emu/sega/psg.fs', 'emu/sega/profiles.fs',
                 'emu/sega/cartridge.fs', 'emu/sega/state.fs']
        for name in files:
            path = old / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(subprocess.check_output(['git', 'show', f'cb4e47a:{name}'], cwd=ROOT))
        old_common = common.split(': CONTINUE')[0]
        for model in (0, 4, 5):
            for pal in (False, True):
                setup = (f'{model} MODEL-ID ! 1 MAPPER-KIND ! '
                         f'{-int(pal)} PAL? ! MACHINE-START\n')
                if model == 5:
                    setup += '6 VDP-REGS C! 80 VDP-REGS 1+ C!\n'
                setup += '133 $7F OUT-NOW 2 $7F OUT-NOW 146 $7F OUT-NOW\n'
                frames = '''VARIABLE PCM-HASH
: GO $CBF29CE484222325 PCM-HASH ! 0 ?DO FRAME
 SAMPLES SAMPLE# @ 2* BOUNDS ?DO PCM-HASH @ I C@ XOR $100000001B3 * PCM-HASH ! LOOP LOOP ;
: TRACE ." PCM " PCM-HASH @ . CR ;
'''
                expected_pcm = run(setup + frames + '3 GO STATE-SAVE 8 GO DUMP TRACE', old, old_common)
                expected = dump.read_bytes()
                new_pcm = run(setup + frames + 'STATE-LOAD 8 GO DUMP TRACE')
                assert dump.read_bytes() == expected, (model, pal, 'actual stage3 new process')
                assert [s for s in new_pcm.splitlines() if s.startswith('PCM ')] == [s for s in expected_pcm.splitlines() if s.startswith('PCM ')]
                same_pcm = run(setup + frames + '2 GO STATE-LOAD 8 GO DUMP TRACE')
                assert dump.read_bytes() == expected, (model, pal, 'actual stage3 same process')
                assert [s for s in same_pcm.splitlines() if s.startswith('PCM ')] == [s for s in expected_pcm.splitlines() if s.startswith('PCM ')]
                count += 2
    print(f'{count} I/O state remap/continuation checks including 12 actual stage3-v3 checks, 0 wrong')


if __name__ == '__main__':
    main()
