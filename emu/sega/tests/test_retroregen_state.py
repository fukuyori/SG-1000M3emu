"""Optional RetroRegen 0.1.11 integration test; supply the original ZIP yourself.

python emu/sega/tests/test_retroregen_state.py PATH/TO/RetroRegen-SMS-Test-latest.zip

The unmodified ROM briefly selects 224 lines with display disabled to identify
the VDP. Save during that interval, then compare each frame's whole saved body
and PCM after normal continuation, same-process load, and new-process load.
This does not validate a visible 224-line game scene. Uses PATH sigma.
No ROM is extracted or copied; state and traces are in a temporary directory.
"""
import argparse
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('zip', type=Path, help='original RetroRegen 0.1.11 ZIP')
    game = parser.parse_args().zip.resolve(strict=True)
    protected = {path: path.read_bytes() for path in
                 (game.with_suffix('.sav'), game.with_suffix('.state')) if path.exists()}
    previously_absent = [path for path in (game.with_suffix('.sav'), game.with_suffix('.state'))
                         if not path.exists()]
    checks = 0
    with tempfile.TemporaryDirectory(prefix='sms-retroregen-') as temporary:
        folder = Path(temporary)
        script = folder / 'check.fs'
        state = folder / 'saved.state'
        dump = folder / 'trace.bin'
        common = f''': NO-PLAY-START ;
INCLUDE emu/sega/play.fs
ALSO EXTENSION ALSO Z80 ALSO SEGA DEFINITIONS DECIMAL
: ASSERT 0= IF -4999 THROW THEN ;
: GO 0 ?DO FRAME LOOP ;
: RECORD ( file -- ) >R STATE-AREA PARTS-OUT
 STATE-AREA PARTS-SIZE @ R@ WRITE-FILE THROW
 SAMPLES SAMPLE# @ 2* R> WRITE-FILE THROW ;
: TRACE S" {dump.as_posix()}" W/O BIN CREATE-FILE THROW >R
 20 0 DO FRAME R@ RECORD LOOP R> CLOSE-FILE THROW ;
: CAPTURE
 255 PAD-A ! 300 GO 239 PAD-A !
 12 0 DO FRAME DISPLAY-LINES @ 224 = IF
   REQUESTED-LINES 224 = ASSERT 1 R@V 64 AND 0= ASSERT
   STATE-SAVE UNLOOP EXIT
 THEN LOOP -4998 THROW ;
CHOICES-RESET S" {game.as_posix()}" LOAD-GAME
5 MODEL-ID !
S" {state.as_posix()}" DUP STATE-FILE# ! STATE-FILE SWAP MOVE
'''

        def run(pal, code):
            script.write_text(common + f'{-int(pal)} PAL? ! MACHINE-START\n' + code +
                              '\nDEPTH 0= ASSERT ." RETRO-STATE-DONE" CR BYE\n', encoding='utf-8')
            result = subprocess.run(['sigma', str(script)], cwd=ROOT, capture_output=True,
                                    text=True, timeout=90)
            assert result.returncode == 0 and 'RETRO-STATE-DONE' in result.stdout, (
                result.returncode, result.stdout, result.stderr)
            trace = dump.read_bytes()
            assert len(trace) > 20 * 61440, 'missing frame traces'
            return trace

        for pal in (False, True):
            expected = run(pal, 'CAPTURE TRACE')
            assert expected == run(pal, 'CAPTURE 7 GO STATE-LOAD TRACE'), 'same-process continuation'
            checks += 1
            assert expected == run(pal, 'STATE-LOAD TRACE'), 'new-process continuation'
            checks += 1
    assert all(path.read_bytes() == content for path, content in protected.items()), 'sidecar changed'
    assert all(not path.exists() for path in previously_absent), 'sidecar created beside original ZIP'
    print(f'{checks} RetroRegen 224-line state continuations, 20 frame bodies/PCM each, 0 wrong')


if __name__ == '__main__':
    main()
