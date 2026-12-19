"""Hand-derived digital data-bus expectations for generated Z80 programs.

Run from PowerShell: python emu/sega/tests/test_bus.py (uses PATH sigma).
This checks the specified bus-latch approximation, not physical bus noise.
"""
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
COMMON = '''INCLUDE emu/sega/sega.fs
ALSO Z80 ALSO SEGA DEFINITIONS DECIMAL
VARIABLE CHECKS 0 CHECKS !
: EXPECT 1 CHECKS +! 0= IF -4999 THROW THEN ;
VARIABLE OBSERVED VARIABLE FETCHES VARIABLE FETCH-SUM
: ECHO-IN DROP DATA-BUS @ ;
: WATCH-OUT DROP DROP DATA-BUS @ OBSERVED ! ;
: OPEN-READ DROP DATA-BUS @ ;
: CHANGING-READ DROP IO-CYCLE @ FETCH-SUM +! 1 FETCHES +! FETCHES @ ;
: WATCH-WRITE 2DROP DATA-BUS @ OBSERVED ! ;
: WATCH-CONTEND DROP FETCHES @ 0= IF DATA-BUS @ OBSERVED ! THEN 1 FETCHES +! ;
: CHANGING-CONTEND DROP RAM $2000 + DUP C@ 1+ SWAP C! ;
: SETUP BUS-RESET PORTS-RESET POWER-ON RAM 65536 ERASE
 0 OBSERVED ! 0 FETCHES ! 0 FETCH-SUM !
 ['] ECHO-IN PORT-IN-XT ! ['] WATCH-OUT PORT-OUT-XT ! ;
: STEP CYCLES @ 1+ RUN ;
'''


def execute(source):
    with tempfile.TemporaryDirectory(prefix='sega-bus-') as folder:
        script = Path(folder) / 'check.fs'
        script.write_text(COMMON + source + '\nCHECKS @ . CR ." BUS-TEST-DONE" CR BYE\n', encoding='utf-8')
        r = subprocess.run(['sigma', str(script)], cwd=ROOT, capture_output=True, text=True, timeout=90)
    assert r.returncode == 0 and 'BUS-TEST-DONE' in r.stdout, r.stdout + r.stderr
    return r.stdout


def main():
    cases = [
        ('NOP', '00', '', 0, 4, 1),
        ('immediate', '3E42', '', 0x42, 7, 1),
        ('DD', 'DD213412', '', 0x12, 14, 2),
        ('FD', 'FD213412', '', 0x12, 14, 2),
        ('CB', 'CB00', '', 0, 8, 2),
        ('ED', 'ED44', '', 0x44, 8, 2),
        ('DDCB', 'DDCB017E', '$2000 R.IX ! $A5 RAM $2001 + C!', 0xA5, 20, 2),
        ('FDCB', 'FDCB017E', '$2000 R.IY ! $A5 RAM $2001 + C!', 0xA5, 20, 2),
        ('RMW', 'CB06', '$2000 R.HL ! $81 RAM $2000 + C!', 3, 15, 2),
        ('LDHL', '7E', '$1234 R.HL ! $A6 RAM $1234 + C!', 0xA6, 7, 1),
        ('LDnn-open', '3A0030', "['] OPEN-READ IO-READ-XT ! 48 1 MAP-IO", 0x30, 13, 1),
        ('LDHL-open', '7E', "$3000 R.HL ! ['] OPEN-READ IO-READ-XT ! 48 1 MAP-IO", 0x7E, 7, 1),
        ('INC-open', '34', "$3000 R.HL ! ['] OPEN-READ IO-READ-XT ! ['] WATCH-WRITE IO-WRITE-XT ! 48 1 MAP-IO", 0x35, 11, 1),
        ('IN-C', 'ED78', '', 0x78, 12, 2),
        ('IN-n', 'DB00', '', 0, 11, 1),
        ('OUT-n', 'D300', '$66 R.A !', 0x66, 11, 1),
        ('OUT-C', 'ED79', '$66 R.A !', 0x66, 12, 2),
        ('PUSH', 'C5', '$1234 R.BC !', 0x34, 11, 1),
        ('POP', 'C1', '$C100 R.SP ! $12 RAM $C100 + C! $34 RAM $C101 + C!', 0x34, 10, 1),
        ('LDIR', 'EDB0', '$2000 R.HL ! $3000 R.DE ! 1 R.BC ! $A5 RAM $2000 + C!', 0xA5, 16, 2),
        ('INIR', 'EDB2', '$2000 R.HL ! $0100 R.BC !', 0xB2, 16, 2),
        ('OTIR', 'EDB3', '$2000 R.HL ! $0100 R.BC ! $A6 RAM $2000 + C!', 0xA6, 16, 2),
    ]
    lines = []
    for label, code, setup, value, cycles, refresh in cases:
        writes = ' '.join(f'{byte} RAM {index} + C!' for index, byte in enumerate(bytes.fromhex(code)))
        lines.append(f'''." CASE {label}" CR SETUP {writes}
{setup.replace("[']", "'")} STEP
DATA-BUS @ {value} = EXPECT CYCLES @ {cycles} = EXPECT R-REG {refresh} = EXPECT
''')
        if label.startswith('OUT') or label == 'INC-open':
            lines.append(f'OBSERVED @ {value} = EXPECT\n')
    lines.append('''SETUP DATA-BUS @ 255 = EXPECT 73 DATA-BUS ! RESET DATA-BUS @ 73 = EXPECT
99 RAM $2000 + C! $2000 READ DROP 77 $2000 WRITE DATA-BUS @ 73 = EXPECT
$2000 5 IDLE DATA-BUS @ 73 = EXPECT
SETUP 66 DATA-BUS ! 0 HALTED ! $2000 R.PC ! 12 HALT-STEPS
DATA-BUS @ 0= EXPECT CYCLES @ 12 = EXPECT R-REG 3 = EXPECT R.PC @ $2000 = EXPECT
SETUP ' CHANGING-READ IO-READ-XT ! 32 1 MAP-IO $2000 R.PC ! 12 HALT-STEPS
FETCHES @ 3 = EXPECT DATA-BUS @ 3 = EXPECT CYCLES @ 12 = EXPECT R-REG 3 = EXPECT
FETCH-SUM @ 15 = EXPECT
SETUP ' WATCH-CONTEND CONTEND-XT ! 1 CONTEND-PAGES $20 + C!
$A5 RAM $2000 + C! $2000 R.PC ! 66 DATA-BUS ! 12 HALT-STEPS
DATA-BUS @ $A5 = EXPECT CYCLES @ 12 = EXPECT R-REG 3 = EXPECT
SETUP ' CHANGING-CONTEND CONTEND-XT ! 1 CONTEND-PAGES $20 + C!
$2000 R.PC ! 12 HALT-STEPS DATA-BUS @ 3 = EXPECT CYCLES @ 12 = EXPECT R-REG 3 = EXPECT
SETUP ' WATCH-WRITE IO-WRITE-XT ! 48 1 MAP-IO $166 $3000 WR
DATA-BUS @ $66 = EXPECT OBSERVED @ $66 = EXPECT
''')
    for im, ack, pc, final in ((0, 0xCF, 8, 0x34), (1, 0x42, 56, 0x34), (2, 0x10, 0x5678, 0x56)):
        lines.append(f'''SETUP {im} R.IM ! {ack} BUS-BYTE ! $1234 R.PC ! $C100 R.SP !
' WATCH-CONTEND CONTEND-XT ! 1 CONTEND-PAGES $C0 + C!
0 R.I ! $78 RAM $10 + C! $56 RAM $11 + C!
TAKE-INT OBSERVED @ {ack} = EXPECT R.PC @ {pc} = EXPECT DATA-BUS @ {final} = EXPECT
''')
    # NMI must read the ignored opcode before stack pushes.
    lines.append('''SETUP $1234 R.PC ! $A6 RAM $1234 + C! $C100 R.SP !
' WATCH-CONTEND CONTEND-XT ! 1 CONTEND-PAGES $C0 + C!
TAKE-NMI OBSERVED @ $A6 = EXPECT DATA-BUS @ $34 = EXPECT R.PC @ 102 = EXPECT
''')
    for model in (9, 10, 11):
        for code, expected in (('ED78', 0x78), ('DB00', 0)):
            writes = ' '.join(f'{v} WRAM {0x100+i} + C!' for i, v in enumerate(bytes.fromhex(code)))
            lines.append(f'''CART-CLEAR 2 KIND ! {model} MODEL-ID ! MACHINE-START
{writes} $C100 R.PC ! STEP R.A @ {expected} = EXPECT DATA-BUS @ {expected} = EXPECT
''')
        lines.append(f'''CART-CLEAR 2 KIND ! {model} MODEL-ID ! MACHINE-START
$E8 MEMORY-CONTROL! $3A WRAM $100 + C! 0 WRAM $101 + C! $30 WRAM $102 + C!
$C100 R.PC ! STEP R.A @ $30 = EXPECT DATA-BUS @ $30 = EXPECT
''')
        # With WRAM disconnected, LD A,(nn) reads its last address-high byte;
        # LD A,(HL) reads its last opcode. A discarded write still drives A.
        lines.append(f'''." WRAM-disconnect model={model}" CR
CART-CLEAR 2 KIND ! {model} MODEL-ID ! MACHINE-START
$3A CART C! 0 CART 1+ C! $C1 CART 2 + C!
79 WRAM $100 + C! $B8 MEMORY-CONTROL! STEP
R.A @ $C1 = EXPECT DATA-BUS @ $C1 = EXPECT
CART-CLEAR 2 KIND ! {model} MODEL-ID ! MACHINE-START
$7E CART C! $C100 R.HL ! $B8 MEMORY-CONTROL! STEP
R.A @ $7E = EXPECT DATA-BUS @ $7E = EXPECT
CART-CLEAR 2 KIND ! {model} MODEL-ID ! MACHINE-START
$77 CART C! $C100 R.HL ! $66 R.A ! 79 WRAM $100 + C!
$B8 MEMORY-CONTROL! STEP DATA-BUS @ $66 = EXPECT
WRAM $100 + C@ 79 = EXPECT $A8 MEMORY-CONTROL! $C100 READ 79 = EXPECT
''')
        if model != 11:
            for port in (0xDC, 0xDD):
                for code, expected in ((bytes((0xED, 0x78)), 0x78), (bytes((0xDB, port)), port)):
                    writes = ' '.join(f'{v} CART {i} + C!' for i, v in enumerate(code))
                    lines.append(f'''CART-CLEAR 2 KIND ! {model} MODEL-ID ! MACHINE-START
{writes} {port} R.BC ! 0 R.A ! $AC MEMORY-CONTROL! STEP
R.A @ {expected} = EXPECT DATA-BUS @ {expected} = EXPECT
''')
        else:
            for code, expected in ((bytes((0xED, 0x78)), 0x78), (bytes((0xDB, 0xFF)), 0xFF)):
                writes = ' '.join(f'{v} CART {i} + C!' for i, v in enumerate(code))
                lines.append(f'''CART-CLEAR 2 KIND ! 11 MODEL-ID ! MACHINE-START
{writes} $FF R.BC ! 0 R.A ! STEP
R.A @ {expected} = EXPECT DATA-BUS @ {expected} = EXPECT
''')
            lines.append('''CART-CLEAR 2 KIND ! 11 MODEL-ID ! MACHINE-START
$D3 CART C! $3E CART 1+ C! $AC R.A !
: JP-BAD-OUT STEP ; ' JP-BAD-OUT CATCH -4626 = EXPECT
MEMORY-CONTROL @ $A8 = EXPECT DATA-BUS @ $AC = EXPECT
WRAM C@ $A8 = EXPECT 0 READ $D3 = EXPECT
''')
    print(execute(''.join(lines)), end='')


if __name__ == '__main__':
    main()
