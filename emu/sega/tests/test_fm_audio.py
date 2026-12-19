"""Digital integration policy tests, not an analogue-console audio oracle.

Uses pinned private emu2413 through the existing native-step reference adapter,
then independently integrates its held values and a known constant PSG tone at
exact rational 48 kHz boundaries. Run with Python from the repository root.
"""
import argparse
from pathlib import Path
import subprocess
import tempfile

from test_ym2413 import ROOT, build_references, reference_sources, rows

HZ = 3579545
RATE = 48000
END = 24000
WRITES = [(0x30 + ch, 0x10) for ch in range(9)]
WRITES += [(0x10 + ch, 0xAD) for ch in range(9)]
WRITES += [(0x20 + ch, 0x19) for ch in range(9)]


def expected(native, fm_kind, controls):
    """Integral on exact Q=T*48000 windows; no scheduler words copied from Forth."""
    events = {0, 16 * RATE, END * RATE}
    events.update(t * RATE for t, _ in controls)
    events.update(t * RATE for t in range(72, END + 1, 72))
    events.update(range(HZ, END * RATE + 1, HZ))
    ordered = sorted(events)
    output, total = [], 0
    for left, right in zip(ordered, ordered[1:]):
        t = left // RATE
        control = next(value for when, value in reversed(controls) if when <= t)
        psg = 32767 if left >= 16 * RATE else 0
        ym = native[t // 72 - 1] if t >= 72 else 0
        if fm_kind == 1:
            psg_on, fm_on = control in (0, 3), bool(control & 1)
        else:
            psg_on, fm_on = not control & 1, bool(control & 1)
        level = (psg if psg_on else 0) + (8 * ym if fm_on else 0)
        total += level * (right - left)
        if right % HZ == 0:
            output.append(max(-32768, min(32767, total // (HZ * 8))))
            total = 0
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference', type=Path, default=ROOT / '.work/mastersystem-fm/reference')
    args = parser.parse_args()
    reference_sources(args.reference)
    with tempfile.TemporaryDirectory(prefix='sms-fm-audio-') as temporary:
        folder = Path(temporary)
        binaries, _ = build_references(args.reference, folder)
        source = folder / 'native.txt'
        source.write_text('P\n' + ''.join(f'W {reg} {value}\n' for reg, value in WRITES)
                          + f'S {END // 72 + 2}\n')
        native = None
        for compiler, binary in binaries:
            result = subprocess.run([str(binary), str(source)], capture_output=True,
                                    text=True, timeout=30)
            assert result.returncode == 0 and 'REFERENCE-DONE' in result.stdout
            pcm = rows(result.stdout)[0][1]
            if native is None:
                native = pcm
            else:
                assert native == pcm, f'{compiler}: native samples differ'
        cases = [(1, [(0, mode)]) for mode in (0, 1, 2, 3)]
        cases += [(2, [(0, mode)]) for mode in (0, 1)]
        cases += [(1, [(0, 1), (2000, 0), (4000, 3), (6000, 2), (8000, 1)]),
                  (2, [(0, 1), (2000, 0), (4000, 1)])]
        prelude = '''INCLUDE emu/sega/sega.fs
ALSO Z80 ALSO YM2413 ALSO SEGA DEFINITIONS DECIMAL
: INIT ( model -- ) CART-CLEAR MARK-III MODEL-ID ! MACHINE-START 144 PSG-WRITE-NOW ;
: PCM ." PCM " SAMPLE# @ 0 ?DO SAMPLES I 2* + W@ DUP 32768 AND IF 65536 - THEN . LOOP CR ;
: CHECK 0= IF -4999 THROW THEN ;
'''
        script = folder / 'audio.fs'
        lines = [prelude]
        for fm_kind, controls in cases:
            lines.append(f'{13 if fm_kind == 1 else 15} INIT')
            lines += [f'{value} {reg} YM-WRITE' for reg, value in WRITES]
            lines += [f'{when} CYCLES ! {value} AUDIO-CONTROL!' for when, value in controls]
            lines.append(f'{END} AUDIO-NOW PCM DEPTH 0= CHECK')
        # Fragmented AUDIO-NOW calls must not change the integral or native phase.
        lines.append('13 INIT')
        lines += [f'{value} {reg} YM-WRITE' for reg, value in WRITES]
        lines += ['3 AUDIO-CONTROL!', ': CHUNKS 24001 0 DO I AUDIO-NOW LOOP ; CHUNKS PCM DEPTH 0= CHECK']
        # Splitting into frames must retain partial integral and native clock phase.
        lines.append('13 INIT')
        lines += [f'{value} {reg} YM-WRITE' for reg, value in WRITES]
        lines += ['3 AUDIO-CONTROL!',
                  '10000 AUDIO-FRAME-END PCM 0 SAMPLE# !',
                  '10000 AUDIO-FRAME-END PCM 0 SAMPLE# !',
                  '4000 AUDIO-NOW PCM']
        # Wide accumulator and final saturation/floor policy.
        for value in (40000 * HZ * 8, -40000 * HZ * 8, -1, 1):
            lines += ['13 INIT', f'{value} AUDIO-SUM ! AUDIO-SAMPLE-OUT PCM']
        # The FM0 delegation must retain the legacy PSG bytes and state.
        lines += ['0 INIT', f'{END} PSG-NOW PCM', '0 INIT', f'{END} AUDIO-NOW PCM']
        lines.append('." AUDIO-TEST-DONE" CR BYE')
        script.write_text('\n'.join(lines))
        result = subprocess.run(['sigma', str(script)], cwd=ROOT, capture_output=True,
                                text=True, timeout=60)
        assert result.returncode == 0 and 'AUDIO-TEST-DONE' in result.stdout, result.stdout + result.stderr
        actual = [values for kind, values in rows(result.stdout) if kind == 'PCM']
        assert len(actual) == len(cases) + 10
        count = 0
        for (fm_kind, controls), got in zip(cases, actual):
            want = expected(native, fm_kind, controls)
            assert got == want, (fm_kind, controls, next((i, a, b) for i, (a, b) in enumerate(zip(got, want)) if a != b))
            count += len(got)
        assert actual[len(cases)] == expected(native, 1, [(0, 3)]), 'fragmented integration differs'
        offset = len(cases) + 1
        assert sum(actual[offset:offset + 3], []) == expected(native, 1, [(0, 3)]), 'frame partition differs'
        assert actual[offset + 3:offset + 7] == [[32767], [-32768], [-1], [0]], 'clamp/floor policy differs'
        assert actual[-2] == actual[-1], 'FM0 audio differs from legacy PSG'
        count += sum(map(len, actual[len(cases):]))
    print(f'{len(actual)} digital audio scenarios, {count} samples, 0 wrong')


if __name__ == '__main__':
    main()
