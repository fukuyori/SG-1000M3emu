"""Current FM state continuation, defensive candidate validation and real v4 migration."""
from pathlib import Path
import struct
import subprocess
import tempfile
from test_state_compat import archive_revision
ROOT=Path(__file__).resolve().parents[3]

def main():
    count=0
    with tempfile.TemporaryDirectory(prefix='sega-fm-state-') as folder:
        base=Path(folder);script=base/'check.fs';state=base/'generated.state';dump=base/'parts.bin'
        common=f'''INCLUDE emu/sega/sega.fs
INCLUDE emu/sega/cartridge.fs
INCLUDE emu/sega/state.fs
ALSO YM2413 ALSO EXTENSION ALSO Z80 ALSO SEGA DEFINITIONS DECIMAL
: ASSERT 0= IF -4999 THROW THEN ;
CART-CLEAR CART 49152 ERASE $F3 CART C! $18 CART 1+ C! $FE CART 2 + C!
2 KIND !
S" {state.as_posix()}" DUP STATE-FILE# ! STATE-FILE SWAP MOVE
: REG! $F0 OUT-NOW $F1 OUT-NOW ;
: TONE $85 $7F OUT-NOW 2 $7F OUT-NOW $90 $7F OUT-NOW
 FM-KIND @ IF $10 $30 REG! $AD $10 REG! $19 $20 REG! 1 $F2 OUT-NOW THEN ;
VARIABLE PCM-HASH
: GO $CBF29CE484222325 PCM-HASH ! 0 ?DO FRAME
 SAMPLES SAMPLE# @ 2* BOUNDS ?DO PCM-HASH @ I C@ XOR $100000001B3 * PCM-HASH ! LOOP LOOP ;
: TRACE ." PCM " PCM-HASH @ . CR ;
: DUMP STATE-AREA PARTS-OUT S" {dump.as_posix()}" W/O BIN CREATE-FILE THROW >R
 STATE-AREA PARTS-SIZE @ R@ WRITE-FILE THROW R> CLOSE-FILE THROW ;
'''
        def run(code,prefix=common,cwd=ROOT):
            script.write_text(prefix+code+'\n." FM-STATE-DONE" CR BYE\n',encoding='utf8')
            r=subprocess.run(['sigma',str(script)],cwd=cwd,capture_output=True,text=True,timeout=60)
            assert r.returncode==0 and 'FM-STATE-DONE' in r.stdout,r.stdout+r.stderr
            return [s for s in r.stdout.splitlines() if s.startswith('PCM ')]
        for model in (12,13,14,15):
            for mapper in (1,2,3):
                setup=f'{model} MODEL-ID ! {mapper} MAPPER-KIND ! MACHINE-START TONE\n'
                pcm=run(setup+'7 GO STATE-SAVE 8 GO DUMP TRACE');expected=dump.read_bytes()
                assert struct.unpack_from('<Q',state.read_bytes(),10)[0]==6
                assert run(setup+'STATE-LOAD 8 GO DUMP TRACE')==pcm
                assert dump.read_bytes()==expected,(model,mapper,'new')
                assert run(setup+'3 GO STATE-LOAD 8 GO DUMP TRACE')==pcm
                assert dump.read_bytes()==expected,(model,mapper,'same');count+=2
        # Corrupt fields are selected by live layout offsets, never hard-coded FM offsets.
        setup='13 MODEL-ID ! 1 MAPPER-KIND ! MACHINE-START TONE\n'
        run(setup+'7 GO STATE-SAVE');valid=state.read_bytes()
        offsets=base/'offsets.txt'
        locations=['IO-FM-CONTROL','IO-SYNC-COUNT','IO-SYNC-AT','YM-STATE','AUDIO-AT','AUDIO-PSG-AT','AUDIO-FM-AT','AUDIO-END','AUDIO-SUM','AUDIO-PSG-HOLD','AUDIO-FM-HOLD']
        code=f'S" {offsets.as_posix()}" W/O CREATE-FILE THROW >R\n'
        for name in locations:
            code+=f'STATE-AREA {name} STATE-ITEM STATE-AREA - 0 <# #S #> R@ WRITE-FILE THROW S"  " R@ WRITE-FILE THROW\n'
        run(setup+code+'R> CLOSE-FILE THROW')
        off=dict(zip(locations,map(int,offsets.read_text().split())))
        patches=[(off['IO-FM-CONTROL'],4),(off['IO-SYNC-COUNT'],4096),(off['IO-SYNC-AT'],0),
                 (off['AUDIO-AT'],2**63),(off['AUDIO-PSG-AT'],0),(off['AUDIO-FM-AT'],0),
                 (off['AUDIO-END'],0),(off['AUDIO-SUM'],2**63),(off['AUDIO-PSG-HOLD'],999999),(off['AUDIO-FM-HOLD'],32768)]
        ym=off['YM-STATE'];slots=ym+344;patches_at=slots+18*23*8
        # Globals and all index/shift-bearing slot and patch fields.
        patches += [(ym+0*8,256),(ym+3*8,2),(ym+7*8,14)]
        patches += [(slots+field*8,value) for field,value in [(0,18),(1,3),(2,38),(5,524288),(6,1024),(11,5),(15,239),(16,16),(17,16),(18,4),(19,64),(20,128),(21,256),(22,2)]]
        patches += [(patches_at+field*8,value) for field,value in [(0,64),(1,8),(3,16),(8,2),(9,4),(12,2)]]
        for offset,value in patches:
            bad=bytearray(valid);struct.pack_into('<Q',bad,offset,value);state.write_bytes(bad)
            run(setup+'3 GO DUMP');before=dump.read_bytes()
            run(setup+"3 GO ' STATE-LOAD CATCH BAD-STATE = ASSERT DUMP")
            assert dump.read_bytes()==before,('corruption changed state',offset,value);count+=1
        state.write_bytes(valid)
        # New-format identity and length failures remain transactional too.
        for cell in range(13):
            bad=bytearray(valid);struct.pack_into('<Q',bad,10+cell*8,99);state.write_bytes(bad)
            error='BAD-STATE' if cell in (0,1) else 'STATE-OTHER'
            run(setup+'3 GO DUMP');before=dump.read_bytes()
            run(setup+f"3 GO ' STATE-LOAD CATCH {error} = ASSERT DUMP")
            assert dump.read_bytes()==before,('bad header changed FM machine',cell);count+=1
        for bad in (valid[:-1],valid+b'x',b'BAD!'+valid[4:]):
            state.write_bytes(bad)
            run(setup+'3 GO DUMP');before=dump.read_bytes()
            run(setup+"3 GO ' STATE-LOAD CATCH BAD-STATE = ASSERT DUMP")
            assert dump.read_bytes()==before;count+=1
        # Long prefix overshoot can legally leave sync-at beyond one line.
        prefix_code='CART 500 $DD FILL $DB CART 500 + C! $F2 CART 501 + C! $18 CART 502 + C! $FE CART 503 + C!\n'
        overshoot='13 MODEL-ID ! MACHINE-START FRAME-T 1- CYCLES ! FRAME IO-SYNC-AT @ LINE-T > ASSERT STATE-SAVE\n'
        pcm=run(prefix_code+overshoot+'3 GO DUMP TRACE');expected=dump.read_bytes()
        assert run(prefix_code+'13 MODEL-ID ! MACHINE-START STATE-LOAD 3 GO DUMP TRACE')==pcm
        assert dump.read_bytes()==expected;count+=1
        state.write_bytes(valid)
        # Headers from all old formats cannot name a newly introduced model.
        for version,size in ((3,114+119820),(4,114+119828)):
            bad=bytearray(valid[:size]);struct.pack_into('<Q',bad,10,version);state.write_bytes(bad)
            run(setup+"' STATE-LOAD CATCH STATE-LEGACY = ASSERT");count+=1
        for version,header in ((1,58),(2,114)):
            bad=bytearray(valid[:header]+valid[114:114+107524]);struct.pack_into('<Q',bad,10,version);state.write_bytes(bad)
            run(setup+"' STATE-LOAD CATCH STATE-LEGACY = ASSERT");count+=1
        for model,invalid in ((12,1),(14,1),(15,2)):
            selected=f'{model} MODEL-ID ! 1 MAPPER-KIND ! MACHINE-START TONE\n'
            run(selected+'3 GO STATE-SAVE');bad=bytearray(state.read_bytes())
            struct.pack_into('<Q',bad,off['IO-FM-CONTROL'],invalid);state.write_bytes(bad)
            run(selected+'3 GO DUMP');before=dump.read_bytes()
            run(selected+"3 GO ' STATE-LOAD CATCH BAD-STATE = ASSERT DUMP")
            assert dump.read_bytes()==before,('FM0/2 invalid control changed state',model);count+=1
        # Produce actual v4 files with the historical implementation.
        old=base/'v4';archive_revision(old,'4d3d57f')
        old_common=common.replace('ALSO YM2413 ','')
        frozen=common.replace('DUMP STATE-AREA PARTS-OUT','DUMP STATE-AREA V4-PARTS-OUT').replace('STATE-AREA PARTS-SIZE @ R@ WRITE-FILE','STATE-AREA V4-SIZE @ R@ WRITE-FILE')
        for model in (0,4,5,6,7,8,9,10,11):
            for pal in (False,True):
                setup=f'{model} MODEL-ID ! 1 MAPPER-KIND ! {-int(pal)} PAL? ! MACHINE-START\n'
                pcm=run(setup+'3 GO STATE-SAVE 8 GO DUMP TRACE',old_common,old);expected=dump.read_bytes()
                assert struct.unpack_from('<Q',state.read_bytes(),10)[0]==4
                for lead in ('','2 GO '):
                    assert run(setup+lead+'STATE-LOAD 8 GO DUMP TRACE',frozen)==pcm
                    assert dump.read_bytes()==expected,(model,pal,'v4 continuation');count+=1
    print(f'{count} FM continuation/validation/historical-v4 checks, 0 wrong')

if __name__=='__main__': main()
