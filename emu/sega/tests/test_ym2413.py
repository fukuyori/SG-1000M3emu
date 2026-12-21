"""Compare native YM2413 steps/state with pinned C plus one output-bank correction.

PowerShell: python emu/sega/tests/test_ym2413.py [--reference DIR]
Reference sources stay private; no reference ROM or game data is used.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parents[3]
REV = 'cfcf0386c8bc1eba283cd032c5e27e75ee10d94d'
BLOBS = {'emu2413.c': 'aee07f57fa0a22031d3cd86d68a9f82ef1e7e02f',
         'emu2413.h': 'a8e93679665f3eccec53309b58834e93df36c62f',
         'LICENSE': 'df4ae1cbb9b0d0e4ccec521bc1775e52465414c1'}
GLOBALS = ['YM-ADDRESS', 'YM-TEST', 'YM-KEYS', 'YM-RHYTHM', 'YM-EG-COUNTER',
           'YM-PM-PHASE', 'YM-AM-PHASE', 'YM-LFO-AM', 'YM-NOISE',
           'YM-SHORT-NOISE', 'YM-MASK', 'YM-OUTPUT']
TABLES = [('YM-EXP', 256), ('YM-FULLSIN', 1024), ('YM-HALFSIN', 1024),
          ('YM-PM-TABLE', 64), ('YM-AM-TABLE', 210), ('YM-EG-STEPS', 32),
          ('YM-ML-TABLE', 16), ('YM-TLL-TABLE', 512), ('YM-RKS-TABLE', 32),
          ('YM-DEFAULT-DUMP', 152)]


def reference_sources(folder):
    folder.mkdir(parents=True, exist_ok=True)
    for name, expected in BLOBS.items():
        path = folder / name
        if not path.exists():
            url = f'https://raw.githubusercontent.com/digital-sound-antiques/emu2413/{REV}/{name}'
            with urllib.request.urlopen(url, timeout=40) as response:
                path.write_bytes(response.read())
        data = path.read_bytes()
        blob = hashlib.sha1(f'blob {len(data)}\0'.encode() + data).hexdigest()
        assert blob == expected, f'{path}: reference Git blob {blob} != {expected}'


def build_references(folder, output):
    executables = []
    metadata = []
    for compiler in ('clang', 'gcc'):
        tool = shutil.which(compiler)
        if not tool:
            continue
        binary = output / f'ym-reference-{compiler}.exe'
        math_library = [] if compiler == 'clang' and sys.platform == 'win32' else ['-lm']
        command = [tool, '-std=c99', '-O2', '-fwrapv', '-D_CRT_SECURE_NO_WARNINGS', '-I', str(folder),
                   str(ROOT / 'emu/sega/tests/ym2413-reference.c'), *math_library, '-o', str(binary)]
        result = subprocess.run(command, capture_output=True, text=True, timeout=90)
        if result.returncode:
            print(f'{compiler} build unavailable: {result.stderr[-1000:]}')
            continue
        executables.append((compiler, binary))
        version = subprocess.run([tool, '--version'], capture_output=True, text=True, timeout=15)
        metadata.append({'name': compiler, 'path': str(Path(tool).resolve()),
                         'version': version.stdout.strip(),
                         'flags': ['-std=c99', '-O2', '-fwrapv', '-D_CRT_SECURE_NO_WARNINGS',
                                   *math_library]})
    assert executables, 'Install a C compiler (clang or gcc) to build the private reference adapter'
    return executables, metadata


def sigma_identity():
    path = shutil.which('sigma')
    assert path, 'sigma not found on PATH'
    result = subprocess.run(['sigma', '--version'], capture_output=True, text=True, timeout=15)
    assert result.returncode == 0, result.stdout + result.stderr
    return {'path': str(Path(path).resolve()), 'version': result.stdout.strip(),
            'sha256': hashlib.sha256(Path(path).read_bytes()).hexdigest()}


PRELUDE = '''INCLUDE emu/sega/ym2413.fs
ALSO YM2413 DEFINITIONS DECIMAL
CREATE BEFORE /YM-STATE ALLOT
: SNAPSHOT ." STATE "
''' + ' '.join(f'{name} @ .' for name in GLOBALS) + '''
64 0 DO YM-REGS I + C@ . LOOP
9 0 DO YM-PATCH-NUM I CELLS + @ . LOOP
14 0 DO YM-CHOUT I CELLS + @ . LOOP
18 23 * 0 DO YM-SLOTS I CELLS + @ . LOOP
38 13 * 0 DO YM-PATCHES I CELLS + @ . LOOP CR ;
: STEPS ." PCM " 0 ?DO YM-STEP . LOOP CR ;
: HASH-STEPS $CBF29CE484222325 SWAP 0 ?DO YM-STEP $FFFF AND
 DUP 255 AND ROT XOR $100000001B3 * SWAP 8 RSHIFT XOR $100000001B3 * LOOP
 ." HASH " . CR ;
: PRINT-TABLE ." TABLE " 0 ?DO DUP I CELLS + @ . LOOP DROP CR ;
: PRINT-BYTES ." TABLE " 0 ?DO DUP I + C@ . LOOP DROP CR ;
: SAVE-IMAGE W/O BIN CREATE-FILE THROW >R
 YM-STATE /YM-STATE R@ WRITE-FILE THROW R> CLOSE-FILE THROW ;
: LOAD-IMAGE R/O BIN OPEN-FILE THROW >R
 YM-STATE /YM-STATE R@ READ-FILE THROW /YM-STATE <> IF -4998 THROW THEN
 R> CLOSE-FILE THROW ;
: CHECK 0= IF -4999 THROW THEN ;
65535 S16 -1 = CHECK 32768 S16 -32768 = CHECK
4294967295 S32 -1 = CHECK -1 U32 4294967295 = CHECK
-1 1 YM-ARSHIFT -1 = CHECK -3 1 YM-ARSHIFT -2 = CHECK
-2147483648 31 YM-ARSHIFT -1 = CHECK
'''

# Independent signed-shift oracle, including shift zero and the cell sign boundary.
SHIFT_VALUES = [-(1 << 63), -(1 << 31), -32769, -3, -1, 0, 1, 32768,
                (1 << 31) - 1, (1 << 63) - 1]
PRELUDE += '\n'.join(f'{value} {shift} YM-ARSHIFT {value >> shift} = CHECK'
                     for value in SHIFT_VALUES for shift in range(64)) + '\n'
WIDTH_VALUES = SHIFT_VALUES + [(1 << 16) - 1, 1 << 16, (1 << 32) - 1, 1 << 32]
PRELUDE += '\n'.join(
    f'{value} S{bits} {((value + (1 << (bits - 1))) % (1 << bits)) - (1 << (bits - 1))} = CHECK'
    for value in WIDTH_VALUES for bits in (16, 32)) + '\n'


def forth(commands):
    lines = [PRELUDE]
    for command in commands:
        op, *args = command
        if op == 'P': lines.append('YM-POWER')
        elif op == 'R': lines.append('YM-RESET')
        elif op == 'W': lines.append(f'{args[1]} {args[0]} YM-WRITE')
        elif op == 'I': lines.append(f'{args[1]} {args[0]} YM-IO')
        elif op == 'M': lines.append(f'{args[0]} YM-MASK !')
        elif op == 'C': lines.append(f'{args[0]} YM-EG-COUNTER ! {args[1]} YM-PM-PHASE ! {args[2]} S32 YM-AM-PHASE !')
        elif op == 'D': lines.append('SNAPSHOT')
        elif op == 'T':
            name, size = TABLES[args[0]]
            lines.append(f'{name} {size} ' + ('PRINT-BYTES' if args[0] == 9 else 'PRINT-TABLE'))
        elif op == 'S': lines.append(f'{args[0]} STEPS')
        elif op == 'H': lines.append(f'{args[0]} HASH-STEPS')
        elif op == 'B': lines.append('YM-STATE BEFORE /YM-STATE MOVE')
        elif op == 'A': lines.append('BEFORE YM-STATE /YM-STATE MOVE')
        elif op == 'F': lines.append(f'S" {args[0]}" SAVE-IMAGE')
        elif op == 'L': lines.append(f'S" {args[0]}" LOAD-IMAGE')
        else: raise AssertionError(command)
    return '\n'.join(lines) + '\nDEPTH 0= CHECK ." YM-TEST-DONE" CR BYE\n'


def rows(text):
    return [(line.split()[0], [int(x) for x in line.split()[1:]])
            for line in text.splitlines() if line.startswith(('STATE ', 'PCM ', 'TABLE ', 'HASH '))]


def compare(expected, actual, tags):
    assert len(expected) == len(actual) == len(tags), (len(expected), len(actual), len(tags))
    values = 0
    for (kind, want), (got_kind, got), tag in zip(expected, actual, tags):
        assert kind == got_kind and len(want) == len(got), (tag, kind, got_kind, len(want), len(got))
        for index, (a, b) in enumerate(zip(want, got)):
            assert a == b, f'{tag} {kind}[{index}]: Forth {b}, C {a}'
        values += len(want)
    return values


def rhythm_switch_commands():
    commands = [('P',)]
    for ch in range(9):
        commands.extend([('W', 0x30 + ch, 0x10), ('W', 0x10 + ch, 0xAD), ('W', 0x20 + ch, 0x19)])
    commands.extend([('S', 777), ('D',), ('W', 0x0E, 0x3F), ('D',),
                     ('S', 1024), ('D',), ('W', 0x0E, 0), ('D',),
                     ('S', 1), ('D',), ('W', 0x0E, 0), ('D',),
                     ('I', 0, 0x0E), ('I', 1, 0x3F), ('D',), ('S', 17), ('D',)])
    return commands


def check_rhythm_switch(blocks):
    states = [values for kind, values in blocks if kind == 'STATE']
    ch = lambda state: state[85:99]
    assert any(ch(states[0])[6:9]), 'transition fixture must first sound melody channels 6..8'
    assert ch(states[1])[6:9] == [0, 0, 0], 'rhythm must immediately discard inactive melody outputs'
    assert ch(states[2])[6:9] == [0, 0, 0]
    assert any(ch(states[2])[9:14]), 'transition fixture must sound percussion'
    assert ch(states[3])[9:14] == [0] * 5, 'melody must immediately discard inactive percussion outputs'
    assert states[4] == states[5], 'identical mode write must retain all state'
    assert ch(states[6])[6:9] == [0, 0, 0], 'YM-IO odd-port must apply the same correction'
    for index, active in ((2, range(6)), (4, range(9)), (7, range(6))):
        state = states[index]
        channels = ch(state)
        if index in (2, 7):
            total = sum(channels[i] for i in [*active, *range(9, 14)])
        else:
            total = sum(channels[i] for i in active)
        signed = ((total + 32768) & 65535) - 32768
        assert state[11] == signed, f'mixed output must equal active-bank sum at state {index}'


def plan():
    commands, tags = [], []
    def add(tag, *items):
        commands.extend(items)
        tags.extend([tag] * sum(item[0] in ('S', 'D', 'T', 'H') for item in items))
    for index, (name, _) in enumerate(TABLES): add(f'table {name}', ('T', index))
    add('power', ('P',), ('D',), ('S', 64), ('D',))
    # All factory tones, every channel and multiple envelope phases.
    for preset in range(1, 16):
        add(f'preset {preset}', ('P',), ('W', 0x30, preset << 4),
            ('W', 0x10, 0xAD), ('W', 0x20, 0x19), ('D',),
            ('S', 1), ('D',), ('S', 31), ('D',), ('S', 1024), ('D',),
            ('W', 0x20, 9), ('S', 128), ('D',))
    for channel in range(9):
        add(f'channel {channel}', ('P',), ('W', 0x30 + channel, 0x17),
            ('W', 0x10 + channel, 255), ('W', 0x20 + channel, 0x1F), ('S', 129), ('D',))
    rng = random.Random(2413)
    for number in range(12):
        add(f'custom {number}', ('P',))
        for reg in range(8): add(f'custom-write {number}/{reg}', ('W', reg, rng.randrange(256)), ('D',))
        add(f'custom sound {number}', ('W', 0x10, 255), ('W', 0x20, 0x1F), ('S', 257), ('D',))
        # Change user patch during sound, then key-off and sustained release.
        add(f'custom edit {number}', ('W', number % 8, rng.randrange(256)), ('S', 33), ('D',),
            ('W', 0x20, 0x2F), ('S', 33), ('D',), ('R',), ('D',), ('S', 8), ('D',))
    add('mirrors', ('P',))
    for reg in list(range(0x10, 0x40)) + [0x40, 0xFF, 0xFFFFFFFF]:
        add(f'reg {reg}', ('W', reg, rng.randrange(256)), ('D',))
    for port in (0, 1, 2, 3, 0xF0, 0xF1):
        add(f'io {port}', ('I', port, 0x10), ('I', port ^ 1, 0x71), ('D',))
    # Pass out-of-byte-range values through the public Forth entry points.
    # The C adapter alone casts to uint8_t; do not mask in this generator.
    for byte in (-1, 256, 511):
        add(f'raw write byte {byte}', ('P',), ('W', 0, byte), ('D',),
            ('I', 0, 0x10), ('I', 1, byte), ('D',), ('I', 0, byte), ('D',))
    for test in (0, 1, 2, 4, 8, 15, 255):
        add(f'testbits {test}', ('P',), ('W', 0x30, 0x10), ('W', 0x10, 0x80),
            ('W', 0x20, 0x18), ('W', 0x0F, test), ('S', 129), ('D',))
    for rhythm in (0x20, 0x21, 0x22, 0x24, 0x28, 0x30, 0x3F):
        add(f'rhythm {rhythm}', ('P',))
        for ch in (6, 7, 8):
            add('rhythm setup', ('W', 0x10 + ch, 0xDD), ('W', 0x20 + ch, 0x1F), ('W', 0x30 + ch, 0x35))
        add(f'rhythm {rhythm}', ('W', 0x0E, rhythm), ('S', 1025), ('D',),
            ('W', 0x0E, 0), ('S', 64), ('D',))
    # This is emu2413's library-extra mask behavior, not physical mute control.
    # It preserves previous masked ch_out values instead of clearing them.
    for mask in (0, 1, 0x1FF, 0x3E00, 0x3FFF):
        add(f'mask {mask}', ('M', mask), ('S', 17), ('D',))
    # AR/DR/RR boundaries, KR, block and F-number carry transitions.
    for rate in (0, 1, 3, 4, 11, 12, 13, 14, 15):
        for block in (0, 7):
            add(f'rate {rate}/{block}', ('P',), ('W', 0, 0x11), ('W', 1, 0x31),
                ('W', 4, rate * 17), ('W', 5, rate * 17), ('W', 6, rate), ('W', 7, rate),
                ('W', 0x10, 255), ('W', 0x20, 0x11 | block << 1), ('S', 65), ('D',))
    for value in (0x7FFFFFF0, 0x7FFFFFFF, 0xFFFFFFF0, 0xFFFFFFFF):
        add(f'counter wrap {value}', ('C', value, value, value), ('S', 33), ('D',))
    # Full AM periods and slow envelopes: hash every native sample, retaining
    # final complete state without printing hundreds of thousands of samples.
    for rate_pair in (0x11, 0xF1):
        add(f'long envelope {rate_pair}', ('P',), ('W', 0, 0xD1), ('W', 1, 0xF1),
            ('W', 4, rate_pair), ('W', 5, rate_pair), ('W', 6, 0x11), ('W', 7, 0x11),
            ('W', 0x10, 0xFF), ('W', 0x20, 0x11), ('H', 262145), ('D',),
            ('W', 0x20, 1), ('H', 262145), ('D',))
    for seed in (1, 17, 2413):
        randomizer = random.Random(seed)
        add(f'random seed {seed}', ('P',))
        for event in range(160):
            register = randomizer.choice([*range(8), 0x0E, 0x0F, *range(0x10, 0x40)])
            add(f'random {seed}/{event}', ('W', register, randomizer.randrange(256)),
                ('S', randomizer.choice((1, 2, 7, 31, 72, 129))), ('D',))
    add('rhythm bank correction', *rhythm_switch_commands())
    add('same process restore', ('B',), ('S', 65), ('D',), ('A',), ('S', 65), ('D',))
    return commands, tags


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference', type=Path, default=ROOT / '.work/mastersystem-fm/reference')
    parser.add_argument('--report', type=Path, help='Write successful verification and runtime metadata as JSON')
    args = parser.parse_args()
    sigma_before = sigma_identity()
    reference_sources(args.reference)
    with tempfile.TemporaryDirectory(prefix='ym2413-test-') as temporary:
        base = Path(temporary)
        binaries, compilers = build_references(args.reference, base)
        commands, tags = plan()
        def run_c(binary, items):
            file = base / 'reference.txt'
            file.write_text('\n'.join(' '.join(map(str, item)) for item in items) + '\n')
            result = subprocess.run([str(binary), str(file)], capture_output=True, text=True, timeout=90)
            assert result.returncode == 0 and 'REFERENCE-DONE' in result.stdout, result.stdout + result.stderr
            return rows(result.stdout)
        expected = run_c(binaries[0][1], commands)
        for compiler, binary in binaries[1:]:
            compare(expected, run_c(binary, commands), tags)
        switching = run_c(binaries[0][1], rhythm_switch_commands())
        check_rhythm_switch(switching)
        # Preserve an unadjusted-C counterexample. Replace mode-control writes
        # only; all native calculations and all other register writes stay fixed.
        raw_commands = []
        for item in rhythm_switch_commands():
            if item[0] == 'W' and item[1] == 0x0E:
                raw_commands.append(('U', *item[1:]))
            elif item[0] == 'I':
                # The probe's final two I commands are a known address0E/data3F.
                if item[1] & 1: raw_commands.append(('U', 0x0E, item[2]))
                else: raw_commands.append(item)
            else: raw_commands.append(item)
        unadjusted = run_c(binaries[0][1], raw_commands)
        allowed = {11, *range(85 + 6, 85 + 14)}
        difference_fields = set()
        raw_states = [block for kind, block in unadjusted if kind == 'STATE']
        for corrected, raw in zip((b for k, b in switching if k == 'STATE'), raw_states):
            different = {index for index, (a, b) in enumerate(zip(corrected, raw)) if a != b}
            assert different <= allowed, f'correction changed non-output state: {different - allowed}'
            difference_fields.update(different)
        assert any(raw_states[2][91:94]), 'unadjusted C must exhibit stale melody outputs in rhythm'
        assert any(raw_states[4][94:99]), 'unadjusted C must exhibit stale percussion outputs in melody'
        assert difference_fields, 'raw-C symptom probe must distinguish the correction'
        # Independent fundamental expectations: reset fields and digital silence.
        initial = next(values for kind, values in expected if kind == 'STATE')
        assert len(initial) == 1007 and initial[:12] == [0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0]
        assert all(x == 0 for x in next(values for kind, values in expected if kind == 'PCM')), 'power-on without keys must be silent'
        script = base / 'check.fs'
        script.write_text(forth(commands), encoding='utf-8')
        result = subprocess.run(['sigma', str(script)], cwd=ROOT, capture_output=True, text=True, timeout=600)
        assert result.returncode == 0 and 'YM-TEST-DONE' in result.stdout, result.stdout[-2500:] + result.stderr
        values = compare(expected, rows(result.stdout), tags)
        actual = rows(result.stdout)
        check_rhythm_switch([block for block, tag in zip(actual, tags) if tag == 'rhythm bank correction'])
        assert actual[-4:-2] == actual[-2:], 'same-process raw restore must reproduce PCM and state'
        # Different process restore. C uses stable numeric snapshots, Forth uses
        # its pointer-free private standalone image; neither is a machine state file.
        images = base / 'snapshot directory with spaces'
        images.mkdir()
        c_image, forth_image = images / 'c image.txt', images / 'forth image.bin'
        setup = [('P',), ('W', 0x30, 0x10), ('W', 0x10, 0xAD), ('W', 0x20, 0x19), ('S', 777)]
        wanted = run_c(binaries[0][1], setup + [('F', c_image.as_posix()), ('S', 333), ('D',)])[-2:]
        assert any(sample != 0 for sample in wanted[0][1]), 'cross-process test must exercise sounding state'
        restored_c = run_c(binaries[0][1], [('L', c_image.as_posix()), ('S', 333), ('D',)])
        compare(wanted, restored_c, ['C cross-process PCM', 'C cross-process state'])
        for items in (setup + [('F', forth_image.as_posix())],
                      [('L', forth_image.as_posix()), ('S', 333), ('D',)]):
            script.write_text(forth(items), encoding='utf-8')
            result = subprocess.run(['sigma', str(script)], cwd=ROOT, capture_output=True, text=True, timeout=60)
            assert result.returncode == 0 and 'YM-TEST-DONE' in result.stdout, result.stdout + result.stderr
        values += compare(wanted, rows(result.stdout), ['Forth cross-process PCM', 'Forth cross-process state'])
    sigma_after = sigma_identity()
    assert sigma_before == sigma_after, 'PATH sigma changed during comparison; rerun with one executable'
    if args.report:
        block_counts = Counter(kind for kind, _ in expected)
        value_counts = Counter()
        for kind, block in expected:
            value_counts[kind] += len(block)
        report = {
            'verified_at_utc': datetime.now(timezone.utc).isoformat(),
            'result': 'passed',
            'reference': {
                'repository': 'https://github.com/digital-sound-antiques/emu2413',
                'commit': REV, 'verified_git_blobs': BLOBS,
                'sha256': {name: hashlib.sha256((args.reference / name).read_bytes()).hexdigest()
                           for name in BLOBS}},
            'test_sources_sha256': {
                name: hashlib.sha256((ROOT / 'emu/sega/tests' / name).read_bytes()).hexdigest()
                for name in ('test_ym2413.py', 'ym2413-reference.c')},
            'sigma_before': sigma_before, 'sigma_after': sigma_after,
            'sigma_identity_unchanged': True, 'compilers': compilers,
            'main_blocks': len(tags), 'main_blocks_by_kind': dict(block_counts),
            'main_compared_values_by_kind': dict(value_counts),
            'native_steps_direct_pcm': sum(item[1] for item in commands if item[0] == 'S'),
            'native_steps_hash': sum(item[1] for item in commands if item[0] == 'H'),
            'cross_process': {'setup_steps': 777, 'continuation_steps': 333,
                              'pcm_values': 333, 'state_values': 1007,
                              'sounding_pcm_assertion': True,
                              'c_pointer_free_snapshot': True, 'forth_private_raw_snapshot': True},
            'independent_checks': ['seven fixed-width arithmetic helper assertions',
                                   '640 signed shifts checked against Python integers',
                                   '28 signed narrowings checked against Python integers',
                                   'zero final Forth data-stack depth in every run',
                                   'power-on globals', 'power-on silence',
                                   'same-process PCM and state equal after raw restore',
                                   'cross-process PCM contains nonzero samples'],
            'total_forth_compared_values': values,
            'compiler_comparisons': max(0, len(binaries) - 1),
            'reference_adjustments': [{
                'name': 'clear inactive channel-output bank on rhythm-mode change',
                'scope': 'C adapter write_model and Forth UPDATE-RHYTHM-MODE only; pinned source unchanged',
                'rhythm_enter_clear_channels': [6, 7, 8],
                'rhythm_exit_clear_channels': [9, 10, 11, 12, 13],
                'same_mode_write_retains_state': True,
                'raw_C_counterexample_verified': True,
                'snapshot_difference_fields': sorted(difference_fields),
                'all_non_output_state_equal_in_probe': True,
                'raw_melody_outputs_after_rhythm_steps': raw_states[2][91:94],
                'raw_percussion_outputs_after_melody_step': raw_states[4][94:99],
                'corrected_melody_outputs_after_rhythm_steps':
                    [b for k, b in switching if k == 'STATE'][2][91:94],
                'corrected_percussion_outputs_after_melody_step':
                    [b for k, b in switching if k == 'STATE'][4][94:99]}],
            'qualification': 'C signed arithmetic includes implementation-dependent behavior; '
                             'compiler agreement is not proof of physical-chip equivalence. '
                             'Native mono updates only; no SRC or machine state format.'}
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f'{len(tags)} native PCM/state blocks, {values} values, compilers={",".join(c for c, _ in binaries)}, 0 wrong')


if __name__ == '__main__':
    main()
