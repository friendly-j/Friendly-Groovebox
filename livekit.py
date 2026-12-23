# SPDX-License-Identifier: GPL-3.0-only
"""Build an optional USR sample bank from pinned CC0 recordings. No MIDI access."""
import array, hashlib, shutil, struct, subprocess, sys, wave, zlib
from pathlib import Path
from urllib.request import urlopen
sys.path.insert(0,'tools')
import sampleio as sio
import fm1_sample_upload as upload

sources=[
[36,"Kick",0.71,0.86,"Samples/mid/kick/mid_kick_snon_vl4_rr1.flac","4f163e6adb64f2950d7477a49785466d809eaacc"],
[38,"Snare",0.67,0.79,"Samples/mid/snare/mid_snare_center_vl28.flac","6b629c831c277b896bd512db61d0885cb4988dcc"],
[39,"Rimshot",0.58,0.72,"Samples/mid/snare/mid_snare_rimshot_vl9.flac","230a99f4f03b20b30ae97a788ac37441683549e1"],
[42,"ClosedHat",0.29,0.45,"Samples/mid/hh/mid_hh_closed_vl4_rr1.flac","060de699f31d9f1560983b1c15a1ff7ded535b93"],
[46,"OpenHat",1.03,0.46,"Samples/mid/hh/mid_hh_open_vl3_rr1.flac","edb59fd56fefbb80992a33df7e9e4c63213bda4d"],
[45,"HighTom",0.98,0.77,"Samples/mid/htom/mid_htom_center_vl16.flac","e32463d77fc3582f2dd1c47fe1e17480cc24d29e"],
[37,"CrossStick",0.5,0.64,"Samples/mid/snare/mid_snare_crossstick_vl16.flac","ab9f1ac5eb675f5639e5e2b57253058b75968279"],
[56,"Crash",1.98,0.53,"Samples/mid/crash/mid_crash_crash_vl3_rr1.flac","da7899acee1a1d9516a5732a820db08084e83501"]
]
base='https://raw.githubusercontent.com/sfzinstruments/virtuosity_drums/9f04cf9a734527edfbb0a4eee1f674e45bbf71bc/'
out=Path('LiveRoom')
out.mkdir(exist_ok=True)
rate=sio.SLOT_RATE
def write(path,s):
    with wave.open(str(path),'wb') as w:
        w.setparams((1,2,rate,0,'NONE','PCM'))
        w.writeframes(array.array('h',s).tobytes())

def decode(data,n):
    p=i=0
    for j in range(n):
        c=(data[j//2]>>(4*(j&1)))&15
        step=sio.IMA_STEP[i]
        d=(step>>3)+sum(step>>b for b in range(3) if c&(4>>b))
        p=max(-32768,min(32767,p+(-d if c&8 else d)))
        i=max(0,min(88,i+sio.IMA_IDX[c&7]))
        yield p

specs=[]
for note,name,duration,level,path,sha in sources:
    data=urlopen(base+path,timeout=40).read()
    assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==sha
    raw=subprocess.run(['sox','-t','flac','-','-t','s16','-L','-','channels','1','rate','-v',str(rate)],input=data,stdout=subprocess.PIPE,check=True).stdout
    x=array.array('h',raw)
    peak=max(map(abs,x))
    assert peak>50
    start=max(0,next(i for i,v in enumerate(x) if abs(v)>.014*peak)-round(.002*rate))
    s=x[start:start+round(duration*rate)]
    assert len(s)>rate//10
    fade=min(round(rate*.16),len(s)//3)
    y=[round(v*level*32767/peak*min(1,(len(s)-1-i)/fade)) for i,v in enumerate(s)]
    wav=f'{note}-{name}.wav'
    write(out/wav,y)
    specs.append(f'{wav}:{note}:{note}-{note}')
hdr,adp=upload.build('LIVEROOM',[str(out/s) for s in specs])
assert hdr[:4]==b'FSMP' and hdr[6]==8 and len(adp)+512<=0x13000
assert zlib.crc32(adp)==struct.unpack_from('<I',hdr,20)[0]
(out/'LiveRoom.hdr').write_bytes(hdr)
(out/'LiveRoom.bin').write_bytes(adp)
print(len(adp),'ADPCM bytes')
kit={}
for i in range(8):
    off,n,ls,le,inc,root,pred,idx,lo,hi,loop=struct.unpack_from('<5I2h4B',hdr,32+28*i)
    assert lo==hi==root//16 and inc==32768 and not loop and off+(n+1)//2<=len(adp)
    kit[lo]=list(decode(adp[off:],n))
    assert max(map(abs,kit[lo]))>5000
assert sorted(kit)==[36,37,38,39,42,45,46,56]
# Audition the actual compressed bank. Individual hits then four bars at 108 BPM.
demo=[0]*(22*rate)
def hit(at,n,gain):
    start=round(at*rate)
    for i,v in enumerate(kit[n]):demo[start+i]+=round(v*gain)
for i,row in enumerate(sources):hit(i*1.12,row[0],.73)
for b in range(4):
    for j in range(16):
        at=10+(16*b+j)*15/108
        if not j%2:hit(at,46 if j==14 else 42,.46 if j%4 else .66)
        if j in (0,6,8,11):hit(at,36,.78)
        if j in (4,12):hit(at,[37,38,39,38][b],.78)
        if b==3 and j>=13:hit(at,45,.72)
        if j==0 and b in (0,2):hit(at,56,.6)
scale=29200/max(map(abs,demo))
write(out/'Preview.wav',[round(v*scale) for v in demo])
for f in ['LICENSE','tools/sampleio.py','tools/fm1_sample_upload.py']:
    shutil.copy(f,out)
# Restrict the bundled upstream loader to an unambiguous device and empty slot.
p=out/'fm1_sample_upload.py'
s=p.read_text().replace('if "Felucca" in n','if any(a in n.lower() for a in ("felucca","sillage","skiff"))')
s=s.replace('if not outs or not ins:', 'if len(outs)!=1 or len(ins)!=1:').replace('no MIDI port named Felucca:','Need exactly one matching MIDI device,')
s=s.replace('    if link.req(11, [slot])[1]:','''    info=link.req(15, [])
    slots=slot_info(info)
    if info[1]!=80 or not 0<=slot<len(slots) or slots[slot]!=f"USR{slot+1}: empty":
        sys.exit("Choose an available empty 80 KiB slot")
    if input(f"Write {sys.argv[3]} to USR{slot+1}? Type YES to proceed: ")!="YES":
        sys.exit("Cancelled")
    if link.req(11, [slot])[1]:''')
assert 'Choose an available' in s
compile(s,str(p),'exec')
p.write_text(s)
(out/'README.txt').write_text("""LIVE ROOM   /   Friendly Groove

Six-Kits.wav plays the same beat in five-second sections through the FM-1 host mixer.
0s Live Room, 5s Rock Arena, 10s Disco Funk, 15s Jazz Club, 20s Vintage Tape, 25s Big 80s.
Select the named presets in DRUMS after loading LIVEROOM in an empty slot.
Play Preview.wav for the raw samples. The solo hits and four bars use the decoded bank.
This optional bank is separate from the firmware. Studio Dry is already built in.
The WAVs are mono, 22.05 kHz. The .hdr and .bin form a sample slot, never firmware.
Use the DRUM engine, EDIT through to KIT and choose the USR slot you loaded.
The original CLAP and BELL positions play rimshot and crash.

Optional USB MIDI transfer from a Mac with Python 3, after backing up user data.
Connect only one compatible device, close other MIDI apps, open Terminal in this folder.
python3 -m venv .venv
.venv/bin/python -m pip install mido python-rtmidi
.venv/bin/python fm1_sample_upload.py info

Only proceed if the target slot is empty. The Pro has USR1 only. On FM-1 change
the 1 after load to 2 or 3 for another empty slot. Keep power connected throughout.
.venv/bin/python fm1_sample_upload.py load 1 LIVEROOM """+' '.join(specs)+"""

Source recordings by Versilian Studios and Karoryfer Samples, Austin McMahon on drums.
CC0 1.0, https://creativecommons.org/publicdomain/zero/1.0/
Converted to mono, resampled, trimmed, levelled, faded and ADPCM encoded.
The bundled Sillage tools are GPL-3.0-only. The uploader adds empty-slot
and device checks. Physical transfer has not been tested.
"""+'\n'.join(base+row[-2] for row in sources))
