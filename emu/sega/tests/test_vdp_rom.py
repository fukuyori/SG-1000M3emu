"""Original diagnostic ROMs: CPU-driven 192/224/PAL240 rendering and state replay.

Uses PATH sigma. Generates its own Z80 code/data, no commercial or third-party
ROMs. Check every visible pixel against a separate expected tile pattern and a
sprite whose Y=$D0 must terminate in 192 lines but draw in extended modes.
--output DIR retains generated ROMs, PNGs and traces; otherwise use a temp dir.
"""
import argparse
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
COLOURS = (0, 3, 12, 48, 21)


def cartridge(height):
    code = bytearray((0xF3, 0x31, 0xF0, 0xDF))  # DI; LD SP,$DFF0

    def out(port, value):
        code.extend((0x3E, value, 0xD3, port))

    def register(index, value):
        out(0xBF, value)
        out(0xBF, 0x80 | index)

    def block(address, values, cram=False):
        out(0xBF, address & 255)
        out(0xBF, (address >> 8) | (0xC0 if cram else 0x40))
        for value in values:
            out(0xBE, value)

    register(1, 0)  # keep display disabled while building VRAM
    for index, value in enumerate((4 if height == 192 else 6, 0, 14, 255, 7, 127, 3, 0, 0, 0, 255)):
        if index != 1:
            register(index, value)
    palette = list(COLOURS) + [0] * 27
    palette[21] = 63
    block(0, palette, cram=True)
    # Tiles 0..3 have solid colours 1..4; tile4 is sprite colour5.
    block(0, [255 if colour & (1 << plane) else 0
              for colour in (1, 2, 3, 4, 5) for _ in range(8) for plane in range(4)])
    names = 0x3800 if height == 192 else 0x3700
    block(names, [value for row in range(32) for column in range(32)
                  for value in ((row + column) % 4, 0)])
    block(0x3F00, [208] + [240] * 63)
    block(0x3F80, [120, 4] + [0] * 126)
    # Non-silent PSG output makes restored PCM continuity observable.
    for value in (0x84, 0x10, 0x92):
        out(0x7F, value)
    register(1, {192: 0x40, 224: 0x50, 240: 0x48}[height])
    code.extend((0x18, 0xFE))  # JR $: preserve the prepared picture
    assert len(code) < 32768
    return bytes(code) + bytes(32768 - len(code))


def expected_picture(height):
    picture = bytearray(COLOURS[1 + ((y // 8 + x // 8) % 4)]
                        for y in range(height) for x in range(256))
    if height > 192:
        for y in range(209, 217):
            picture[y * 256 + 120:y * 256 + 128] = bytes([63]) * 8
    return bytes(picture)


def verify(folder, model=5):
    checks = 0
    for pal, height in ((False, 192), (False, 224), (True, 192), (True, 224), (True, 240)):
        name = f'{"pal" if pal else "ntsc"}-{height}'
        game = folder / f'{name}.sms'
        game.write_bytes(cartridge(height))
        state, pixels = folder / f'{name}.state', folder / f'{name}.pixels'
        trace, png, script = (folder / f'{name}.{suffix}' for suffix in ('trace', 'png', 'fs'))
        common = f''': NO-PLAY-START ;
INCLUDE emu/sega/play.fs
ALSO AUDIO ALSO GRAPHICS ALSO EXTENSION ALSO Z80 ALSO SEGA DEFINITIONS DECIMAL
: ASSERT 0= IF -4999 THROW THEN ;
: GO 0 ?DO FRAME LOOP ;
: RECORD ( file -- ) >R STATE-AREA PARTS-OUT
 STATE-AREA PARTS-SIZE @ R@ WRITE-FILE THROW
 SAMPLES SAMPLE# @ 2* R> WRITE-FILE THROW ;
: TRACE S" {trace.as_posix()}" W/O BIN CREATE-FILE THROW >R
 8 0 DO FRAME R@ RECORD LOOP R> CLOSE-FILE THROW ;
: PICTURE
 DISPLAY-LINES @ {height} = ASSERT
 S" {pixels.as_posix()}" W/O BIN CREATE-FILE THROW >R
 PIXELS PICTURE-BYTES R@ WRITE-FILE THROW R> CLOSE-FILE THROW
 256 DISPLAY-LINES @ GFX-INIT DRAW-PICTURE S" {png.as_posix()}" SAVE-PNG ;
CHOICES-RESET S" {game.as_posix()}" LOAD-GAME
{model} MODEL-ID ! {-int(pal)} PAL? ! MACHINE-START
S" {state.as_posix()}" DUP STATE-FILE# ! STATE-FILE SWAP MOVE
'''

        def run(code):
            script.write_text(common + code + '\nDEPTH 0= ASSERT ." VDP-ROM-DONE" CR BYE\n', encoding='utf-8')
            result = subprocess.run(['sigma', str(script)], cwd=ROOT, capture_output=True,
                                    text=True, timeout=60)
            assert result.returncode == 0 and 'VDP-ROM-DONE' in result.stdout, (
                name, result.returncode, result.stdout, result.stderr)
            assert pixels.read_bytes() == expected_picture(height), f'{name}: picture differs'
            result_trace = trace.read_bytes()
            assert len(result_trace) > 8 * 61440
            return result_trace

        expected = run('4 GO PICTURE STATE-SAVE TRACE')
        checks += 1
        assert expected == run('4 GO STATE-SAVE 3 GO STATE-LOAD PICTURE TRACE'), f'{name}: same-process restore'
        checks += 1
        assert expected == run('STATE-LOAD PICTURE TRACE'), f'{name}: new-process restore'
        checks += 1
    print(f'model {model}: {checks} CPU-driven VDP ROM pixel/state scenarios, 0 wrong')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, help='retain generated ROMs, PNGs and traces here')
    parser.add_argument('--model', type=int, choices=(5, 7), default=5,
                        help='internal VDP experiment 5 (default) or I/O-control experiment 7')
    args = parser.parse_args()
    output = args.output
    if output:
        output = output.resolve()
        output.mkdir(parents=True, exist_ok=True)
        verify(output, args.model)
    else:
        with tempfile.TemporaryDirectory(prefix='sms-vdp-rom-') as temporary:
            verify(Path(temporary), args.model)


if __name__ == '__main__':
    main()
