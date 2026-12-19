"""Explicit MSX override, no battery-file access, default reset and pre-mutation SG/SC rejection."""
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]


def main():
    help_run = subprocess.run(['sigma', 'emu/sega/play.fs', '--help'], cwd=ROOT,
                              capture_output=True, text=True, timeout=30)
    assert help_run.returncode == 0 and 'msx (4 x 8 KiB)' in help_run.stdout
    with tempfile.TemporaryDirectory(prefix='sega-msx-cli-') as folder:
        path = Path(folder)
        cart = path / 'fixture.sms'
        plain = path / 'plain.sms'
        image = b''.join(bytes([n]) * 8192 for n in range(16))
        cart.write_bytes(bytes(512) + image)
        plain.write_bytes(image)
        save = cart.with_suffix('.sav')
        save.write_bytes(b'preserve-this-existing-save')
        source = f''': NO-PLAY-START ;
INCLUDE emu/sega/play.fs
ALSO Z80 ALSO SEGA DEFINITIONS DECIMAL
VARIABLE CHECKS 0 CHECKS !
: CHECK 1 CHECKS +! 0= IF -4999 THROW THEN ;
: LOAD-FIXTURE S" {cart.as_posix()}" LOAD-GAME ;
: LOAD-PLAIN S" {plain.as_posix()}" LOAD-GAME ;
CHOICES-RESET FALSE PAL? ! S" msx" MAPPER-NAME DUP 4 = CHECK CHOOSE-MAPPER
LOAD-FIXTURE MACHINE-START
MAPPER-KIND @ 4 = CHECK CART-RAM-SIZE @ 0= CHECK CART-SIZE @ 131072 = CHECK
SAVE-FILE# @ 0= CHECK 0 READ 0= CHECK $2000 READ 1 = CHECK $4000 READ 0= CHECK
31 0 WRITE $8000 READ 15 = CHECK
-1 CART-RAM-USED ! -1 RAM-LOADED ! 77 CART-RAM C! SAVE-STORE
CHOICES-RESET LOAD-PLAIN MACHINE-START MAPPER-KIND @ 1 = CHECK MODEL-ID @ 0= CHECK
: EXPECT-REJECT
 ['] LOAD-PLAIN CATCH BAD-MAPPER = CHECK MAPPER-KIND @ 1 = CHECK 0 READ 0= CHECK ;
S" msx" MAPPER-NAME CHOOSE-MAPPER 0 CHOOSE-KIND EXPECT-REJECT
1 CHOOSE-KIND EXPECT-REJECT
CHOICES-RESET FALSE PAL? ! 13 CHOOSE-MODEL 4 CHOOSE-MAPPER LOAD-PLAIN MACHINE-START
MODEL-ID @ 13 = CHECK FM-KIND @ 1 = CHECK MAPPER-KIND @ 4 = CHECK
CHECKS @ . ." MSX-CLI-DONE" CR BYE
'''
        script = path / 'cli.fs'
        script.write_text(source, encoding='utf-8')
        result = subprocess.run(['sigma', str(script)], cwd=ROOT, capture_output=True,
                                text=True, timeout=60)
        assert result.returncode == 0 and 'MSX-CLI-DONE' in result.stdout, result.stdout + result.stderr
        assert save.read_bytes() == b'preserve-this-existing-save'
        assert cart.read_bytes() == bytes(512) + image
        assert not list(path.glob('*.state'))
        print(result.stdout.strip())


if __name__ == '__main__':
    main()
