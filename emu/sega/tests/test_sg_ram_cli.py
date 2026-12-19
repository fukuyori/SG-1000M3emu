"""Actual SG mapper CLI parsing, with a host-entry trap instead of a window.

PowerShell: python emu/sega/tests/test_sg_ram_cli.py
"""
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
HOST_ENTRY = -4998
BAD_MAPPER, BAD_SETTING, UNKNOWN_MAPPER = -4623, -4614, -4622
MAPPER_ERROR = 'mapper is not valid for this machine or ROM size; use --help'


def main():
    help_run = subprocess.run(['sigma', 'emu/sega/play.fs', '--help'], cwd=ROOT,
                              capture_output=True, text=True, input='', timeout=30)
    assert help_run.returncode == 0, help_run.stderr
    assert 'Usage:' in help_run.stdout
    for token in ('sg-castle', 'sg-taiwan-a', '32 KiB'):
        assert token in help_run.stdout, help_run.stdout
    checks = 0
    with tempfile.TemporaryDirectory(prefix='sg ram cli ') as directory:
        base = Path(directory)
        image = bytes((index ^ (index >> 8) ^ ((index >> 13) * 29)) & 255
                      for index in range(32768))
        # Names intentionally suggest the games: no filename/CRC auto-selection.
        game = base / 'The Castle.sg'
        taiwan = base / 'Kings Valley Taiwan.sg'
        wrong = base / 'short.sg'
        binary = base / 'extension.bin'
        for path in (game, taiwan, binary):
            path.write_bytes(image)
        wrong.write_bytes(image[:-1])
        saves = {}
        for index, path in enumerate((game, taiwan, wrong, binary)):
            contents = b'R' if index % 2 else bytes([193]) * 32768
            save = path.with_suffix('.sav')
            save.write_bytes(contents)
            saves[save] = contents
        source = f''': NO-PLAY-START ;
INCLUDE emu/sega/play.fs
ALSO Z80 ALSO SEGA DEFINITIONS DECIMAL
VARIABLE OPENED VARIABLE RESULT
:NONAME 1 OPENED ! {HOST_ENTRY} THROW ; IS HOST-OPEN
:NONAME ; IS HOST-CLOSE
CHOICES-RESET FALSE PAL? ! S" {game.as_posix()}" LOAD-GAME MACHINE-START
77 CART C! 78 CART-RAM C! 83 WRAM $123 + C! 3412 R.PC !
' COMMAND-PLAY CATCH RESULT !
: REPORT-ERROR RESULT @ {HOST_ENTRY} <> IF ." ERROR " RESULT @ ERROR-TEXT CR THEN ;
REPORT-ERROR
SAVE-STORE
." RESULT " RESULT @ . OPENED @ . MAPPER-KIND @ . KIND @ . MODEL-ID @ .
CART-SIZE @ . CART-RAM C@ . WRAM $123 + C@ . R.PC @ . PAL? @ . CART C@ . CR
DEPTH ." STACK " . CR
." SG-RAM-CLI-DONE" CR BYE
'''
        script = base / 'cli.fs'
        script.write_text(source, encoding='utf-8')
        cases = []
        for name, mapper in (('sg-castle', 9), ('sg-taiwan-a', 10)):
            cases += [
                (['--mapper', name, str(game)], HOST_ENTRY, mapper, False),
                (['--mapper', name, '--sg', str(game)], HOST_ENTRY, mapper, False),
                (['--sg', '--mapper', name, str(game)], HOST_ENTRY, mapper, False),
                (['--mapper', name, '--pal', str(game)], HOST_ENTRY, mapper, True),
                (['--mapper', name, '--sg', str(binary)], HOST_ENTRY, mapper, False),
                (['--sc', '--mapper', name, str(game)], BAD_MAPPER, 0, False),
                (['--mapper', name, '--sms', str(game)], BAD_MAPPER, 0, False),
                (['--model', 'compat', '--mapper', name, str(game)], BAD_MAPPER, 0, False),
                (['--mapper', name, '--model', 'jp-compat', str(game)], BAD_MAPPER, 0, False),
                (['--mapper', name, str(wrong)], BAD_MAPPER, 0, False),
                (['--mapper', name, '--mapper', name, str(game)], BAD_SETTING, 0, False),
                (['--mapper', name, str(game), '--sg'], BAD_SETTING, 0, False),
            ]
        cases += [
            ([str(game)], HOST_ENTRY, 0, False),
            ([str(taiwan)], HOST_ENTRY, 0, False),
            (['--mapper'], BAD_SETTING, 0, False),
            (['--mapper', 'not-a-mapper', str(game)], UNKNOWN_MAPPER, 0, False),
        ]
        for arguments, error, mapper, pal in cases:
            result = subprocess.run(['sigma', str(script), *arguments], cwd=ROOT,
                                    capture_output=True, text=True, input='', timeout=45)
            assert result.returncode == 0 and 'SG-RAM-CLI-DONE' in result.stdout, (
                arguments, result.returncode, result.stdout, result.stderr)
            rows = re.findall(r'^RESULT\s+((?:-?\d+\s*)+)$', result.stdout, re.MULTILINE)
            assert len(rows) == 1, (arguments, result.stdout)
            values = [int(value) for value in rows[0].split()]
            if error == HOST_ENTRY:
                want = [error, 1, mapper, 0, 0, 32768, 0, 0, 0, -1 if pal else 0, image[0]]
            else:
                # Parsing/loading errors must never reach HOST-OPEN or mutate
                # the running baseline. Chosen options are not running state.
                want = [error, 0, 0, 0, 0, 32768, 78, 83, 3412, 0, 77]
            assert values == want, (arguments, values, want, result.stdout)
            assert re.search(r'^STACK 0\s*$', result.stdout, re.MULTILINE), result.stdout
            if error == BAD_MAPPER:
                assert f'ERROR {MAPPER_ERROR}' in result.stdout, result.stdout
            checks += 1
        # Exercise the installed play entry/error path too, without any possible
        # host entry: family rejection must happen before SEGA-PLAY opens a UI.
        actual = subprocess.run(['sigma', 'emu/sega/play.fs', '--mapper', 'sg-castle',
                                 '--sc', str(game)], cwd=ROOT, capture_output=True,
                                text=True, input='', timeout=30)
        assert MAPPER_ERROR in actual.stdout, actual.stdout + actual.stderr
        checks += 1
        for path, contents in saves.items():
            assert path.read_bytes() == contents, path
        for path in (game, taiwan, binary):
            assert path.read_bytes() == image, path
        assert wrong.read_bytes() == image[:-1]
        assert not list(base.glob('*.state')) and not list(base.glob('*.new'))
        print(f'{checks} SG RAM CLI cases, actual help and error text checked, '
              f'{len(saves)} connected saves unchanged, 0 wrong')


if __name__ == '__main__':
    main()
