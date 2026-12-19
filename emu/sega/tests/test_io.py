"""Stage4 I/O boundaries with synthetic memory; execute PATH sigma from PowerShell."""
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]


def execute(source):
    with tempfile.TemporaryDirectory(prefix='sega-io-') as folder:
        script = Path(folder) / 'io.fs'
        script.write_text(source + '\n." IO-TEST-DONE" CR BYE\n', encoding='utf-8')
        result = subprocess.run(['sigma', str(script)], cwd=ROOT, capture_output=True,
                                text=True, timeout=90)
    assert result.returncode == 0 and 'IO-TEST-DONE' in result.stdout, result.stdout + result.stderr
    return result.stdout


COMMON = '''INCLUDE emu/sega/sega.fs
ALSO Z80 ALSO SEGA DEFINITIONS DECIMAL
VARIABLE CHECKS 0 CHECKS !
: EXPECT ( flag -- ) 1 CHECKS +! 0= IF -4999 THROW THEN ;
: SETUP ( model -- ) CART-CLEAR CART 49152 118 FILL 2 KIND ! MODEL-ID !
 FALSE PAL? ! 1 MAPPER-KIND ! MACHINE-START ;
: READ-ZERO 0 READ DROP ;
: READ-RAM $C100 READ DROP ;
: READ-PAD $DC IN-NOW DROP ;
: READ-LOW 0 IN-NOW DROP ;
: READ-SEGA-RAM $8000 READ DROP ;
: READ-CM-RAM $A000 READ DROP ;
: WRAM-CODE ( -- )
 $F3 WRAM $100 + C! $3E WRAM $101 + C! $E8 WRAM $102 + C!
 $D3 WRAM $103 + C! $3E WRAM $104 + C! $76 WRAM $105 + C! ;
: ROM-CODE ( -- )
 $F3 CART C! $3E CART 1+ C! $B8 CART 2 + C!
 $D3 CART 3 + C! $3E CART 4 + C! $76 CART 5 + C! ;
'''


def main():
    lines = [COMMON]
    for model in (0, 4, 5):
        lines.append(f'''." LEGACY model={model}" CR {model} SETUP
MEMORY-CONTROL @ 0= EXPECT $C000 READ 0= EXPECT
$FC MEMORY-CONTROL! $0000 READ 118 = EXPECT
91 $C100 WRITE $C100 READ 91 = EXPECT
0 IN-NOW 255 = EXPECT $DC IN-NOW 255 = EXPECT
''')
    for model in (6, 7, 8):
        disable = ("$AC MEMORY-CONTROL! ' READ-PAD CATCH -4625 = EXPECT" if model != 8 else
                   ": JP-DISABLE $AC MEMORY-CONTROL! ; ' JP-DISABLE CATCH -4626 = EXPECT MEMORY-CONTROL @ $A8 = EXPECT")
        peripheral_control = '$A8' if model == 8 else '$AC'
        lines.append(f'''." STRICT model={model}" CR {model} SETUP
MEMORY-CONTROL @ $A8 = EXPECT $C000 READ $A8 = EXPECT
R.SP @ $DFF0 = EXPECT BOOT-KIND @ 2 = EXPECT
' READ-LOW CATCH -4625 = EXPECT
91 $C100 WRITE 93 CART-RAM C!
$E8 MEMORY-CONTROL! ' READ-ZERO CATCH -4625 = EXPECT
66 0 WRITE CART C@ 118 = EXPECT
MAP-SLOTS ' READ-ZERO CATCH -4625 = EXPECT
$A8 MEMORY-CONTROL! 0 READ 118 = EXPECT
$B8 MEMORY-CONTROL! ' READ-RAM CATCH -4625 = EXPECT
73 $C100 WRITE WRAM $100 + C@ 91 = EXPECT
$A8 MEMORY-CONTROL! $E100 READ 91 = EXPECT
{disable}
$A8 MEMORY-CONTROL! $DC IN-NOW 255 = EXPECT
{peripheral_control} MEMORY-CONTROL! $92 $7F OUT-NOW VOLUMES @ 2 = EXPECT
7 $BF OUT-NOW $87 $BF OUT-NOW 7 R@V 7 = EXPECT
$7E IN-NOW DROP $7F IN-NOW DROP
$A8 MEMORY-CONTROL!
$E8 MEMORY-CONTROL! 3 $FFFF WRITE MAPPER 3 + C@ 2 = EXPECT
MAP-SLOTS ' READ-ZERO CATCH -4625 = EXPECT
$A8 MEMORY-CONTROL! BANKS 2 CELLS + @ 2 = EXPECT
$B8 MEMORY-CONTROL! 2 $FFFD WRITE MAPPER 1+ C@ 2 = EXPECT
WRAM $1FFD + C@ 0= EXPECT
$A8 MEMORY-CONTROL!
''')
        # Both new late and JP have no reset switch; early export does.
        lines.append(f'''-1 RESET-BUTTON ! $DD IN-NOW 16 AND {0 if model == 6 else 16} = EXPECT
0 RESET-BUTTON !
$A8 MEMORY-CONTROL! WRAM-CODE $C100 R.PC ! 100 RUN
MEMORY-CONTROL @ $E8 = EXPECT HALTED @ 0<> EXPECT
$A8 MEMORY-CONTROL! ROM-CODE 0 R.PC ! 0 HALTED ! 200 RUN
MEMORY-CONTROL @ $B8 = EXPECT HALTED @ 0<> EXPECT
''')
        # Independent direction/output truth table for both TH pins, no peripherals.
        for control in (255, 0, 15, 240, 85, 170, 221, 119):
            th1_input = bool(control & 2)
            th2_input = bool(control & 8)
            th1 = th1_input or (model != 8 and bool(control & 32))
            th2 = th2_input or (model != 8 and bool(control & 128))
            expected = int(th1) * 64 + int(th2) * 128
            lines.append(f'$A8 MEMORY-CONTROL! {control} IO-CONTROL! $DD IN-NOW 192 AND {expected} = EXPECT\n')
        for mapper in (2, 3):
            lines.append(f'''." CM model={model} mapper={mapper}" CR
{model} SETUP {mapper} MAPPER-KIND ! MACHINE-START
$E8 MEMORY-CONTROL! 3 $0000 WRITE 4 $4000 WRITE 5 $8000 WRITE
MAPPER 1+ C@ 0= EXPECT MAPPER 2 + C@ 1 = EXPECT MAPPER 3 + C@ 0= EXPECT
MAP-SLOTS ' READ-ZERO CATCH -4625 = EXPECT
$A8 MEMORY-CONTROL! BANKS @ 0= EXPECT BANKS CELL+ @ 1 = EXPECT
''')
        # The base-RAM enable does not disconnect cartridge RAM; the cartridge
        # enable disconnects both its ROM and its selected RAM backing.
        lines.append(f'''{model} SETUP
8 $FFFC WRITE 71 $8000 WRITE $8000 READ 71 = EXPECT
$B8 MEMORY-CONTROL! $8000 READ 71 = EXPECT
73 $8000 WRITE $8000 READ 73 = EXPECT
$E8 MEMORY-CONTROL! ' READ-SEGA-RAM CATCH -4625 = EXPECT
99 $8000 WRITE CART-RAM C@ 73 = EXPECT
MAP-SLOTS ' READ-SEGA-RAM CATCH -4625 = EXPECT
$A8 MEMORY-CONTROL! $8000 READ 73 = EXPECT
0 CART-RAM-USED ! MEMORY-REMAP CART-RAM-USED @ 0= EXPECT
{model} SETUP 3 MAPPER-KIND ! MACHINE-START
129 $4000 WRITE 79 $A000 WRITE $A000 READ 79 = EXPECT
$B8 MEMORY-CONTROL! 81 $A000 WRITE $A000 READ 81 = EXPECT
$E8 MEMORY-CONTROL! ' READ-CM-RAM CATCH -4625 = EXPECT
99 $A000 WRITE CART-RAM C@ 81 = EXPECT
MAP-SLOTS ' READ-CM-RAM CATCH -4625 = EXPECT
$A8 MEMORY-CONTROL! $A000 READ 81 = EXPECT
''')
        for port in range(64):
            if port & 1:
                expected = 245 if model != 8 or port == 63 else 255
                lines.append(f'$A8 MEMORY-CONTROL! 255 IO-CONTROL! 245 {port} OUT-NOW IO-CONTROL @ {expected} = EXPECT\n')
            else:
                expected = 232 if model != 8 or port == 62 else 168
                lines.append(f'$A8 MEMORY-CONTROL! 232 {port} OUT-NOW MEMORY-CONTROL @ {expected} = EXPECT\n')
        # Exact JP pad ports documented by the primary source; export mirrors all.
        for port in (0xC0, 0xC1, 0xDC, 0xDD):
            lines.append(f'$A8 MEMORY-CONTROL! 255 IO-CONTROL! 0 RESET-BUTTON ! {port} IN-NOW 255 = EXPECT\n')
        for port in (0xC2, 0xC3, 0xDE, 0xDF):
            if model == 8:
                lines.append(f': UNUSED-{port} {port} IN-NOW DROP ; \' UNUSED-{port} CATCH -4625 = EXPECT\n')
            else:
                lines.append(f'{port} IN-NOW 255 = EXPECT\n')
    lines.append('CHECKS @ . CR')
    print(execute(''.join(lines)), end='')


if __name__ == '__main__':
    main()
