"""Independent stage-3 expectations, generated VRAM only; run with PATH sigma.

python emu/sega/tests/test_vdp_boundaries.py [sigma]
Counter sequences are transcribed as ranges from MASTER_SYSTEM_VDP_SPEC.md,
not calculated with the implementation's counter formula.
"""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
SIGMA = shutil.which(sys.argv[1] if len(sys.argv) > 1 else 'sigma')
if not SIGMA:
    raise SystemExit('sigma not found on PATH')

PREFIX = '''INCLUDE emu/sega/sega.fs
ALSO Z80 ALSO SEGA DEFINITIONS DECIMAL
: SETUP ( model pal -- ) PAL? ! 2 KIND ! MODEL-ID ! CART-CLEAR MACHINE-START
 FALSE UNSHOWN? ! FALSE BORDER? ! ;
: REG! ( value index -- ) VDP-REGS + C! ;
: HEIGHT! ( height -- )
 CASE 192 OF 4 0 REG! 64 1 REG! ENDOF
 224 OF 6 0 REG! 80 1 REG! ENDOF
 240 OF 6 0 REG! 72 1 REG! ENDOF ENDCASE VDP-FRAME-START ;
: COUNTERS LINES 0 DO I V-OF . LOOP CR ;
: ROW ( line -- ) DRAW-LINE ;
'''


def run(source):
    with tempfile.TemporaryDirectory(prefix='sms-vdp-boundaries-') as folder:
        script = Path(folder) / 'check.fs'
        script.write_text(PREFIX + source + '\n." BOUNDARIES-DONE" CR BYE\n', encoding='utf-8')
        result = subprocess.run([SIGMA, str(script)], cwd=ROOT, capture_output=True,
                                text=True, timeout=90)
    assert result.returncode == 0 and 'BOUNDARIES-DONE' in result.stdout, (
        result.returncode, result.stdout[-2500:], result.stderr[-1000:])
    rows = []
    for line in result.stdout.splitlines():
        if line.startswith('RESULT '):
            rows.append([int(x) for x in line[7:].split()])
    return rows


def main():
    cases = []

    def case(label, forth, expected):
        cases.append((label, '." RESULT " ' + forth + ' CR\n', list(expected)))

    sequences = {
        (False, 192): [*range(0xDB), *range(0xD5, 0x100)],
        (False, 224): [*range(0xEB), *range(0xE5, 0x100)],
        (True, 192): [*range(0xF3), *range(0xBA, 0x100)],
        (True, 224): [*range(0x100), *range(3), *range(0xCA, 0x100)],
        (True, 240): [*range(0x100), *range(11), *range(0xD2, 0x100)],
    }
    for (pal, height), sequence in sequences.items():
        setup = f'5 {-int(pal)} SETUP {height} HEIGHT! '
        # V-OF every scanline and the I/O-facing V-COUNTER on each boundary.
        case(f'counter {pal}/{height}', setup + 'COUNTERS', sequence)
        counter_reads = '\n'.join(f'{228 * i + 32} V-COUNTER .' for i in range(len(sequence)))
        case(f'counter port {pal}/{height}', setup + counter_reads, sequence)
        ft = (height + 1) * 228 + 32
        case(f'frame IRQ {pal}/{height}', setup +
             f'F-T . 32 1 R@V OR 1 REG! INT-UPDATE INT-FROM @ . '
             f'{ft - 1} F-SET? . {ft} F-SET? .', [ft, ft + 2, 0, -1])
        # LC decrements through H inclusive, reloads from H+1 onward.
        case(f'line IRQ {pal}/{height}', setup +
             f'{height} LC-NEXT ! 1 LC ! 77 10 REG! NEVER LINE-PENDING ! '
             f'{height * 228 + 32} LINES-NOW LC @ . '
             f'{ft} LINES-NOW LC @ . LINE-PENDING @ NEVER = .', [0, 77, -1])
        case(f'line pending {pal}/{height}', setup +
             f'{height} LC-NEXT ! 0 LC ! 77 10 REG! NEVER LINE-PENDING ! '
             f'{height * 228 + 32} LINES-NOW LC @ . LINE-PENDING @ . '
             '16 0 R@V OR 0 REG! INT-UPDATE INT-FROM @ .',
             [77, height * 228 + 32, height * 228 + 35])

    # Index: R0.1, R1.3, R1.4; fixed truth table includes invalid text.
    late = [(192, True), (192, False), (192, True), (192, False),
            (192, True), (224, True), (240, True), (192, True)]
    for model in (0, 4, 5):
        for index in range(8):
            r0 = 4 | ((index >> 2) * 2)
            r1 = 64 | ((index >> 1 & 1) * 8) | ((index & 1) * 16)
            h, mode = late[index] if model == 5 else (192, not bool(index & 1))
            case(f'mode {model}/{index}',
                 f'{model} -1 SETUP {r0} 0 REG! {r1} 1 REG! '
                 'VDP-FRAME-START DISPLAY-LINES @ . MODE4? 0<> .', [h, -int(mode)])
            case(f'legacy mode {model}/{index}',
                 f'{model} -1 SETUP {r0 & ~4} 0 REG! {r1} 1 REG! '
                 'VDP-FRAME-START DISPLAY-LINES @ . MODE4? 0<> .', [192, 0])

    case('NTSC240 rejects transactionally',
         "5 0 SETUP 224 HEIGHT! 72 1 REG! ' VDP-FRAME-START CATCH . DISPLAY-LINES @ .", [-4624, 224])
    case('height latch, live backdrop',
         '5 -1 SETUP 224 HEIGHT! 3 7 REG! 0 CRAM C! 21 CRAM 19 + C! '
         '0 1 REG! 0 ROW DISPLAY-LINES @ . PIXELS C@ . '
         'VDP-FRAME-START DISPLAY-LINES @ .', [224, 21, 192])

    # Background scroll fixture: unique tile at expected wrapped row, pattern1=colour1.
    for height, line, scroll, y in ((192, 1, 223, 0), (192, 0, 255, 31),
                                   (224, 1, 255, 0), (240, 239, 17, 0),
                                   (224, 223, 0, 223), (240, 239, 0, 239)):
        for base_bits, base in ((0, 0x700), (4, 0x1700), (8, 0x2700), (12, 0x3700)):
            if height == 192:
                names = base_bits * 1024
            else:
                names = base
            address = names + (y // 8) * 64
            case(f'background {height}/{line}/{scroll}/{base_bits}',
                 f'5 -1 SETUP {height} HEIGHT! {base_bits | 1} 2 REG! '
                 f'{scroll} VSCROLL ! 1 VRAM {address} + C! '
                 f'128 VRAM {32 + (y % 8) * 4} + C! {line} BACKGROUND BG 8 + C@ .', [1])

    # D0 terminator is ordinary Y in extended modes. Remaining sprites hidden at100.
    for height in (192, 224, 240):
        case(f'sprite D0 {height}',
             f'5 -1 SETUP {height} HEIGHT! 126 5 REG! '
             'VRAM 16128 + 64 100 FILL 208 VRAM 16128 + C! '
             'TRUE UNSHOWN? ! 209 SPRITES4 ON8# @ .', [0 if height == 192 else 1])

    for model in (0, 4, 5):
        # R2.A10 aliases only early VDPs; different names in rows0 and16.
        case(f'R2 mask {model}',
             f'{model} -1 SETUP 192 HEIGHT! 14 2 REG! 255 3 REG! 7 4 REG! '
             '1 VRAM 14336 + C! 2 VRAM 15360 + C! '
             '128 VRAM 32 + C! 128 VRAM 65 + C! '
             '128 BACKGROUND BG 8 + C@ .', [2 if model == 5 else 1])
        # R3/R4 affect plane0/1 and plane2/3 separately, strict early only.
        for register, value, plane, colour in ((3, 127, 0, 1), (4, 3, 2, 4)):
            normal = 8192 + plane
            masked = plane
            case(f'R{register} mask {model}',
                 f'{model} -1 SETUP 192 HEIGHT! 15 2 REG! 255 3 REG! 7 4 REG! '
                 f'{value} {register} REG! 0 VRAM 14336 + C! 1 VRAM 14337 + C! '
                 f'128 VRAM {masked} + C! 64 VRAM {normal} + C! '
                 '0 BACKGROUND BG 8 + C@ . BG 9 + C@ .',
                 [colour, 0] if model == 4 else [0, colour])
        # R5 bit0: early X/tile table aliases the Y table, late always +128.
        case(f'R5 mask {model}',
             f'{model} -1 SETUP 192 HEIGHT! 126 5 REG! 7 6 REG! '
             'FRONT 288 ERASE BG 288 ERASE VRAM 16128 + 64 100 FILL '
             '0 VRAM 16128 + C! 1 VRAM 16129 + C! '
             '20 VRAM 16256 + C! 1 VRAM 16257 + C! '
             '128 VRAM 8224 + C! 1 SPRITES4 BG 8 + C@ . BG 28 + C@ .',
             [0, 17] if model == 5 else [17, 0])
        for r6, masked in ((4, 8192), (5, 10240), (6, 12288), (7, 14336)):
            # Tile192 contains both address bits A12/A11 before R6 masking.
            case(f'R6 mask {model}/{r6}',
                 f'{model} -1 SETUP 192 HEIGHT! 127 5 REG! {r6} 6 REG! '
                 'FRONT 288 ERASE BG 288 ERASE VRAM 16128 + 64 100 FILL '
                 '0 VRAM 16128 + C! 20 VRAM 16256 + C! 192 VRAM 16257 + C! '
                 f'128 VRAM {masked} + C! 1 SPRITES4 BG 28 + C@ .',
                 [17 if model == 4 or r6 == 7 else 0])
        case(f'sprite magnification {model}',
             f'{model} -1 SETUP 192 HEIGHT! 65 1 REG! 127 5 REG! 7 6 REG! '
             'FRONT 288 ERASE BG 288 ERASE VRAM 16128 + 64 100 FILL '
             '0 VRAM 16128 + C! 20 VRAM 16256 + C! 1 VRAM 16257 + C! '
             '128 VRAM 8224 + C! 1 SPRITES4 BG 28 + C@ . BG 29 + C@ .',
             [17, 17 if model == 5 else 0])

    rows = run(''.join(source for _, source, _ in cases))
    assert len(rows) == len(cases), f'{len(rows)} results for {len(cases)} cases'
    for (label, _, expected), actual in zip(cases, rows):
        assert actual == expected, f'{label}: {actual} != {expected}'
    comparisons = sum(len(expected) for _, _, expected in cases)
    print(f'{len(cases)} VDP boundary cases, {comparisons} values, 0 wrong')


if __name__ == '__main__':
    main()
