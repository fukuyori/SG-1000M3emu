"""Generated-only SG 8K RAM loader transactions; invoke with PATH sigma."""
from pathlib import Path
import hashlib
import re
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[3]
BAD_MAPPER, NOT_A_GAME, NOT_ONE_GAME, TOO_LARGE = -4623, -4610, -4612, -4611


def main():
    expected = []
    with tempfile.TemporaryDirectory(prefix='sg ram loader ') as directory:
        base = Path(directory)
        image = bytes((index ^ (index >> 8) ^ ((index >> 13) * 29)) & 255
                      for index in range(32768))
        fixtures = {}

        def raw(name, data):
            path = base / name
            path.write_bytes(data)
            fixtures[name] = path

        def zipped(name, entry, data, method=zipfile.ZIP_DEFLATED):
            path = base / name
            with zipfile.ZipFile(path, 'w', compression=method) as archive:
                archive.writestr(entry, data)
            fixtures[name] = path

        raw('plain.sg', image)
        raw('header.sg', b'\xEE' * 512 + image)
        raw('override.bin', image)
        zipped('compressed.zip', 'inner/game.sg', image)
        zipped('header.zip', 'inner/game.sg', b'\xEE' * 512 + image)
        zipped('stored.zip', 'inner/' + 'n' * 800 + '.sg', image, zipfile.ZIP_STORED)
        raw('wrong-sc.sc', image)
        raw('wrong-sms.sms', image)
        for size in (0, 1, 32767, 32769, 49152, 49153, 65536):
            raw(f'bad-{size}.sg', (image + image)[:size])
            zipped(f'bad-{size}.zip', 'inner/game.sg', (image + image)[:size])
        raw('bad-header.sg', b'\xEE' * 512 + (image + image)[:49152])
        zipped('bad-header.zip', 'inner/game.sg', b'\xEE' * 512 + (image + image)[:49152])
        raw('header-only.sg', b'\xEE' * 512)
        zipped('header-only.zip', 'inner/game.sg', b'\xEE' * 512)
        raw('too-header.sg', b'\xEE' * 512 + image + image)
        zipped('too-header.zip', 'inner/game.sg', b'\xEE' * 512 + image + image)
        zipped('wrong-sc.zip', 'inner/game.sc', image)
        zipped('wrong-sms.zip', 'inner/game.sms', image)
        zipped('none.zip', 'readme.txt', b'no ROM')
        with zipfile.ZipFile(base / 'two.zip', 'w') as archive:
            archive.writestr('one.sg', image)
            archive.writestr('two.sg', image)
        fixtures['two.zip'] = base / 'two.zip'
        hashes = {path: hashlib.sha256(path.read_bytes()).hexdigest()
                  for path in fixtures.values()}
        protected = {}
        # Both valid-size and invalid-size saves are attached to successfully
        # loaded files; an accidental Sega fallback cannot silently pass both.
        for number, path in enumerate(fixtures.values()):
            save = path.with_suffix('.sav')
            if save not in protected:
                data = bytes((index * 7 + 101) & 255 for index in range(32768)) if number % 2 else b'Q'
                save.write_bytes(data)
                protected[save] = data

        source = [
            'INCLUDE emu/sega/sega.fs', 'INCLUDE emu/sega/cartridge.fs',
            'ALSO EXTENSION ALSO Z80 ALSO SEGA DEFINITIONS DECIMAL',
            'CREATE BEFORE-CART CART-LIMIT ALLOT CREATE BEFORE-RAM 32768 ALLOT',
            'CREATE BEFORE-WORK 8192 ALLOT CREATE BEFORE-REGS 4 ALLOT',
            'CREATE BEFORE-BANKS 3 CELLS ALLOT CREATE BEFORE-FILES 2048 ALLOT',
            'VARIABLE BEFORE-SIZE VARIABLE BEFORE-MAPPER VARIABLE BEFORE-LINK',
            'VARIABLE BEFORE-SAVE# VARIABLE BEFORE-STATE# VARIABLE BEFORE-PC',
            ': START-GAME LOAD-GAME MACHINE-START ;',
            ": TRY-LOAD ['] START-GAME CATCH DUP IF >R 2DROP R> THEN ;",
            ': KEEP CART BEFORE-CART CART-LIMIT MOVE CART-RAM BEFORE-RAM 32768 MOVE',
            ' WRAM BEFORE-WORK 8192 MOVE MAPPER BEFORE-REGS 4 MOVE',
            ' BANKS BEFORE-BANKS 3 CELLS MOVE CART-SIZE @ BEFORE-SIZE !',
            ' MAPPER-KIND @ BEFORE-MAPPER ! MAPPER-LINKED @ BEFORE-LINK !',
            ' SAVE-FILE# @ BEFORE-SAVE# ! STATE-FILE# @ BEFORE-STATE# !',
            ' SAVE-FILE BEFORE-FILES 1024 MOVE STATE-FILE BEFORE-FILES 1024 + 1024 MOVE',
            ' R.PC @ BEFORE-PC ! ;',
            ': SAME CART CART-LIMIT BEFORE-CART CART-LIMIT COMPARE 0= .',
            ' CART-RAM 32768 BEFORE-RAM 32768 COMPARE 0= .',
            ' WRAM 8192 BEFORE-WORK 8192 COMPARE 0= .',
            ' MAPPER 4 BEFORE-REGS 4 COMPARE 0= .',
            ' BANKS 3 CELLS BEFORE-BANKS 3 CELLS COMPARE 0= .',
            ' CART-SIZE @ BEFORE-SIZE @ = . MAPPER-KIND @ BEFORE-MAPPER @ = .',
            ' MAPPER-LINKED @ BEFORE-LINK @ = . SAVE-FILE# @ BEFORE-SAVE# @ = .',
            ' STATE-FILE# @ BEFORE-STATE# @ = .',
            ' SAVE-FILE 1024 BEFORE-FILES 1024 COMPARE 0= .',
            ' STATE-FILE 1024 BEFORE-FILES 1024 + 1024 COMPARE 0= .',
            ' R.PC @ BEFORE-PC @ = . KIND @ 0= . MODEL-ID @ 0= . ;',
        ]

        def case(body, want):
            index = len(expected)
            # Separate source lines stay under Sigma's input-line limit.
            source.extend([f': CASE{index} ." CASE {index} "', body,
                           f'CR ; CASE{index}'])
            expected.append(want)

        good = ('plain.sg', 'header.sg', 'compressed.zip', 'header.zip', 'stored.zip')
        bad = [('wrong-sc.sc', BAD_MAPPER), ('wrong-sms.sms', BAD_MAPPER),
               ('wrong-sc.zip', BAD_MAPPER), ('wrong-sms.zip', BAD_MAPPER),
               ('bad-header.sg', BAD_MAPPER), ('bad-header.zip', BAD_MAPPER),
               ('header-only.sg', NOT_A_GAME), ('header-only.zip', NOT_A_GAME),
               ('too-header.sg', TOO_LARGE), ('too-header.zip', TOO_LARGE),
               ('none.zip', NOT_ONE_GAME), ('two.zip', NOT_ONE_GAME)]
        for size in (0, 1, 32767, 32769, 49152, 49153, 65536):
            # The public empty-file error remains NOT-A-GAME; nonempty wrong
            # capacities are BAD-MAPPER, before a running game is changed.
            error = NOT_A_GAME if size == 0 else TOO_LARGE if size > 49152 else BAD_MAPPER
            bad += [(f'bad-{size}.sg', error), (f'bad-{size}.zip', error)]
        for mapper in (9, 10):
            for name in good:
                case(f'CHOICES-RESET {mapper} CHOOSE-MAPPER '
                     f'S" {fixtures[name].as_posix()}" TRY-LOAD . '
                     'KIND @ . MODEL-ID @ . MAPPER-KIND @ . CART-SIZE @ . '
                     'CART-RAM-SIZE @ . SAVE-FILE# @ . CART C@ . CART 32767 + C@ . '
                     '-1 CART-RAM-USED ! -1 RAM-LOADED ! 93 CART-RAM C! SAVE-STORE',
                     [0, 0, 0, mapper, 32768, 8192, 0, image[0], image[-1]])
            case(f'CHOICES-RESET {mapper} CHOOSE-MAPPER 0 CHOOSE-KIND '
                 f'S" {fixtures["override.bin"].as_posix()}" TRY-LOAD . '
                 'KIND @ . MAPPER-KIND @ . SAVE-FILE# @ . SAVE-STORE', [0, 0, mapper, 0])
            source += [f'CHOICES-RESET {mapper} CHOOSE-MAPPER '
                       f'S" {fixtures["plain.sg"].as_posix()}" START-GAME',
                       'CART-RAM 8192 61 FILL WRAM 1024 83 FILL 2345 R.PC ! KEEP']
            for name, error in bad:
                case(f'CHOICES-RESET {mapper} CHOOSE-MAPPER '
                     f'S" {fixtures[name].as_posix()}" TRY-LOAD . SAME SAVE-STORE',
                     [error] + [-1] * 15)
            # Explicit incompatible family is rejected even for a .sg filename.
            for family in (1, 2):
                case(f'CHOICES-RESET {mapper} CHOOSE-MAPPER {family} CHOOSE-KIND '
                     f'S" {fixtures["plain.sg"].as_posix()}" TRY-LOAD . SAME SAVE-STORE',
                     [BAD_MAPPER] + [-1] * 15)
            case(f'CHOICES-RESET 13 CHOOSE-MODEL {mapper} CHOOSE-MAPPER '
                 f'S" {fixtures["plain.sg"].as_posix()}" TRY-LOAD . SAME SAVE-STORE',
                 [BAD_MAPPER] + [-1] * 15)
        # No chosen override: matching file names/content must stay legacy.
        case(f'CHOICES-RESET S" {fixtures["plain.sg"].as_posix()}" TRY-LOAD . '
             'MAPPER-KIND @ . CART-RAM-SIZE @ . SAVE-FILE# @ .', [0, 0, 16384, 0])
        source += ['DEPTH ." STACK " . CR', '." SG-RAM-LOADER-DONE" CR BYE']
        script = base / 'check.fs'
        script.write_text('\n'.join(source) + '\n', encoding='utf-8')
        result = subprocess.run(['sigma', str(script)], cwd=ROOT, capture_output=True,
                                text=True, input='', timeout=120)
        assert result.returncode == 0 and 'SG-RAM-LOADER-DONE' in result.stdout, (
            result.returncode, result.stdout[-4000:], result.stderr[-1000:])
        rows = {}
        for line in result.stdout.splitlines():
            match = re.fullmatch(r'CASE (\d+)\s+((?:-?\d+\s*)+)', line.strip())
            if match:
                index = int(match[1])
                assert index not in rows, index
                rows[index] = [int(value) for value in match[2].split()]
        assert set(rows) == set(range(len(expected))), result.stdout[-4000:]
        for index, want in enumerate(expected):
            assert rows[index] == want, (index, rows[index], want)
        assert re.search(r'^STACK 0\s*$', result.stdout, re.MULTILINE), result.stdout[-1000:]
        for path, contents in protected.items():
            assert path.read_bytes() == contents, f'connected save changed: {path}'
        for path, digest in hashes.items():
            assert hashlib.sha256(path.read_bytes()).hexdigest() == digest, path
        assert not list(base.glob('*.state')) and not list(base.glob('*.new'))
        print(f'{len(expected)} SG RAM loader cases, {sum(map(len, expected))} values, '
              f'{len(protected)} connected saves unchanged, 0 wrong')


if __name__ == '__main__':
    main()
