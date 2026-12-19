#!/usr/bin/env python3
"""Run short programs made at random in emu/sega/sega.fs and in sega_model.py; compare after every picture: all dots,
every value that IN read, every sound sample, the registers, the T-state, the state of the PSG, the address, latch, read-ahead byte, status and time of F of
the VDP and the state of the 8255; and at the end the RAM, the VRAM and the VDP registers.
From the repository root: python3 emu/sega/tests/compare_sega.py SIGMA [programs] [seed] [pictures] [profile: 0/4/5/9/10/11]
The programs set the VDP registers (all modes, sprites of all sizes, the interrupt on and off), set the address
for writing and reading, fill the VRAM, write sprite tables, read the data and the status, wait for F, write half a pair,
read the pads and on the SC-3000 the keyboard and the 8255 (its directions and latches too), write the PSG (tones,
volumes, the noise in all its modes, data bytes), wait in loops and in HALT, and use
the stack and the RAM, with interrupts in IM 1 and the pause button (NMI).
A third of the programs run on each machine. Those of the Mark III use mode 4 (and now and then the old modes), the
colour RAM, registers 0-10 (scroll, the locks, the left column, the line counter), sprite tables of 64, the line
and the frame interrupt, the V and H counters, port $3F and its TH pins, $3E, the pads and the reset button."""
import random, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from sega_model import Machine

# $0038: count in $C000, read the status (usually), EI, RET.  $0066: count in $C001, RETN.
IRQ = bytes((0xF5, 0x3A, 0x00, 0xC0, 0x3C, 0x32, 0x00, 0xC0, 0xDB, 0xBF, 0xF1, 0xFB, 0xC9))
IRQ_NO_READ = bytes((0xF5, 0x3A, 0x00, 0xC0, 0x3C, 0x32, 0x00, 0xC0, 0x00, 0x00, 0xF1, 0xFB, 0xC9))
NMI = bytes((0xF5, 0x3A, 0x01, 0xC0, 0x3C, 0x32, 0x01, 0xC0, 0xF1, 0xED, 0x45))
TABLE = 0x8000     # 4 KiB of data for the VRAM: sprite tables and bytes at random
TABLE4 = 0x8400    # 256 bytes: a sprite table of the Mark III


def psg(rnd, e):
    """1-4 writes to the PSG: a tone (0, 1, small or any), a volume, the noise (all modes), data bytes after them."""
    port = rnd.choice((0x7F, 0x7F, 0x7E, 0x40, rnd.randrange(0x40, 0x80)))
    for _ in range(rnd.randrange(1, 5)):
        ch = rnd.randrange(4); kind = rnd.random()
        if kind < .4 and ch < 3:
            t = rnd.choice((0, 1, 2, rnd.randrange(3, 16), rnd.randrange(1024)))
            e((0x3E, 0x80 | ch << 5 | t & 15, 0xD3, port)); e((0x3E, t >> 4, 0xD3, port))
        elif kind < .75: e((0x3E, 0x90 | ch << 5 | rnd.choice((0, 0, 2, 7, 15, rnd.randrange(16))), 0xD3, port))
        elif kind < .9: e((0x3E, 0xE0 | rnd.randrange(8), 0xD3, port))
        else: e((0x3E, rnd.randrange(256) & rnd.choice((0x7F, 0xFF)), 0xD3, port))


def image(rnd, size=49152):
    """A program for the SG-1000 or the SC-3000; with 32 KiB or less, the RAM at $8000 is used too."""
    cart = bytearray(rnd.randbytes(49152)); start = 0x0100
    cart[0:3] = bytes((0xC3, start & 255, start >> 8))
    cart[0x38:0x38 + len(IRQ)] = IRQ if rnd.random() < .9 else IRQ_NO_READ
    cart[0x66:0x66 + len(NMI)] = NMI
    for k in range(32):      # sprite tables: Y mostly on the screen, now and then 208
        y = rnd.choice((rnd.randrange(0, 200), rnd.randrange(256), 208 if rnd.random() < .03 else rnd.randrange(240, 256)))
        cart[TABLE + 4 * k:TABLE + 4 * k + 4] = bytes((y, rnd.randrange(256), rnd.randrange(256), rnd.randrange(256)))
    for k in range(64):
        cart[TABLE4 + k] = rnd.choice((rnd.randrange(0, 200), rnd.randrange(256), 208 if rnd.random() < .02 else rnd.randrange(236, 256), rnd.randrange(60, 80)))
    code = bytearray(); e = code.extend; b = lambda: rnd.randrange(256); w = lambda n: (n & 255, n >> 8)
    regs = [0] * 16

    def reg(r, v): regs[r] = v; e((0x3E, v, 0xD3, 0xBF, 0x3E, 0x80 | r, 0xD3, 0xBF))

    def address(a, write=True): e((0x3E, a & 255, 0xD3, 0xBF, 0x3E, (a >> 8 & 0x3F) | (0x40 if write else 0), 0xD3, 0xBF))

    def mode():
        m = rnd.choice(('g1', 'g1', 'g2', 'g2', 'mc', 'text', 'other'))
        r1 = (0x40 if rnd.random() < .9 else 0) | (0x20 if rnd.random() < .7 else 0) | rnd.randrange(4)
        r0 = 0
        if m == 'g2': r0 = 2
        elif m == 'mc': r1 |= 8
        elif m == 'text': r1 |= 0x10
        elif m == 'other': r0 = rnd.choice((0, 2)); r1 |= rnd.choice((0x18, 0x10, 0x08)); r0 |= rnd.choice((0, 1))
        reg(0, r0 | (b() & 0xFC if rnd.random() < .1 else 0)); reg(1, r1 | (0x80 if rnd.random() < .5 else 0))

    def fill(at, count):      # count * 256 bytes from the cartridge, added up
        address(at); e((0x21,) + w(rnd.randrange(0, 0xB000)) + (0x0E, count, 0x06, 0x00, 0x86, 0xD3, 0xBE, 0x23, 0x10, 0xFA, 0x0D, 0x20, 0xF5))

    e((0x31,) + w(rnd.choice((0xC3F0, 0xC380, 0xFFF0))) + (0xED, 0x56))
    if size < 49152:      # the sprite tables and more, from the end of the cartridge to the RAM at $8000
        e((0x21,) + w(size - 0x400) + (0x11, 0x00, 0x80, 0x01, 0x00, 0x04, 0xED, 0xB0))
    mode()
    for r in range(2, 8): reg(r, b() if rnd.random() < .3 else rnd.choice((0x0E, 0xFF, 0x36, 0x07, 0x76, 0x03, 0xF1, 0x1F, 0x0F)) if r != 5 else rnd.choice((0x7E, 0x36, 0x76, b())))
    fill(rnd.randrange(0, 0x4000), rnd.randrange(1, 9))
    for _ in range(3): psg(rnd, e)
    if rnd.random() < .7: e((0xFB,))
    loop = start + len(code)
    for _ in range(rnd.randrange(8, 50)):
        r = rnd.random()
        if r < .08: mode()
        elif r < .16: k = rnd.randrange(2, 8); reg(k, b() if rnd.random() < .5 else rnd.choice((0x0E, 0x36, 0x7E, 0x07, 0xF1, 0x00, 0x04)))
        elif r < .24:      # a sprite table where R5 points
            address((regs[5] & 0x7F) * 128); n = rnd.choice((128, 64, 20))
            e((0x21,) + w(TABLE + rnd.randrange(0, 64) * 4) + (0x06, n, 0x7E, 0xD3, 0xBE, 0x23, 0x10, 0xFA))
        elif r < .30: fill(rnd.randrange(0, 0x4000), rnd.randrange(1, 4))
        elif r < .38: address(b() << 8 | b()); e((0x3E, b(), 0x06, rnd.randrange(1, 40), 0xD3, 0xBE, 0x3C, 0x10, 0xFB))
        elif r < .44: address(b() << 8 | b(), False); e((0xDB, 0xBE) * rnd.randrange(1, 4))
        elif r < .50: e((0xDB, rnd.choice((0xBF, 0xBF, 0x81, 0xBD))))
        elif r < .53: e((0x3E, b(), 0xD3, 0xBF))   # half a pair
        elif r < .56: e((0xF3, 0xDB, 0xBF, 0xE6, 0x80, 0x28, 0xFA) + ((0xFB,) if rnd.random() < .5 else ()))   # wait for F
        elif r < .60: e((0xDB, rnd.choice((0xDC, 0xDD, 0xDE, 0xDF, 0xC0, 0xC1, 0xFF, b()))))
        elif r < .66: e((0x3E, rnd.choice((b() & 7, b(), 0x92, 0x92, 0x80 | b(), rnd.randrange(16))), 0xD3, rnd.choice((0xDE, 0xDF, 0xDF, 0xDE, 0xDC, 0xDD, 0xC2, b()))))
        elif r < .70: psg(rnd, e)
        elif r < .74: e((0x01, b(), b(), rnd.choice((0xED, 0xED)), rnd.choice((0x78, 0x79))))
        elif r < .80: e((0x06, rnd.choice((1, 2, 7, 30, 100, 255)), 0x10, 0xFE))
        elif r < .84:      # HALT with the interrupt of the VDP on, so that it ends
            if rnd.random() < .6: e((0xDB, 0xBF)); reg(1, regs[1] | 0x20); e((0xFB, 0x76))   # the read ends a half pair
            else: e((0xF3, 0x00, 0xFB))
        elif r < .88: e((0x3E, b(), 0x32) + w(rnd.randrange(rnd.choice((0x8000, 0xC002)), 0x10000)) + (0x3A,) + w(rnd.randrange(rnd.choice((0x8000, 0xC000)), 0x10000)))
        elif r < .92:
            e((rnd.choice((0xC5, 0xD5, 0xE5, 0xF5)),)); e((rnd.choice((0xC1, 0xD1, 0xE1, 0xF1)),))
        elif r < .96: e((0xC6 | rnd.randrange(8) << 3, b()))
        else: k = rnd.randrange(4); e((rnd.choice((0x20, 0x28, 0x30, 0x38)), k) + tuple(rnd.choice((0, 0x3C)) for _ in range(k)))
    e((0xC3,) + w(loop))
    assert start + len(code) < TABLE
    if size < 49152:
        if start + len(code) > size - 0x400: return image(rnd, size)      # too long for this cartridge: another
        cart[size - 0x400:size] = cart[TABLE:TABLE + 0x400]
    cart[start:start + len(code)] = code
    return bytes(cart[:size]), loop


def image4(rnd, extended=False, pal=False, controlled=False):
    """A program for the Mark III, on a cartridge of 48 KiB or of 32-512 KiB with the Sega mapper: the program is at
    the same place in every bank, so that it goes on whatever slot 0 or 1 shows."""
    size = rnd.choice((49152, 49152, 32768, 131072, 262144, 524288))
    cart = bytearray(image(rnd)[0][:0x100]) + bytearray(rnd.randbytes(size - 0x100)); start = 0x0100
    for k in range(64):
        y = rnd.choice((rnd.randrange(0, 200), rnd.randrange(256), 208 if rnd.random() < .02 else rnd.randrange(236, 256), rnd.randrange(60, 80)))
        if TABLE4 + k < size: cart[TABLE4 + k] = y
    code = bytearray(); e = code.extend; b = lambda: rnd.randrange(256); w = lambda n: (n & 255, n >> 8)
    regs = [0] * 16

    def reg(r, v): regs[r] = v; e((0x3E, v, 0xD3, 0xBF, 0x3E, 0x80 | r, 0xD3, 0xBF))

    def address(a, code=1):
        if controlled: e((0xDB, 0xBF))  # keep generated mode settings valid across partial pairs
        e((0x3E, a & 255, 0xD3, 0xBF, 0x3E, (a >> 8 & 0x3F) | code << 6, 0xD3, 0xBF))

    def mode():
        r0 = 4 if rnd.random() < .9 else rnd.choice((0, 2))
        if controlled: e((0xDB, 0xBF))
        for bit in (8, 0x10, 0x20, 0x40, 0x80):
            if rnd.random() < .3: r0 |= bit
        r1 = (0x40 if rnd.random() < .92 else 0) | (0x20 if rnd.random() < .6 else 0) | rnd.randrange(4) | (0x80 if rnd.random() < .5 else 0)
        if rnd.random() < .06: r1 |= rnd.choice((0x10, 0x08, 0x18))
        if extended and rnd.random() < .8:
            r0 |= 6
            r1 = (r1 & ~0x18) | rnd.choice((0, 0x10, 0x18, 8) if pal else (0, 0x10, 0x18))
        if extended or controlled:
            # A frame boundary between two register writes must not latch a
            # transient NTSC240 combination from the previous R1 value.
            reg(0, r0 & ~4); reg(1, r1); reg(0, r0)
        else:
            reg(0, r0); reg(1, r1)

    def value(r):
        return {2: rnd.choice((0xFF, 0x0E, 0x0F, 0x07, b())), 3: rnd.choice((0xFF, b())), 4: rnd.choice((0xFF, b())),
                5: rnd.choice((0xFF, 0x7F, 0x7E, b())), 6: rnd.choice((0xFF, 0xFB, 0x04, b())), 7: b(), 8: b(),
                9: rnd.choice((b(), rnd.randrange(224), rnd.randrange(224, 256))), 10: rnd.choice((0, 1, 3, 10, 50, 191, 192, 192, 255, b()))}[r]

    def fill(at, count):
        address(at); e((0x21,) + w(rnd.randrange(0, 0xB000)) + (0x0E, count, 0x06, 0x00, 0x86, 0xD3, 0xBE, 0x23, 0x10, 0xFA, 0x0D, 0x20, 0xF5))

    def colours():
        address(rnd.choice((0, 0, b())), 3); e((0x21,) + w(rnd.randrange(0, 0xB000)) + (0x06, rnd.choice((32, 32, 16, 40)), 0x7E, 0xD3, 0xBE, 0x23, 0x10, 0xFA))

    def sprites():
        sa = (regs[5] >> 1 & 63) * 256 + rnd.choice((0, 0, 0, 0x80))
        address(sa); e((0x21,) + w(TABLE4 + rnd.choice((0, 0, rnd.randrange(256)))) + (0x06, 0, 0x7E, 0xD3, 0xBE, 0x23, 0x10, 0xFA))

    e((0x31,) + w(rnd.choice((0xDFF0, 0xFFF0, 0xC100))) + (0xED, 0x56))
    mode()
    for r in range(2, 11): reg(r, value(r))
    colours(); fill(rnd.randrange(0, 0x4000), rnd.randrange(2, 9)); sprites()
    if rnd.random() < .3: e((0x3E, rnd.choice((8, 12, 9, 15)), 0x32, 0xFC, 0xFF))   # the cartridge RAM from the start
    for _ in range(3): psg(rnd, e)
    if rnd.random() < .7: e((0xFB,))
    loop = start + len(code)
    for _ in range(rnd.randrange(8, 50)):
        r = rnd.random()
        if r < .07: mode()
        elif r < .17: k = rnd.randrange(2, 11); reg(k, value(k))
        elif r < .22: sprites()
        elif r < .26: colours()
        elif r < .30: fill(rnd.randrange(0, 0x4000), rnd.randrange(1, 5))
        elif r < .34: address(b() << 8 | b(), rnd.choice((1, 1, 3))); e((0x3E, b(), 0x06, rnd.randrange(1, 40), 0xD3, 0xBE, 0x3C, 0x10, 0xFB))
        elif r < .38: address(b() << 8 | b(), 0); e((0xDB, 0xBE) * rnd.randrange(1, 4))
        elif r < .44: e((0xDB, rnd.choice((0xBF, 0xBF, 0x7E, 0x7F, 0x41, 0x81))))
        elif r < .46:
            if controlled: e((0xDB, 0xBF))
            else: e((0x3E, b(), 0xD3, 0xBF))   # half a pair
        elif r < .49: e((0xF3, 0xDB, 0xBF, 0xE6, 0x80, 0x28, 0xFA) + ((0xFB,) if rnd.random() < .5 else ()))   # wait for F
        elif r < .54: e((0xDB, rnd.choice((0xDC, 0xDD, 0xDD, 0xC0, 0xC1, 0xFF, 0x3E, 0x3F, b()))))
        elif r < .60:      # port $3F, then often what it changes
            control_value = rnd.choice((b(), 0xF5, 0x55, 0xFF, 0x0F, 0xAF, 0x00, 0xF0, 0x50, 0xA5))
            ports = (0x3F, 0x3F, 0x01, 0xDC) if controlled else (0x3F, 0x3F, 0x3F, 0x3E, 0x01, 0xDC, b())
            e((0x3E, control_value, 0xD3, rnd.choice(ports)))
            if rnd.random() < .7: e((0xDB, rnd.choice((0x7F, 0x7F, 0xDC, 0xDD))))
        elif r < .63: psg(rnd, e)
        elif r < .67:
            if controlled:
                operation = rnd.choice((0x78, 0x79))
                port = rnd.choice((0x3F, 0x7F, 0xDC)) if operation == 0x79 else b()
                e((0x01, port, b(), 0xED, operation))
            else:
                e((0x01, b(), b(), 0xED, rnd.choice((0x78, 0x79))))
        elif r < .71:      # a wait, half the time reading the V counter all through it
            n = rnd.choice((1, 2, 7, 30, 100, 255))
            e((0x06, n, 0xDB, 0x7E, 0x10, 0xFC) if rnd.random() < .5 else (0x06, n, 0x10, 0xFE))
        elif r < .76:      # the mapper: a register, then often a read of what it changed
            k = rnd.choice((0xFFFC, 0xFFFD, 0xFFFE, 0xFFFF, 0xFFFF, 0xFFFF))
            v = rnd.choice((b(), rnd.randrange(8), rnd.randrange(32))) if k > 0xFFFC else rnd.choice((0, 8, 12, 8, 9, 10, 11, 13, b() & 15, b()))
            e((0x3E, v, 0x32) + w(k))
            if rnd.random() < .7: e((0x3A,) + w(rnd.choice((rnd.randrange(0xF0, 0x100), rnd.randrange(0x400, 0x4000), rnd.randrange(0x4000, 0xC000), rnd.randrange(0x8000, 0xC000), 0xFFFF))))
        elif r < .79:      # the cartridge RAM, or ROM, in slot 2
            for _ in range(rnd.randrange(1, 4)): e((0x3E, b(), 0x32) + w(rnd.randrange(0x8000, 0xC000)) + (0x3A,) + w(rnd.randrange(0x8000, 0xC000)))
            e((0xDB, 0xBF))
            if rnd.random() < .5: reg(1, regs[1] | 0x20)
            else: reg(10, rnd.choice((0, 5, 30, 100, 192, 192, 191, 64))); reg(0, regs[0] | 0x10)
            e((0xFB, 0x76))
        elif r < .84: e((0x3E, b(), 0x32) + w(rnd.randrange(0xC002, 0x10000)) + (0x3A,) + w(rnd.randrange(0xC000, 0x10000)))
        elif r < .90: e((rnd.choice((0xC5, 0xD5, 0xE5, 0xF5)),)); e((rnd.choice((0xC1, 0xD1, 0xE1, 0xF1)),))
        elif r < .95: e((0xC6 | rnd.randrange(8) << 3, b()))
        else: k = rnd.randrange(4); e((rnd.choice((0x20, 0x28, 0x30, 0x38)), k) + tuple(rnd.choice((0, 0x3C)) for _ in range(k)))
    e((0xC3,) + w(loop))
    assert start + len(code) < 0x3000
    head = bytes(cart[:0x100]) + bytes(code)
    for bank in range(0, size, 16384):    # all the same but $F0-$FF, which tell the first 1 KiB from slot 0
        cart[bank:bank + len(head)] = head; cart[bank + 0xF0:bank + 0x100] = rnd.randbytes(16)
    return bytes(cart), loop


def inputs(rnd, kind):
    pad_a = 255 & ~(1 << rnd.randrange(8)) if rnd.random() < .3 else 255
    pad_b = 15 & ~(1 << rnd.randrange(4)) if rnd.random() < .3 else 15
    rows = [0xFFF & ~(1 << rnd.randrange(12)) if kind == 1 and rnd.random() < .1 else 0xFFF for _ in range(7)]
    return pad_a, pad_b, rows, kind == 2 and rnd.random() < .15, rnd.random() < .1


def run(job):
    sigma, seed, count, pictures, profile = job; bad = 0; text = []; rounds = 0
    with tempfile.TemporaryDirectory() as d:
        lines = []; plan = []
        for n in range(count):
            rnd = random.Random(seed * 100000 + n); kind = rnd.randrange(3) if profile == 0 else 2
            pal = random.Random(f'pal {seed} {n}').random() < .25
            cart, loop = image4(rnd, profile in (5, 10), pal, profile >= 9) if kind == 2 else image(rnd, rnd.choice((49152, 49152, 32768, 16384)))
            given = [inputs(rnd, kind) for _ in range(pictures)]
            Path(d, f'{n}.bin').write_bytes(cart); plan.append((cart, kind, given, loop, pal))
            lines.append(f'{profile} MODEL-ID ! {-1 if pal else 0} PAL? ! S" {d}/{n}.bin" {kind} CARTRIDGE S" {d}/{n}.out" OUT-OPEN')
            lines += [f'{a} {b} {" ".join(map(str, rows))} {-1 if rs else 0} {-1 if p else 0} GIVE STEP' for a, b, rows, rs, p in given] + ['MEM OUT-CLOSE']
        Path(d, 'run.fs').write_text('\n'.join(lines) + '\n')
        r = subprocess.run([sigma, 'emu/sega/tests/replay.fs', '-e', f'INCLUDE {d}/run.fs', '-e', 'BYE'], capture_output=True, text=True)
        out = [x for x in r.stdout.splitlines() if '=' in x or 'stopped' in x]
        for n, (cart, kind, given, loop, pal) in enumerate(plan):
            m = Machine(cart, kind, pal, profile); m.loop_pc = loop
            data = Path(d, f'{n}.out').read_bytes() if Path(d, f'{n}.out').exists() else b''
            wrong = ''; at = 0
            for f, (a, b, rows, rs, p) in enumerate(given):
                m.pad_a, m.pad_b, m.keys, m.reset = a, b, rows, rs; m.reads = []
                if p: m.nmi_at = min(m.nmi_at, m.t)
                try: picture = m.frame()
                except ValueError as x: wrong = f'model: {x}'; break
                line = out.pop(0) if out else 'nothing'
                reads, _, state = line.partition('= ')
                try: got = [int(v) for v in state.split()]; got_reads = [int(v) for v in reads.split()]
                except ValueError: wrong = f'picture {f}: Forth printed {line[:100]!r}'; break
                if got_reads != m.reads:
                    k2 = next((i for i in range(min(len(got_reads or []), len(m.reads))) if got_reads[i] != m.reads[i]), 0)
                    wrong = f'picture {f}: IN read {k2} of {len(m.reads)}: {(got_reads or [line])[k2:k2 + 6]} not {m.reads[k2:k2 + 6]}'
                elif got != m.state(): wrong = f'picture {f}: state {got} not {m.state()}'
                elif data[at:at + len(picture)] != picture:
                    k2 = next(i for i in range(len(picture)) if at + i >= len(data) or data[at + i] != picture[i])
                    if at + k2 >= len(data): wrong = f'picture {f}: truncated output at byte {k2}'
                    elif k2 < 256 * m.display_lines: wrong = f'picture {f}: dot {k2 % 256},{k2 // 256} is {data[at + k2]} not {picture[k2]}'
                    else: wrong = f'picture {f}: sample {(k2 - 256 * m.display_lines) // 2} of {m.made} differs'
                if wrong: break
                at += len(picture)
            if not wrong:
                ram = data[at:at + 8192]; size = len(m.ram)
                if ram[:size] != bytes(m.ram): wrong = 'RAM at the end'
                elif data[at + 8192:at + 8192 + 16384] != bytes(m.vram): wrong = 'VRAM at the end'
                elif list(data[at + 24576:at + 24592]) != m.regs: wrong = f'registers {list(data[at + 24576:at + 24592])} not {m.regs}'
                elif data[at + 24592:at + 24624] != bytes(m.cram): wrong = 'CRAM at the end'
                elif data[at + 24624:at + 57392] != bytes(m.cart_ram): wrong = 'cartridge RAM at the end'
                elif len(data) != at + 57392: wrong = 'unexpected binary output length'
            if m.loops > 1: rounds += 1
            if wrong:
                bad += 1; text.append(f'seed {seed} program {n} ({("SG-1000", "SC-3000", "Mark III")[kind]}): {wrong}')
                if r.stderr: text.append(r.stderr[-300:])
                break    # the lines of the later programs no longer fit
    return bad, text, rounds


def main():
    sigma = str(Path(sys.argv[1]).resolve()); programs = int(sys.argv[2]) if len(sys.argv) > 2 else 64
    seed = int(sys.argv[3]) if len(sys.argv) > 3 else 1; pictures = int(sys.argv[4]) if len(sys.argv) > 4 else 6
    profile = int(sys.argv[5]) if len(sys.argv) > 5 else 0
    if profile not in (0, 4, 5, 9, 10, 11):
        raise ValueError('profile must be 0/4/5 (compat or VDP experiment) or 9/10/11 (held-bus experiment)')
    per = 8; jobs = [(sigma, seed * 1000 + k, min(per, programs - k * per), pictures, profile) for k in range((programs + per - 1) // per)]
    bad = 0; rounds = 0
    with ThreadPoolExecutor(8) as pool:
        for b, text, k in pool.map(run, jobs):
            bad += b; rounds += k
            for t in text: print(t, flush=True)
    print(f'profile {profile}: {programs} programs of {pictures} pictures, {bad} different; {rounds} went round their loop more than once'); sys.exit(bad != 0)


if __name__ == '__main__': main()
