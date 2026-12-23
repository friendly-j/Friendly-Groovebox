// SPDX-License-Identifier: GPL-3.0-only
// Run one variation per process for identical initial FX and transport state.
#include <assert.h>
#define audio_peak_us 0
#include "host.inc"
#include "chain_simple.c"
int main(int argc,char **argv){
    assert(argc==2);
    ui_power_on();frame();track_select(3);
    unsigned p=ROOM_START+atoi(argv[1]);assert(p<NELEM(DRUM_PRESETS));
    host_drums(TSEL);
    assert(groove_room()==DK_STUDIO_DRY);
    apply_preset(p);assert(TSEL->p[P_E0]==DK_STUDIO_DRY);
    unsigned s=SMP_SHOWN-1;
    unsigned char *slot=(unsigned char *)host_slots+s*SMP_USER_SIZE;
    FILE *h=fopen("LiveRoom/LiveRoom.hdr","rb"),*a=fopen("LiveRoom/LiveRoom.bin","rb");assert(h&&a);
    assert(fread(slot,1,sizeof(smp_user_hdr_t),h)==sizeof(smp_user_hdr_t));
    size_t bytes=fread(slot+512,1,SMP_USER_SIZE-512,a);
    assert(bytes==((smp_user_hdr_t *)slot)->data_len);
    fclose(h);fclose(a);
    smp_user_scan(s);assert(groove_room()==DK_USR1+s);
    slot[8]='X';assert(groove_room()==DK_STUDIO_DRY);slot[8]='L';
    apply_preset(p);assert(TSEL->p[P_E0]==DK_USR1+s);
    for(int i=0;i<8;i++)assert(drum_user_zone(s,i));
    song.master_q12=3100;song.g[G_BPM]=112;
    int32_t out[CTL*2];int step=0,peak=0;
    for(int t=0;t<5*FS;t+=CTL){
        if(step<32 && t>=step*FS*15/112){
            int j=step%16;
            if(!j || j==6 || j==8 || j==11)trk_note_on(TSEL,36,108);
            if(j==4 || j==12)trk_note_on(TSEL,step==28?39:38,106);
            if(!step)trk_note_on(TSEL,56,62);
            else if(!(j%2))trk_note_on(TSEL,j==14?46:42,j%4?60:72);
            if(step==19)trk_note_on(TSEL,37,62);
            if(step>=29)trk_note_on(TSEL,45,94);
            step++;
        }
        mix_block(out,CTL);
        for(int j=0;j<2*CTL;j++){
            if(abs(out[j])>peak)peak=abs(out[j]);
            int16_t sample=clamp(out[j],-32768,32767);
            fwrite(&sample,2,1,stdout);
        }
    }
    fprintf(stderr,"%s peak %d\n",DRUM_PRESETS[p].name,peak);
    assert(peak>100);
}
