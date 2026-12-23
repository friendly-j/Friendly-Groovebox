# SPDX-License-Identifier: GPL-3.0-only
"""Host only. Run in a disposable overlay checkout beside generated LiveRoom files."""
from pathlib import Path
import subprocess, tempfile, wave
root=Path(__file__).resolve().parent
# The MCU maps flash slots relative to a 32-bit array base. Use host RAM
# explicitly for this test, keeping the actual ADPCM decoder unchanged.
with tempfile.TemporaryDirectory() as td:
    d=Path(td)
    for name,expr in [('eng_sample','z->off + (*pos >> 1)'),('eng_slice','g->off + (rel >> 1)')]:
        f=Path('firmware/src/'+name+'.c')
        s=f.read_text()
        a='SMP_DATA['+expr+']'
        assert s.count(a)==1
        f.write_text(s.replace(a,'('+expr+' < sizeof SMP_DATA ? '+a+' : ((uint8_t *)host_slots)[('+expr+')-(uint32_t)((uintptr_t)host_slots-(uintptr_t)SMP_DATA)])'))
    for board in ('fm1','smk37'):
        test=Path('tests/ui_test.c' if board=='fm1' else 'tests/smk_ui_test.c')
        (d/'host.inc').write_text(test.read_text().replace('int main(void)','int upstream_main(void)'))
        flag='-DGROOVE_HOST=1' if board=='fm1' else '-DBOARD_SMK37=1'
        subprocess.run(['clang','-w','-std=gnu11',flag,'-DFELUCCA_CDC=0','-I'+td,'-Itests','-Igenerated','-Ifirmware/src','-Ifirmware/hal',root/'audition.c','-lm','-o',d/'play'],check=True)
        clips=[subprocess.check_output([d/'play',str(i)]) for i in range(6)]
        assert len(set(clips))==6
        if board=='fm1':
            with wave.open('LiveRoom/Six-Kits.wav','wb') as w:
                w.setparams((2,2,44100,0,'NONE','PCM'))
                for clip in clips:w.writeframes(clip[:44100*5*4])
