"""Exercise the actual try/press PPM writers at every supported display height.

Uses PATH sigma; generated pixels only. NO-SEGA-TEST-START loads each helper
without its command-line runner, as NO-PLAY-START does for play.fs.
"""
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]


def main():
    checks = 0
    with tempfile.TemporaryDirectory(prefix='sms-output-') as temporary:
        folder = Path(temporary)
        for helper in ('try', 'press'):
            script = folder / 'output.fs'
            statements = [': NO-SEGA-TEST-START ;',
                          f'INCLUDE emu/sega/tests/{helper}.fs',
                          'ALSO Z80 ALSO SEGA DEFINITIONS DECIMAL',
                          'CART-CLEAR 2 KIND ! 5 MODEL-ID ! TRUE PAL? ! MACHINE-START',
                          ': FILL-PIXELS MAX-PICTURE-BYTES 0 DO I 64 MOD PIXELS I + C! LOOP ;',
                          'FILL-PIXELS']
            for height in (192, 224, 240, 192):
                destination = folder / f'{helper}-{height}.ppm'
                statements.append(f'{height} DISPLAY-LINES ! S" {destination.as_posix()}" PPM-WRITE')
            statements += [': STACK-CHECK DEPTH IF -4999 THROW THEN ; STACK-CHECK',
                           '." OUTPUT-DONE" CR BYE']
            script.write_text('\n'.join(statements) + '\n', encoding='utf-8')
            result = subprocess.run(['sigma', str(script)], cwd=ROOT, capture_output=True,
                                    text=True, timeout=45)
            assert result.returncode == 0 and 'OUTPUT-DONE' in result.stdout, result.stdout + result.stderr
            for height in (192, 224, 240):
                data = (folder / f'{helper}-{height}.ppm').read_bytes()
                header = f'P6\n256 {height}\n255\n'.encode('ascii')
                assert data.startswith(header), (helper, height, data[:40])
                expected = bytes(component for pixel in range(256 * height)
                                 for component in (((pixel % 64) & 3) * 85,
                                                   ((pixel % 64) >> 2 & 3) * 85,
                                                   ((pixel % 64) >> 4 & 3) * 85))
                assert data[len(header):] == expected, (helper, height, len(data))
                checks += 1
    print(f'{checks} PPM header/pixel/length scenarios, 0 failures')


if __name__ == '__main__':
    main()
