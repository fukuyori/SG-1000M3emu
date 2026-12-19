"""A plain model of the SG-1000, the SC-3000 and the Mark III, written apart from emu/sega/*.fs, for compare_sega.py.

The Z80 knows only the instructions that compare_sega.py puts in its programs; its code comes from the model of
the ZX Spectrum in ForthSigma (emu/zx/tests/zx_model.py), without the wait states; test_model.py checks it against
the public data of SingleStepTests/z80. Everything else is worked out dot by dot, as the files of emu/sega say:
- 262 lines of 228 T-states (PAL: 313, at 3546893 Hz). Line L of the screen (0-191) and its sprites show the VRAM and the registers as they
  are at T-state 228 * L + 32. F is set at T-state 43776. A port is read or written 2 T-states into its I/O cycle.
- The INT line is low while F is set and R1 bit 5 is set; the CPU looks at it at the end of each instruction,
  except just after EI. The NMI (the pause button) is taken at the end of the first instruction after it.
- The Mark III (kind 2): every line L (0-261) has its event at T-state 228 * L + 32, taken one after the other
  before anything later happens: lines 0-191 are drawn (line 0 first takes R9), lines 0-192 count the line
  counter down (from 0 it becomes R10 and the line interrupt is pending), lines 193-261 load it with R10, line
  193 sets the frame flag. INT is low while (frame flag and R1 bit 5) or (pending and R0 bit 4).
- The PSG steps at T-states 16, 32, ... counted from power on; a write at T-state t comes after the steps at t or
  before. Each step belongs to sample T * 48000 // 3579545; a sample is the sum of its steps // (8 * their number),
  made when the first step of the next sample comes. A tone gives + or - its level (+ for a tone of 0 or 1), the
  noise 2 x its level or 0.
"""

FRAME, LINE, F_T = 262 * 228, 228, 192 * 228
NEVER = 1 << 62


def parity(v): return bin(v).count('1') % 2 == 0


def sz53(v): return (v & 0xA8) | (0x40 if v == 0 else 0)


CPU = 3579545
LEVELS = (32767, 26028, 20675, 16422, 13045, 10362, 8231, 6568, 5193, 4125, 3277, 2603, 2067, 1642, 1304, 0)
LEGACY = (0x00, 0x00, 0x08, 0x0C, 0x10, 0x30, 0x01, 0x3C, 0x02, 0x03, 0x05, 0x0F, 0x04, 0x33, 0x15, 0x3F)
VCOUNTERS = {
    (False, 192): [*range(0xDB), *range(0xD5, 0x100)],
    (False, 224): [*range(0xEB), *range(0xE5, 0x100)],
    (True, 192): [*range(0xF3), *range(0xBA, 0x100)],
    (True, 224): [*range(0x100), *range(3), *range(0xCA, 0x100)],
    (True, 240): [*range(0x100), *range(11), *range(0xD2, 0x100)],
}


class Machine:
    def __init__(self, cart, kind=0, pal=False, profile=0):
        kind = int(kind); self.kind = kind; self.sc = kind == 1; self.sms = kind == 2
        self.profile = profile
        self.vdp_kind = (2 if profile in (5, 7, 10) else 3 if profile in (4, 6, 8, 9, 11) else 1) if self.sms else 0
        self.controlled = profile in (6, 7, 8, 9, 10, 11)
        self.bus_hold = profile in (9, 10, 11)
        self.io_kind = profile - (6 if self.bus_hold else 3) if self.controlled else 2
        self.display_lines = 192
        self.pal = pal; self.lines = 313 if pal else 262; self.FRAME = self.lines * LINE; self.CPU = 3546893 if pal else CPU
        self.cart = bytes(cart) + bytes([255]) * max(0, 49152 - len(cart)); self.size = max(len(cart), 16384)
        self.cart_ram = bytearray(32768); self.ram_used = False
        self.ctl = [0, 0, 1, 2]; self.bank = [0, self.bank_of(1), self.bank_of(2)]
        self.ram = bytearray(8192 if self.sms else 2048 if self.sc else 1024)
        self.t = 0; self.frames = 0
        self.data_bus = 255  # digital retention approximation; refresh/idle do not drive data
        self.a = self.f = 0xFF; self.b = self.c = self.d = self.e = self.h = self.l = 0
        self.ix = self.iy = 0; self.sp = 0xDFF0 if self.sms else 0xFFFF;   # the Mark III as after the BIOS of the Master System
        self.pc = 0; self.i = 0; self.r = 0; self.wz = 0
        self.iff1 = self.iff2 = 0; self.im = 0; self.halted = False; self.after_ei = False
        self.nmi_at = NEVER
        self.pad_a = 255; self.pad_b = 15; self.keys = [0xFFF] * 7
        self.latch_a = self.latch_b = self.port_c = 0; self.ppi_in = {'a': True, 'b': True, 'ch': True, 'cl': True}
        self.loops = 0; self.loop_pc = None   # compare_sega.py: how often the program went round
        self.vram = bytearray(16384); self.regs = [0] * 16; self.addr = 0; self.latch = False; self.low = 0
        self.buffer = 0; self.status = 0; self.f_at = F_T; self.drawn = 0
        self.picture = bytearray(256 * 192)
        self.cram = bytearray(32); self.code = 0; self.lc = 0; self.pending = False; self.vs = 0; self.flag = False; self.flag_at = 0; self.pending_at = 0; self.col_at = NEVER; self.ovr_at = NEVER; self.collisions = []   # the times of all collisions not yet read
        self.base = 0; self.made = 0; self.psg_power()
        self.event = 0; self.io = 0xFF; self.memctl = 0xA8 if self.controlled else 0; self.h_latch = 0; self.reset = 0
        if self.controlled: self.ram[0] = 0xA8
        self.reads = []
        self.trace = None; self.port_value = None   # test_model.py

    # ---- registers
    def get16(self, name):
        if name == 'sp': return self.sp
        if name == 'ix': return self.ix
        if name == 'af': return self.a << 8 | self.f
        return getattr(self, name[0]) << 8 | getattr(self, name[1])

    def set16(self, name, v):
        v &= 0xFFFF
        if name == 'sp': self.sp = v
        elif name == 'ix': self.ix = v
        elif name == 'af': self.a, self.f = v >> 8, v & 255
        else: setattr(self, name[0], v >> 8); setattr(self, name[1], v & 255)

    # ---- memory
    def bank_of(self, n):
        count = (self.size + 16383) // 16384; p = 1
        while p < count: p *= 2
        return n % p % count

    def peek(self, address):
        if self.trace is not None: return self.mem[address]
        if self.controlled and (self.memctl & (64 if address < 0xC000 else 16)):
            return self.empty_bus()
        if self.sms and address < 0xC000:
            if address < 0x400: return self.cart[address]
            slot = address >> 14
            if slot == 2 and self.ctl[0] & 8: return self.cart_ram[(self.ctl[0] & 4) << 12 | address & 0x3FFF]
            at = self.bank[slot] * 16384 + (address & 0x3FFF)
            return self.cart[at] if at < len(self.cart) else 255
        if 0x8000 <= address < 0xC000 and self.size <= 32768: return self.cart_ram[address - 0x8000]
        if address < 0xC000: return self.cart[address]
        return self.ram[address % len(self.ram)]

    def poke(self, address, v):
        if self.trace is not None: self.mem[address] = v; return
        cart_connected = not self.controlled or not self.memctl & 64
        ram_connected = not self.controlled or not self.memctl & 16
        if not self.sms and 0x8000 <= address < 0xC000 and self.size <= 32768: self.cart_ram[address - 0x8000] = v
        if self.sms and cart_connected and 0x8000 <= address < 0xC000 and self.ctl[0] & 8: self.cart_ram[(self.ctl[0] & 4) << 12 | address & 0x3FFF] = v
        if address >= 0xC000 and ram_connected: self.ram[address % len(self.ram)] = v
        if self.sms and cart_connected and address >= 0xFFFC:
            k = address - 0xFFFC; self.ctl[k] = v
            if k:
                shift = (0, 0x18, 0x10, 8)[self.ctl[0] & 3]
                self.bank = [self.bank_of(self.ctl[i + 1] + shift) for i in range(3)]
            if self.ctl[0] & 8: self.ram_used = True

    def note(self, *addresses):
        if self.trace is not None: self.trace += addresses

    def m1(self):
        v = self.peek(self.pc); self.note(self.pc, self.pc, self.i << 8 | self.r, self.i << 8 | self.r)
        self.data_bus = v
        self.pc = (self.pc + 1) & 0xFFFF; self.t += 4
        self.r = (self.r & 0x80) | ((self.r + 1) & 0x7F); return v

    def rd(self, address):
        self.t += 3; self.note(address, address, address)
        self.data_bus = self.peek(address); return self.data_bus

    def wr(self, address, v):
        self.t += 3; self.note(address, address, address)
        self.data_bus = v & 255; self.poke(address, v)

    def idle(self, address, n):
        for _ in range(n): self.t += 1; self.note(address)

    def ir(self): return self.i << 8 | ((self.r - 1) & 0x7F) | (self.r & 0x80)

    def imm(self):
        v = self.rd(self.pc); self.pc = (self.pc + 1) & 0xFFFF; return v

    def imm16(self): lo = self.imm(); return self.imm() << 8 | lo

    def push(self, v):
        self.sp = (self.sp - 1) & 0xFFFF; self.wr(self.sp, v >> 8); self.sp = (self.sp - 1) & 0xFFFF; self.wr(self.sp, v & 255)

    def pop(self):
        lo = self.rd(self.sp); self.sp = (self.sp + 1) & 0xFFFF; hi = self.rd(self.sp); self.sp = (self.sp + 1) & 0xFFFF
        return hi << 8 | lo

    # ---- ports: 4 T-states, the access 2 into them
    def io_cycle(self, port, value=None):
        self.note(port, port, port, port)
        at = self.t + 2
        if value is not None: self.data_bus = value & 255
        if self.trace is not None: v = self.port_value
        elif value is None: v = self.port_read(port & 255, at)
        else: self.port_write(port & 255, value, at); v = None
        if value is None: self.data_bus = v
        self.t += 4; return v

    def row(self): return self.port_c & 7

    def port_read(self, p, at):
        if self.sms: return self.sms_read(p, at)
        if p < 0x80: return 255
        if p < 0xC0: return self.vdp_status(at) if p & 1 else self.vdp_data()
        if self.sc:     # the 8255
            k = p & 3; key = self.pad_a | self.pad_b << 8 if self.row() == 7 else self.keys[self.row()]
            if k == 0: return key & 255 if self.ppi_in['a'] else self.latch_a
            if k == 1: return (key >> 8 & 15) | 0x70 if self.ppi_in['b'] else self.latch_b
            if k == 2: return self.port_c | (0xF0 if self.ppi_in['ch'] else 0) | (0x0F if self.ppi_in['cl'] else 0)
            return 255
        return (self.pad_b & 15) | 0xF0 if p & 1 else self.pad_a

    def port_write(self, p, v, at):
        if self.sms: self.sms_write(p, v, at); return
        if 0x40 <= p < 0x80: self.psg_write(v, at); return
        if p < 0x80: return                      # the PSG at $40-$7F: not in this model
        if p < 0xC0:
            if p & 1: self.vdp_control(v, at)
            else: self.vdp_write(v, at)
            return
        if not self.sc: return
        if p & 3 == 0: self.latch_a = v
        elif p & 3 == 1: self.latch_b = v
        elif p & 3 == 2: self.port_c = v
        elif p & 3 == 3:
            if v & 0x80:
                self.ppi_in = {'a': bool(v & 16), 'b': bool(v & 2), 'ch': bool(v & 8), 'cl': bool(v & 1)}
                self.latch_a = self.latch_b = self.port_c = 0
            else:
                bit = 1 << (v >> 1 & 7)
                self.port_c = self.port_c | bit if v & 1 else self.port_c & ~bit

    # ---- the PSG
    def psg_power(self):
        self.tone = [0] * 3; self.vol = [15] * 4; self.cnt = [0] * 4; self.bit = [0] * 4; self.noise = 0; self.chosen = 0
        self.width, self.taps = (16, 9) if self.sms else (15, 3); self.lfsr = 1 << (self.width - 1)
        self.next_tick = 16; self.sample_now = 0; self.acc = 0; self.nacc = 0; self.done = 0; self.samples = []

    def psg_tick(self):
        n = self.next_tick * 48000 // self.CPU
        if n != self.sample_now:
            self.samples.append(self.acc // (self.nacc * 8)); self.done += 1; self.acc = self.nacc = 0; self.sample_now = n
        for i in range(4):
            reload = self.tone[i] if i < 3 else self.tone[2] if self.noise & 3 == 3 else 16 << (self.noise & 3)
            c = self.cnt[i] - 1 if self.cnt[i] else 0
            if c == 0:
                c = reload; self.bit[i] ^= 1
                if i == 3 and self.bit[3]:
                    fb = bin(self.lfsr & self.taps).count('1') & 1 if self.noise & 4 else self.lfsr & 1
                    self.lfsr = self.lfsr >> 1 | fb << (self.width - 1)
            self.cnt[i] = c
        v = sum(LEVELS[self.vol[i]] * (1 if self.tone[i] < 2 or self.bit[i] else -1) for i in range(3))
        self.acc += v + (2 * LEVELS[self.vol[3]] if self.lfsr & 1 else 0); self.nacc += 1; self.next_tick += 16

    def psg_to(self, at):
        while self.next_tick <= self.base + at: self.psg_tick()

    def psg_write(self, v, at):
        self.psg_to(at)
        if v & 0x80: self.chosen = v >> 4 & 7
        ch, volume = self.chosen >> 1, self.chosen & 1
        if volume: self.vol[ch] = v & 15
        elif ch == 3: self.noise = v & 7; self.lfsr = 1 << (self.width - 1)
        elif v & 0x80: self.tone[ch] = self.tone[ch] & 0x3F0 | v & 15
        else: self.tone[ch] = (v & 63) << 4 | self.tone[ch] & 15

    # ---- the ports of the Mark III
    def empty_bus(self):
        if self.bus_hold: return self.data_bus
        raise ValueError('unconnected bus is unsupported in this experiment')

    def th(self):
        a = 1 if self.io & 2 else self.io >> 5 & 1
        b = 1 if self.io & 8 else self.io >> 7 & 1
        return a, b

    def v_of(self, line):
        """Counter sequences from the specification, independent of core arithmetic."""
        return VCOUNTERS[self.pal, self.display_lines][line]

    def mode4(self):
        r = self.regs
        return bool(self.sms and r[0] & 4 and
                    (not r[1] & 16 or self.vdp_kind == 2 and r[0] & 2))

    def frame_start(self):
        height = 192
        if self.vdp_kind == 2 and self.regs[0] & 4:
            bits = (bool(self.regs[0] & 2), bool(self.regs[1] & 8), bool(self.regs[1] & 16))
            height = {(True, False, True): 224, (True, True, False): 240}.get(bits, 192)
        if height == 240 and not self.pal:
            raise ValueError('NTSC 240-line mode is unsupported')
        self.display_lines = height
        # Keep the overlapping part of the previous picture when a late write
        # leaves a line untouched; buffer capacity and displayed area differ.
        self.picture = (self.picture + bytearray(256 * height))[:256 * height]

    def sms_read(self, p, at):
        p &= 255
        if p < 0x40: return self.empty_bus() if self.controlled else 255
        if p < 0x80:
            if p & 1: return self.h_latch
            return self.v_of((at - 32) // LINE % self.lines)
        if p < 0xC0: return self.vdp_status(at) if p & 1 else self.vdp_data()
        if self.controlled and self.io_kind == 5 and p not in (0xC0, 0xC1, 0xDC, 0xDD):
            return self.empty_bus()
        if self.controlled and self.memctl & 4:
            if self.io_kind == 5: raise ValueError('Japanese I/O-disable polarity is unsupported')
            return self.empty_bus()
        if p & 1:
            v = self.pad_b & 15
            if not self.io & 4: v = v & ~8 | (8 if self.io & 0x40 else 0)
            a, b = self.th()
            if self.controlled and self.io_kind == 5:
                a, b = int(bool(self.io & 2)), int(bool(self.io & 8))
            reset = 16 if self.controlled and self.io_kind in (4, 5) else 0 if self.reset else 16
            return v | reset | 32 | a << 6 | b << 7
        v = self.pad_a
        if not self.io & 1: v = v & ~32 | (32 if self.io & 0x10 else 0)
        return v

    def sms_write(self, p, v, at):
        p &= 255
        if p < 0x40:
            if self.controlled and self.io_kind == 5 and p not in (0x3E, 0x3F): return
            if p & 1:
                before = self.th(); self.io = v
                if any(n and not b for n, b in zip(self.th(), before)):   # a TH from 0 to 1
                    h = ((at - 48) % LINE * 3 + 2) // 4        # 3 steps in 4 T-states, 0 at T-state 48 of the line
                    self.h_latch = h if h <= 0x93 else h - 0x94 + 0xE9
            else:
                if self.controlled and self.io_kind == 5 and v & 4:
                    raise ValueError('Japanese I/O-disable polarity is unsupported')
                self.memctl = v
        elif p < 0x80: self.psg_write(v, at)
        elif p < 0xC0:
            if p & 1: self.vdp_control(v, at)
            else: self.vdp_write(v, at)

    # ---- the VDP
    def f_set(self, at): return self.flag if self.sms else at >= self.f_at

    def int_line(self):
        if self.sms:
            self.events_to(self.t)
            return bool(self.regs[1] & 0x20 and self.flag and self.t >= self.flag_at + 2       # the interrupts come 2 and 3 T-states late
                        or self.regs[0] & 0x10 and self.pending and self.t >= self.pending_at + 3)
        return self.regs[1] & 0x20 and self.f_set(self.t)

    def vdp_status(self, at):
        if self.sms:
            self.events_to(at); v = (0x80 if self.flag else 0) | self.status
            if self.col_at <= at: v |= 0x20; self.collisions = [c for c in self.collisions if c > at]; self.col_at = min(self.collisions, default=NEVER)
            if self.ovr_at <= at: v |= 0x40; self.ovr_at = NEVER
            self.flag = False; self.pending = False; self.latch = False; self.status &= 0x1F; return v
        self.draw_to(at); v = (0x80 if self.f_set(at) else 0) | self.status; self.latch = False
        if self.f_set(at): self.f_at = F_T if at < F_T else F_T + self.FRAME
        self.status &= 0x1F; return v

    def vdp_data(self):
        self.latch = False; v = self.buffer; self.buffer = self.vram[self.addr]; self.addr = (self.addr + 1) & 0x3FFF; return v

    def vdp_write(self, v, at):
        self.latch = False; self.draw_to(at)
        if self.sms and self.code == 3: self.cram[self.addr & 31] = v
        else: self.vram[self.addr] = v
        self.buffer = v; self.addr = (self.addr + 1) & 0x3FFF

    def vdp_control(self, v, at):
        if not self.latch:
            self.low = v; self.addr = (self.addr & 0x3F00) | v; self.latch = True; return
        self.latch = False
        if self.sms:
            self.addr = (v & 0x3F) << 8 | self.low; self.code = v >> 6
            if self.code == 0: self.buffer = self.vram[self.addr]; self.addr = (self.addr + 1) & 0x3FFF
            elif self.code == 2:
                self.draw_to(at)
                if v & 15 < 11: self.regs[v & 15] = self.low
            return
        if v & 0x80: self.draw_to(at); self.regs[v & 7] = self.low; return
        self.addr = (v & 0x3F) << 8 | self.low
        if not v & 0x40: self.buffer = self.vram[self.addr]; self.addr = (self.addr + 1) & 0x3FFF

    def draw_to(self, at):
        if self.sms: self.events_to(at); return
        while self.drawn < self.display_lines and self.drawn * LINE + 32 <= at:
            self.draw_line(self.drawn); self.drawn += 1

    def events_to(self, at):
        while self.event < self.lines and self.event * LINE + 32 <= at:
            n = self.event
            if n < self.display_lines:
                if n == 0: self.vs = self.regs[9]
                r = self.regs
                if self.mode4(): self.mode4_line(n)
                else:
                    self.draw_line(n)
                    for x in range(256): self.picture[n * 256 + x] = LEGACY[self.picture[n * 256 + x]]
            if n <= self.display_lines:
                if self.lc == 0:
                    self.lc = self.regs[10]
                    if not self.pending: self.pending = True; self.pending_at = n * LINE + 32
                else: self.lc -= 1
            else: self.lc = self.regs[10]
            r = self.regs
            if n >= self.display_lines and self.mode4() and r[1] & 0x40: self.sprites4(self.v_of(n), n, None, None, border=True)
            if n == self.display_lines + 1 and not self.flag: self.flag = True; self.flag_at = n * LINE + 32
            self.event += 1

    def mode4_line(self, line):
        r = self.regs; vram = self.vram; back = 16 + (r[7] & 15)
        colour = [back] * 256; front = [False] * 256
        if r[1] & 0x40:
            hs = 0 if r[0] & 0x40 and line < 16 else r[8]
            for x in range(256):
                if x < hs % 8: continue
                column = (x - hs % 8) // 8          # the column drawn, 0-31
                y = line if r[0] & 0x80 and column >= 24 else (line + self.vs) % (224 if self.display_lines == 192 else 256)
                bx = (x - hs) % 256
                row = y // 8 if self.vdp_kind == 2 or r[2] & 1 else y // 8 % 16
                names = (r[2] & 14) * 1024 if self.display_lines == 192 else (r[2] & 12) * 1024 + 0x700
                at = names + row * 64 + bx // 8 * 2
                word = vram[at] | vram[at + 1] << 8
                fy = 7 - y % 8 if word & 0x400 else y % 8
                fx = 7 - bx % 8 if word & 0x200 else bx % 8
                base = (word & 511) * 32 + fy * 4
                def pattern_address(k):
                    a = base + k
                    if self.vdp_kind == 3:
                        # Gate each address wire independently, using R3 for
                        # planes 0/1 and R4 for planes 2/3.
                        first, register = (6, r[3]) if k < 2 else (11, r[4])
                        for bit in range(first, 14):
                            if not register & (1 << (bit - first)): a &= ~(1 << bit)
                    return a
                c = sum((vram[pattern_address(k)] >> (7 - fx) & 1) << k for k in range(4))
                colour[x] = c + (16 if word & 0x800 else 0)
                front[x] = bool(word & 0x1000) and c != 0
            self.sprites4(line, line, colour, front)
            if r[0] & 0x20: colour[:8] = [back] * 8
        else:
            colour = [back] * 256; self.sprites4(line, line, None, None, unshown=True)
        self.picture[line * 256:line * 256 + 256] = bytes(self.cram[c] & 63 for c in colour)

    def sprites4(self, v, line, colour, front, border=False, unshown=False):
        """The sprites on line v of mode 4, drawn into colour. A line of the border only collides; with the display
        off they only overflow. The overflow is due at the T-state of the line, a collision 24 after the line and
        2/3 of a T-state for each dot."""
        r = self.regs; vram = self.vram; at = line * LINE + 32
        sa = (r[5] >> 1 & 63) * 256; height = (16 if r[1] & 2 else 8) * (2 if r[1] & 1 else 1); on = []
        for i in range(64):
            y = vram[sa + i]
            if y == 208 and self.display_lines == 192: break
            if 0 <= (v - y - 1) % 256 < height:
                if len(on) == 8:
                    if not border: self.ovr_at = min(self.ovr_at, at)
                    break
                on.append(i)
        if unshown: return
        taken = set()
        for k, i in enumerate(on):
            row = (v - vram[sa + i] - 1) % 256 // (2 if r[1] & 1 else 1)
            xa = sa + (128 if self.vdp_kind == 2 or r[5] & 1 else 0) + 2 * i
            x0 = vram[xa] - (8 if r[0] & 8 else 0); name = vram[xa + 1]
            if r[1] & 2: name &= 0xFE
            base = (0x2000 if r[6] & 4 else 0) + name * 32 + row * 4
            if self.vdp_kind == 3:
                if not r[6] & 1: base &= ~0x800
                if not r[6] & 2: base &= ~0x1000
            wide = 2 if r[1] & 1 and (self.vdp_kind == 2 or k < len(on) - 4) else 1
            for d in range(8 * wide):
                c = sum((vram[base + j] >> (7 - d // wide) & 1) << j for j in range(4))
                x = x0 + d
                if c == 0 or not 0 <= x < 256: continue
                if x in taken: self.collisions.append(at + 24 + x * 2 // 3); self.col_at = min(self.col_at, at + 24 + x * 2 // 3); continue
                taken.add(x)
                if colour is not None and not front[x]: colour[x] = 16 + c

    def draw_line(self, line):
        r = self.regs; vram = self.vram; bd = r[7] & 15; out = [bd] * 256
        shown = lambda c: c if c else bd
        if r[1] & 0x40:
            pn = (r[2] & 15) * 1024; pg = (r[4] & 7) * 2048; ct = r[3] * 64
            if r[1] & 0x10:      # text, or bars with M3
                tc = r[7] >> 4
                for x in range(8, 248):
                    k, d = divmod(x - 8, 6)
                    if r[1] & 8: out[x] = shown(tc) if d < 4 else bd
                    else:
                        p = vram[(pg + vram[(pn + line // 8 * 40 + k) & 16383] * 8 + line % 8) & 16383]
                        out[x] = shown(tc) if p >> (7 - d) & 1 else bd
            else:
                for x in range(256):
                    name = vram[pn + line // 8 * 32 + x // 8]
                    if r[1] & 8:     # multicolour: the high 4 bits on the left
                        byte = vram[pg + name * 8 + line // 8 % 4 * 2 + line // 4 % 2]
                        out[x] = shown(byte >> 4 if x % 8 < 4 else byte & 15); continue
                    if r[0] & 2:     # Graphics II
                        name += line // 64 * 256
                        pa = (r[4] & 4) << 11 | ((name >> 8) & (r[4] & 3)) << 11 | (name & 255) << 3 | line & 7
                        ca = (r[3] & 0x80) << 6 | ((name >> 3) & (r[3] & 0x7F)) << 6 | (name & 7) << 3 | line & 7
                        p, c = vram[pa], vram[ca]
                    else: p, c = vram[pg + name * 8 + line % 8], vram[ct + name // 8]
                    out[x] = shown(c >> 4 if p >> (7 - x % 8) & 1 else c & 15)
                self.sprites(line, out)
        self.picture[line * 256:line * 256 + 256] = bytes(out)

    def sprites(self, line, out):
        r = self.regs; vram = self.vram; sa = (r[5] & 0x7F) * 128; mag = r[1] & 1; big = r[1] & 2
        height = (16 if big else 8) << mag; on = []; fifth = None; stop = 31
        for i in range(32):
            y = vram[sa + 4 * i]
            if y == 208: stop = i; break
            if (line - y - 1) & 255 < height:
                if len(on) == 4: fifth = i; break
                on.append(i)
        if fifth is not None:
            if not self.status & 0x40 and not self.f_set(line * LINE + 32): self.status = self.status & 0x20 | 0x40 | fifth
        elif not self.status & 0x40: self.status = self.status & 0x20 | stop
        seen = {}; drawn = set()
        for i in on:
            y, x, name, attr = vram[sa + 4 * i:sa + 4 * i + 4]
            if attr & 0x80: x -= 32
            row = ((line - y - 1) & 255) >> mag; sg = (r[6] & 7) * 2048
            if big: name &= 0xFC
            bits = vram[sg + name * 8 + row] << 8 | (vram[sg + name * 8 + row + 16] if big else 0)
            for k in range((16 if big else 8) << mag):
                if not bits >> (15 - (k >> mag)) & 1: continue
                px = x + k
                if px in seen: self.status |= 0x20
                seen[px] = True
                if attr & 15 and px not in drawn and 0 <= px < 256: out[px] = attr & 15; drawn.add(px)

    # ---- flags
    def inc8(self, v):
        r = (v + 1) & 255; self.f = (self.f & 1) | sz53(r) | (0x10 if r & 15 == 0 else 0) | (4 if r == 0x80 else 0); return r

    def dec8(self, v):
        r = (v - 1) & 255; self.f = (self.f & 1) | sz53(r) | (0x10 if r & 15 == 15 else 0) | (4 if r == 0x7F else 0) | 2; return r

    def alu(self, op, n):
        a = self.a
        if op in (0, 1, 2, 3, 7):      # ADD ADC SUB SBC CP
            c = self.f & 1 if op in (1, 3) else 0
            if op in (0, 1):
                r = a + n + c; h = (a & 15) + (n & 15) + c > 15; v = (~(a ^ n) & (a ^ r) & 0x80) != 0; nf = 0
            else:
                r = a - n - c; h = (a & 15) - (n & 15) - c < 0; v = ((a ^ n) & (a ^ r) & 0x80) != 0; nf = 2
            res = r & 255
            f = sz53(res) | (0x10 if h else 0) | (4 if v else 0) | nf | (1 if r & 0x100 else 0)
            if op == 7: f = (f & ~0x28) | (n & 0x28)
            else: self.a = res
            self.f = f
        else:
            res = {4: a & n, 5: a ^ n, 6: a | n}[op]; self.a = res
            self.f = sz53(res) | (4 if parity(res) else 0) | (0x10 if op == 4 else 0)

    # ---- instructions: compare_sega.py uses only these
    def reg8(self, r):
        return self.rd(self.get16('hl')) if r == 6 else getattr(self, 'bcdehl_a'[r])

    def step(self):
        op = self.m1()
        if op == 0x00: return
        if op & 0xC7 == 0x06 and op != 0x36: setattr(self, 'bcdehl_a'[op >> 3], self.imm()); return
        if op in (0x01, 0x11, 0x21, 0x31): self.set16(['bc', 'de', 'hl', 'sp'][op >> 4], self.imm16()); return
        if op == 0x36: n = self.imm(); self.wr(self.get16('hl'), n); return
        if 0x40 <= op < 0x80 and op != 0x76:
            src, dst = op & 7, op >> 3 & 7
            if dst == 6: self.wr(self.get16('hl'), getattr(self, 'bcdehl_a'[src])); return
            setattr(self, 'bcdehl_a'[dst], self.reg8(src)); return
        if op == 0x3A: nn = self.imm16(); self.a = self.rd(nn); self.wz = (nn + 1) & 0xFFFF; return
        if op == 0x32: nn = self.imm16(); self.wr(nn, self.a); self.wz = self.a << 8 | ((nn + 1) & 255); return
        if op in (0x03, 0x13, 0x23, 0x0B, 0x1B, 0x2B):
            self.idle(self.ir(), 2); name = ['bc', 'de', 'hl'][op >> 4 & 3]
            self.set16(name, self.get16(name) + (1 if op & 8 == 0 else -1)); return
        if op & 0xC7 in (0x04, 0x05) and op not in (0x34, 0x35):
            name = 'bcdehl_a'[op >> 3]; setattr(self, name, (self.inc8 if op & 1 == 0 else self.dec8)(getattr(self, name))); return
        if op in (0x34, 0x35):
            hl = self.get16('hl'); v = self.rd(hl); self.idle(hl, 1); self.wr(hl, self.inc8(v) if op == 0x34 else self.dec8(v)); return
        if 0x80 <= op < 0xC0: self.alu(op >> 3 & 7, self.reg8(op & 7)); return
        if op & 0xC7 == 0xC6: self.alu(op >> 3 & 7, self.imm()); return
        if op == 0xD3:
            n = self.imm(); port = self.a << 8 | n; self.wz = self.a << 8 | ((n + 1) & 255); self.io_cycle(port, self.a); return
        if op == 0xDB:
            n = self.imm(); port = self.a << 8 | n; self.wz = (port + 1) & 0xFFFF; self.a = self.io_cycle(port); self.reads.append(self.a); return
        if op == 0x18: self.jr(True); return
        if op in (0x20, 0x28, 0x30, 0x38):
            cond = [not self.f & 64, self.f & 64, not self.f & 1, self.f & 1][op >> 3 & 3]; self.jr(cond); return
        if op == 0x10:
            self.idle(self.ir(), 1); self.b = (self.b - 1) & 255; self.jr(self.b != 0); return
        if op == 0xC3: self.pc = self.wz = self.imm16(); return
        if op == 0xCD:
            nn = self.imm16(); self.idle((self.pc - 1) & 0xFFFF, 1); self.push(self.pc); self.pc = self.wz = nn; return
        if op == 0xC9: self.pc = self.wz = self.pop(); return
        if op in (0xC5, 0xD5, 0xE5, 0xF5): self.idle(self.ir(), 1); self.push(self.get16(['bc', 'de', 'hl', 'af'][op >> 4 & 3])); return
        if op in (0xC1, 0xD1, 0xE1, 0xF1): self.set16(['bc', 'de', 'hl', 'af'][op >> 4 & 3], self.pop()); return
        if op == 0xE3:
            lo = self.rd(self.sp); hi = self.rd((self.sp + 1) & 0xFFFF); self.idle((self.sp + 1) & 0xFFFF, 1)
            self.wr((self.sp + 1) & 0xFFFF, self.h); self.wr(self.sp, self.l); self.idle(self.sp, 2)
            self.h, self.l = hi, lo; self.wz = hi << 8 | lo; return
        if op == 0xF3: self.iff1 = self.iff2 = 0; return
        if op == 0xFB: self.iff1 = self.iff2 = 1; self.after_ei = True; return
        if op == 0x76: self.halted = True; return
        if op == 0xCB:
            op2 = self.m1(); bit = 1 << (op2 >> 3 & 7)
            if op2 & 0xC0 != 0x40: raise ValueError(f'CB {op2:02X}')
            if op2 & 7 == 6:
                hl = self.get16('hl'); v = self.rd(hl); self.idle(hl, 1); xy = self.wz >> 8
            else: v = getattr(self, 'bcdehl_a'[op2 & 7]); xy = v
            z = v & bit == 0
            self.f = (self.f & 1) | 0x10 | (0x44 if z else 0) | (0x80 if bit == 0x80 and not z else 0) | (xy & 0x28); return
        if op == 0xDD:
            op2 = self.m1()
            if op2 == 0x21: self.ix = self.imm16(); return
            if op2 == 0x7E:
                d = self.imm(); self.idle((self.pc - 1) & 0xFFFF, 5); address = (self.ix + (d ^ 0x80) - 0x80) & 0xFFFF
                self.wz = address; self.a = self.rd(address); return
            raise ValueError(f'DD {op2:02X}')
        if op == 0xED:
            op2 = self.m1()
            if op2 == 0x78:
                bc = self.get16('bc'); self.wz = (bc + 1) & 0xFFFF; v = self.io_cycle(bc); self.a = v; self.reads.append(v)
                self.f = (self.f & 1) | sz53(v) | (4 if parity(v) else 0); return
            if op2 == 0x79: bc = self.get16('bc'); self.wz = (bc + 1) & 0xFFFF; self.io_cycle(bc, self.a); return
            if op2 == 0x47: self.idle(self.ir(), 1); self.i = self.a; return
            if op2 in (0x56, 0x5E): self.im = 1 if op2 == 0x56 else 2; return
            if op2 == 0x45: self.iff1 = self.iff2; self.pc = self.wz = self.pop(); return     # RETN
            if op2 in (0xA0, 0xB0):
                hl, de = self.get16('hl'), self.get16('de'); v = self.rd(hl); self.wr(de, v); self.idle(de, 2)
                n = (v + self.a) & 255; bc = (self.get16('bc') - 1) & 0xFFFF; self.set16('bc', bc)
                self.f = (self.f & 0xC1) | (n & 8) | (n & 2) << 4 | (4 if bc else 0)
                self.set16('hl', hl + 1); self.set16('de', de + 1)
                if op2 == 0xB0 and bc:
                    self.idle(de, 5); self.pc = (self.pc - 2) & 0xFFFF; self.wz = (self.pc + 1) & 0xFFFF
                    self.f = (self.f & 0xD7) | (self.pc >> 8 & 0x28)
                return
            raise ValueError(f'ED {op2:02X}')
        raise ValueError(f'{op:02X} at {self.pc - 1:04X}')

    def jr(self, cond):
        d = self.imm()
        if cond:
            self.idle((self.pc - 1) & 0xFFFF, 5); self.pc = self.wz = (self.pc + (d ^ 0x80) - 0x80) & 0xFFFF

    def interrupt(self):
        self.halted = False; self.iff1 = self.iff2 = 0; self.r = (self.r & 0x80) | ((self.r + 1) & 0x7F); self.t += 7
        self.data_bus = 255  # the Sega interrupt acknowledge input, separate from retained data
        self.push(self.pc)
        if self.im == 2:
            v = self.i << 8 | 0xFF; lo = self.rd(v); hi = self.rd((v + 1) & 0xFFFF); self.pc = hi << 8 | lo
        else: self.pc = 0x38
        self.wz = self.pc

    def nmi(self):
        """An opcode fetch whose byte is not used, one more T-state, the push."""
        self.nmi_at = NEVER; self.after_ei = False; self.m1(); self.pc = (self.pc - 1) & 0xFFFF; self.iff1 = 0; self.t += 1
        self.halted = False; self.push(self.pc); self.pc = self.wz = 0x66

    # ---- one picture
    def frame(self):
        self.frame_start()
        while self.t < self.FRAME:
            if self.t >= self.nmi_at: self.nmi(); continue
            if self.iff1 and self.int_line() and not self.after_ei: self.after_ei = False; self.interrupt(); continue
            self.after_ei = False
            if self.halted:
                until = min(self.FRAME, self.nmi_at, self.f_at if self.iff1 and self.regs[1] & 0x20 else NEVER)
                self.data_bus = self.peek(self.pc)  # M1 repeats at PC without incrementing it
                n = 1 if self.sms else max(1, (until - self.t + 3) // 4); self.t += 4 * n; self.r = (self.r & 0x80) | ((self.r + n) & 0x7F)
                continue
            if self.pc == self.loop_pc: self.loops += 1
            self.step()
        self.draw_to(self.FRAME); self.drawn = 0; self.event = 0; self.psg_to(self.FRAME); self.base += self.FRAME
        self.t -= self.FRAME; self.f_at -= self.FRAME; self.frames += 1; self.flag_at -= self.FRAME; self.pending_at -= self.FRAME
        if self.col_at < NEVER: self.col_at -= self.FRAME
        self.collisions = [c - self.FRAME for c in self.collisions]
        if self.ovr_at < NEVER: self.ovr_at -= self.FRAME
        sound = b''.join((s & 0xFFFF).to_bytes(2, 'little') for s in self.samples); self.made = len(self.samples); self.samples = []
        return bytes(self.picture) + sound

    def state(self):
        mode = 0x80 | (16 if self.ppi_in['a'] else 0) | (2 if self.ppi_in['b'] else 0) | (8 if self.ppi_in['ch'] else 0) | (1 if self.ppi_in['cl'] else 0)
        return ([self.pc, self.sp, self.a, self.f, self.get16('bc'), self.get16('de'), self.get16('hl'), self.ix, self.i, self.r, self.iff1, self.im, self.wz, self.t,
                self.addr, -1 if self.latch else 0, self.buffer, self.status, (self.flag_at if self.flag else (self.display_lines + 1) * LINE + 32) if self.sms else self.f_at, self.port_c, self.latch_a, self.latch_b, mode, self.low,
                self.code, self.lc, -1 if self.pending else 0, self.vs, self.io, self.h_latch, self.memctl, self.col_at, self.ovr_at]
                + self.tone + [x for i in range(4) for x in (self.vol[i], self.cnt[i], self.bit[i])]
                + [self.noise, self.lfsr, self.chosen, self.next_tick - self.base, -((self.done + 1) * self.CPU // -48000) - self.base,
                   self.acc, self.nacc, self.done % 48000, self.made] + self.ctl + self.bank + [-1 if self.ram_used else 0, self.display_lines, self.data_bus])
