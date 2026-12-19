"""Generated-only 2 MiB loader boundaries; PATH sigma, no original ROM/save files.

PowerShell: python emu/sega/tests/test_multicart_loader.py
"""
from pathlib import Path
import hashlib
import re
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[3]
LIMIT = 2 * 1024 * 1024
NOT_A_GAME, TOO_LARGE, NOT_ONE_GAME, BAD_MAPPER = -4610, -4611, -4612, -4623


def main():
    expected = []
    with tempfile.TemporaryDirectory(prefix='sms multicart loader ') as directory:
        base = Path(directory)
        # Exact 8K page numbers distinguish every page, including page FF.
        full = b''.join(bytes([page]) * 8192 for page in range(256))
        fixtures = {}
        protected = {}

        def raw(name, contents):
            path = base / name
            path.write_bytes(contents)
            fixtures[name] = path
            return path

        def zipped(name, entry, contents, compression=zipfile.ZIP_DEFLATED):
            path = base / name
            with zipfile.ZipFile(path, 'w', compression=compression) as archive:
                archive.writestr(entry, contents)
            fixtures[name] = path
            return path

        raw('max.sms', full)
        raw('header.sms', b'\xEE' * 512 + full)
        raw('one.sms', b'\x37')
        raw('partial.sms', full[:8193])
        raw('override.bin', full[:16384])
        zipped('max-deflate.zip', 'inside/game.sms', full)
        zipped('max-header.zip', 'inside/game.sms', b'\xEE' * 512 + full)
        # Container size exceeds entry limit through ZIP overhead, while its sole
        # uncompressed ROM entry is exactly LIMIT. Do not cap compressed input.
        stored = zipped('max-stored.zip', 'long/' + 'x' * 800 + '.sms', full,
                        zipfile.ZIP_STORED)
        assert stored.stat().st_size > LIMIT + 512
        raw('over.sms', full + b'\x77' * 16384)
        raw('one-over.sms', full + b'\x77')
        raw('over-header.sms', b'\xEE' * 512 + full + b'\x77' * 16384)
        zipped('over-entry.zip', 'inside/game.sms', full + b'\x77' * 513)
        zipped('over-header.zip', 'inside/game.sms', b'\xEE' * 512 + full + b'\x77' * 16384)
        raw('empty.sms', b'')
        raw('wrong.sg', b'\x11' * 16384)
        raw('wrong.sc', b'\x22' * 16384)
        raw('wrong.txt', b'\x33' * 16384)
        with zipfile.ZipFile(base / 'two.zip', 'w') as archive:
            archive.writestr('one.sms', b'1')
            archive.writestr('two.sms', b'2')
        fixtures['two.zip'] = base / 'two.zip'
        zipped('none.zip', 'readme.txt', b'no game')

        # Connect each generated save path to LOAD-GAME. Invalid save lengths
        # deliberately prove these mapper kinds neither read nor rewrite .sav.
        for path in fixtures.values():
            save = path.with_suffix('.sav')
            data = b'protected generated save: ' + path.name.encode('ascii')
            save.write_bytes(data)
            protected[save] = data
        original_hashes = {path: hashlib.sha256(path.read_bytes()).hexdigest()
                           for path in fixtures.values()}

        source = [
            'INCLUDE emu/sega/sega.fs',
            'INCLUDE emu/sega/cartridge.fs',
            'ALSO EXTENSION ALSO Z80 ALSO SEGA DEFINITIONS DECIMAL',
            'CREATE BEFORE-CART 2097152 ALLOT CREATE BEFORE-REGS 4 ALLOT',
            'CREATE BEFORE-BANKS 3 CELLS ALLOT CREATE BEFORE-SAVE 1024 ALLOT',
            'CREATE BEFORE-STATE 1024 ALLOT',
            'VARIABLE BEFORE-SIZE VARIABLE BEFORE-KIND VARIABLE BEFORE-MAPPER',
            'VARIABLE BEFORE-LINK VARIABLE BEFORE-SAVE# VARIABLE BEFORE-STATE#',
            ': START-GAME LOAD-GAME MACHINE-START ;',
            ": TRY-LOAD ['] START-GAME CATCH DUP IF >R 2DROP R> THEN ;",
            ': KEEP CART BEFORE-CART 2097152 MOVE MAPPER BEFORE-REGS 4 MOVE',
            ' BANKS BEFORE-BANKS 3 CELLS MOVE CART-SIZE @ BEFORE-SIZE !',
            ' KIND @ BEFORE-KIND ! MAPPER-KIND @ BEFORE-MAPPER !',
            ' MAPPER-LINKED @ BEFORE-LINK ! SAVE-FILE# @ BEFORE-SAVE# !',
            ' STATE-FILE# @ BEFORE-STATE# ! SAVE-FILE BEFORE-SAVE 1024 MOVE',
            ' STATE-FILE BEFORE-STATE 1024 MOVE 83 WRAM $123 + C! ;',
            ': UNCHANGED CART 2097152 BEFORE-CART 2097152 COMPARE 0= .',
            ' MAPPER 4 BEFORE-REGS 4 COMPARE 0= .',
            ' BANKS 3 CELLS BEFORE-BANKS 3 CELLS COMPARE 0= .',
            ' CART-SIZE @ BEFORE-SIZE @ = . KIND @ BEFORE-KIND @ = .',
            ' MAPPER-KIND @ BEFORE-MAPPER @ = . MAPPER-LINKED @ BEFORE-LINK @ = .',
            ' SAVE-FILE# @ BEFORE-SAVE# @ = . STATE-FILE# @ BEFORE-STATE# @ = .',
            ' SAVE-FILE 1024 BEFORE-SAVE 1024 COMPARE 0= .',
            ' STATE-FILE 1024 BEFORE-STATE 1024 COMPARE 0= . WRAM $123 + C@ 83 = . ;',
        ]

        def case(body, want):
            index = len(expected)
            source.append(f': CASE{index} ." CASE {index} " {body} CR ; CASE{index}')
            expected.append(want)

        accepted = [
            ('max.sms', LIMIT, 0, 255), ('header.sms', LIMIT, 0, 255),
            ('max-deflate.zip', LIMIT, 0, 255), ('max-header.zip', LIMIT, 0, 255),
            ('max-stored.zip', LIMIT, 0, 255), ('one.sms', 1, 0x37, 0x37),
            ('partial.sms', 8193, 0, 1),
        ]
        rejected = [
            ('over.sms', TOO_LARGE), ('one-over.sms', TOO_LARGE),
            ('over-header.sms', TOO_LARGE), ('over-entry.zip', TOO_LARGE),
            ('over-header.zip', TOO_LARGE), ('empty.sms', NOT_A_GAME),
            ('wrong.sg', BAD_MAPPER), ('wrong.sc', BAD_MAPPER),
            ('wrong.txt', NOT_A_GAME), ('two.zip', NOT_ONE_GAME),
            ('none.zip', NOT_ONE_GAME),
        ]
        for mapper in (5, 6, 7, 8):
            for name, size, first, last in accepted:
                path = fixtures[name].as_posix()
                padding = 255  # Last allocated byte beyond small ROM; FF also page FF.
                body = (f'CHOICES-RESET {mapper} CHOOSE-MAPPER S" {path}" TRY-LOAD . '
                        'KIND @ . CART-SIZE @ . MAPPER-KIND @ . CART-RAM-SIZE @ . '
                        'CART C@ . CART CART-SIZE @ + 1- C@ . '
                        'CART CART-LIMIT 1- + C@ . SAVE-FILE# @ . SAVE-STORE')
                case(body, [0, 2, size, mapper, 0, first, last, padding, 0])
            case(f'CHOICES-RESET {mapper} CHOOSE-MAPPER 2 CHOOSE-KIND '
                 f'S" {fixtures["override.bin"].as_posix()}" TRY-LOAD . '
                 'KIND @ . CART-SIZE @ . MAPPER-KIND @ . SAVE-FILE# @ . SAVE-STORE',
                 [0, 2, 16384, mapper, 0])
            # Establish an actually loaded, mutated running machine before each
            # failed transaction. Compare full CART, not a sparse fingerprint.
            source.append(f'CHOICES-RESET {mapper} CHOOSE-MAPPER '
                          f'S" {fixtures["max.sms"].as_posix()}" START-GAME')
            source.append('17 0 WRITE 29 $2000 WRITE KEEP')
            for name, error in rejected:
                case(f'CHOICES-RESET {mapper} CHOOSE-MAPPER '
                     f'S" {fixtures[name].as_posix()}" TRY-LOAD . UNCHANGED SAVE-STORE',
                     [error] + [-1] * 12)
        source += ['DEPTH ." STACK " . CR', '." MULTICART-LOADER-DONE" CR BYE']
        script = base / 'run.fs'
        script.write_text('\n'.join(source) + '\n', encoding='utf-8')
        result = subprocess.run(['sigma', str(script)], cwd=ROOT, capture_output=True,
                                text=True, timeout=120)
        assert result.returncode == 0 and 'MULTICART-LOADER-DONE' in result.stdout, (
            result.returncode, result.stdout[-3000:], result.stderr[-1000:])
        rows = {}
        for line in result.stdout.splitlines():
            match = re.fullmatch(r'CASE (\d+)\s+((?:-?\d+\s*)+)', line.strip())
            if match:
                index = int(match[1])
                assert index not in rows, f'duplicate case {index}'
                rows[index] = [int(value) for value in match[2].split()]
        assert set(rows) == set(range(len(expected))), result.stdout
        for index, want in enumerate(expected):
            assert rows[index] == want, (index, rows[index], want)
        assert re.search(r'^STACK 0\s*$', result.stdout, re.MULTILINE), result.stdout[-1000:]
        for path, contents in protected.items():
            assert path.read_bytes() == contents, f'generated save changed: {path}'
        for path, digest in original_hashes.items():
            assert hashlib.sha256(path.read_bytes()).hexdigest() == digest, path
        assert not list(base.glob('*.new')), 'unexpected save replacement'
        assert not list(base.glob('*.state')), 'unexpected state write'
        print(f'{len(expected)} loader/transaction cases, {len(protected)} protected saves, '
              f'{sum(map(len, expected))} values, 0 wrong')


if __name__ == '__main__':
    main()
