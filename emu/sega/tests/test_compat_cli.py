"""Public model selection, reset of overrides and early non-destructive PAL rejection."""
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
MODELS = {'jp-compat': (12, 6, 0), 'jp-fm-compat': (13, 6, 1),
          'mark3-compat': (14, 7, 0), 'mark3-fm-compat': (15, 7, 2)}


def main():
    help_run = subprocess.run(['sigma', 'emu/sega/play.fs', '--help'], cwd=ROOT,
                              capture_output=True, text=True, timeout=30)
    assert help_run.returncode == 0, help_run.stderr
    for name in MODELS:
        assert name in help_run.stdout
    with tempfile.TemporaryDirectory(prefix='sega-compat-cli-') as folder:
        path = Path(folder)
        cart = path / 'synthetic.sms'
        cart.write_bytes(bytes([0x76]) * 32768)
        source = [': NO-PLAY-START ;', 'INCLUDE emu/sega/play.fs',
                  'ALSO Z80 ALSO SEGA DEFINITIONS DECIMAL',
                  'VARIABLE CHECKS 0 CHECKS !',
                  ': CHECK 1 CHECKS +! 0= IF -4999 THROW THEN ;',
                  f': LOAD-SYNTHETIC S" {cart.as_posix()}" LOAD-GAME ;',
                  ': START-SYNTHETIC LOAD-SYNTHETIC MACHINE-START ;']
        for name, (model, io, fm) in MODELS.items():
            source += [f'CHOICES-RESET FALSE PAL? ! S" {name}" MODEL-NAME CHOOSE-MODEL',
                       'START-SYNTHETIC', f'MODEL-ID @ {model} = CHECK',
                       f'IO-KIND @ {io} = CHECK', f'FM-KIND @ {fm} = CHECK',
                       'VDP-KIND @ 3 = CHECK BOOT-KIND @ 3 = CHECK',
                       # Reject before cartridge / mapping / CPU mutation.
                       '17 R.PC ! 83 CART C! TRUE PAL? !',
                       "' LOAD-SYNTHETIC CATCH MODEL-UNAVAILABLE = CHECK",
                       'R.PC @ 17 = CHECK CART C@ 83 = CHECK',
                       "' MACHINE-START CATCH MODEL-UNAVAILABLE = CHECK",
                       'R.PC @ 17 = CHECK CART C@ 83 = CHECK',
                       # The next plain game load must not retain the chosen model.
                       'CHOICES-RESET FALSE PAL? ! START-SYNTHETIC',
                       'MODEL-ID @ 0= CHECK FM-KIND @ 0= CHECK']
        for name in ('mark3', 'mark3-fm', 'sms-jp', 'sms-export-early', 'sms-export-late'):
            source += [f': REJECT-{name} S" {name}" MODEL-NAME CHOOSE-MODEL ;',
                       f"' REJECT-{name} CATCH MODEL-UNAVAILABLE = CHECK"]
        source += ['CHECKS @ . ." COMPAT-CLI-DONE" CR BYE']
        script = path / 'cli.fs'
        script.write_text('\n'.join(source), encoding='utf-8')
        result = subprocess.run(['sigma', str(script)], cwd=ROOT, capture_output=True,
                                text=True, timeout=60)
        assert result.returncode == 0 and 'COMPAT-CLI-DONE' in result.stdout, result.stdout + result.stderr
        assert not list(path.glob('*.sav')) and not list(path.glob('*.state'))
        print(result.stdout.strip())


if __name__ == '__main__':
    main()
