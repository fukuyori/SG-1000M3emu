\ Copyright (C) 2026 Mitsutaka Okazaki; Copyright (C) 2026 fukuyori
\ MIT license: LICENSES/emu2413.txt. Port of emu2413 cfcf0386c8bc1eba283cd032c5e27e75ee10d94d.
\ This port uses 64-bit cells for the fixed pointer-free ABI and signed shifts.
1 CELLS 8 <> [IF] -24 THROW [THEN]
BASE @ DECIMAL
VOCABULARY YM2413
ALSO YM2413 DEFINITIONS
INCLUDE emu/sega/ym2413-data.fs
INCLUDE emu/sega/ym2413-regs.fs
INCLUDE emu/sega/ym2413-core.fs
PREVIOUS DEFINITIONS BASE !
