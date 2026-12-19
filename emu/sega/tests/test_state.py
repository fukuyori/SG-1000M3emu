"""Every VARIABLE, 2VARIABLE, CREATE and VALUE of the machine is named in emu/sega/state.fs: as one of its parts, or
in its list of what is left out. Run from the repository root: python3 emu/sega/tests/test_state.py"""
import re, sys

FILES = ['emu/6502/bus.fs', 'emu/z80/cpu.fs', 'emu/sega/profiles.fs', 'emu/sega/io.fs', 'emu/sega/tms9918.fs', 'emu/sega/mode4.fs', 'emu/sega/psg.fs',
         'emu/sega/sega.fs', 'emu/sega/cartridge.fs', 'emu/sega/fm-audio.fs', 'emu/sega/ym2413-data.fs', 'emu/sega/ym2413-regs.fs', 'emu/sega/ym2413-core.fs']
DEFINING = re.compile(r'(?:^|\s)(?:VARIABLE|2VARIABLE|CREATE|VALUE)\s+(\S+)')

def names(path):
    found = []
    for line in open(path, encoding='utf-8'):
        line = line.split(' \\ ')[0] if not line.startswith('\\') else ''
        found += DEFINING.findall(line)
    return found

NOT_DATA = {'IMMEDIATE'}  # CREATE IMMEDIATE inside the defining word TEXT: of cpu.fs
state = open('emu/sega/state.fs', encoding='utf-8').read()
words = {w.rstrip(',.;)') for w in state.split()}
missing = [(f, n) for f in FILES for n in names(f) if n not in NOT_DATA and n not in words and n.upper() not in words]
for f, n in missing:
    print(f'{f}: {n} is not in state.fs')
print(f'{sum(len(names(f)) for f in FILES)} names, {len(missing)} missing')
sys.exit(1 if missing else 0)
