// SPDX-License-Identifier: GPL-3.0-only
#include <assert.h>
#define audio_peak_us 0
#include "host.inc"
#include "chain_simple.c"
static void dial(unsigned role,int s){
    host_enc[panel.enc[role]]+=s*panel.dir[role];
    frame();
}
static void capture(const char *board,const char *view){
    if(!getenv("GROOVE_CAPTURE"))return;
    char file[80];
    snprintf(file,sizeof file,"%s-%s.rgb565",board,view);
    FILE *f=fopen(file,"wb");assert(f);
    assert(fwrite(host_screen,1,sizeof host_screen,f)==sizeof host_screen);
    fclose(f);
}
static void mode_hold(void){
    uint32_t bit=1u<<panel.btn[B_LFO];
    int before=groove_advanced;
    fm1_in.buttons|=bit;host_pressed|=bit;frame();
    frames(1472);assert(groove_advanced==before);
    frames(64);assert(groove_advanced!=before);
    frames(3200);assert(groove_advanced!=before);
    fm1_in.buttons&=~bit;frame();assert(groove_advanced!=before);
}
static void mode_test(const char *board){
    assert(!groove_advanced && groove_tabs()==3);
    press(B_LFO);assert(!ui.home && cur_page()->graph==GR_LFO);
    press(B_HOME);assert(ui.home);
    uint32_t key=1u<<panel.btn[B_LFO];
    fm1_in.buttons=key;host_pressed=key;frame();dial(EN_K1,1);
    frames(3152);fm1_in.buttons=0;frame();frames(2000);
    assert(!groove_advanced && ui.home);
    key=1u<<panel.btn[B_HOME];fm1_in.buttons=key;host_pressed=key;frame();
    frames(3300);fm1_in.buttons=0;frame();assert(ui.menu && !groove_advanced);
    press(B_HOME);assert(!ui.menu && ui.home);
    press(B_GLO);assert(cur_page()->graph==GR_TRK);
    press(B_GLO);assert(cur_page()->graph==GR_GLOBAL);
    press(B_HOME);
    for(unsigned i=0;i<NPAGES;i++)
        if(PAGES[i].graph==GR_SONG || PAGES[i].graph==GR_MOD || (PAGES[i].graph==GR_TRACK_EQ && PAGES[i].id[0]!=P_EQ_G0))assert(!page_visible(i));
    song.playing=1;
    int16_t old=TSEL->p[P_EQ_G0];TSEL->p[P_EQ_G0]=3;
    mode_hold();assert(ui.home && groove_tabs()==MTAB_COUNT && song.playing);
    capture(board,"advanced");
    ui.menu=1;ui.force=1;frame();capture(board,"menu");ui.menu=0;ui.force=1;
    go_page(GR_SONG);assert(!ui.home && cur_page()->graph==GR_SONG);
    ui.menu_sel=MI_RESET;mode_hold();
    assert(ui.home && !ui.menu && song.playing && TSEL->p[P_EQ_G0]==3 && menu_tab()==MTAB_DISPLAY);
    TSEL->p[P_EQ_G0]=old;song.playing=0;
    frames(1600);puts("PASS long LFO, tap, momentary edits, HOME and mode continuity");
}

static void groove_shift_dial(int role,int steps){
    unsigned b=1u<<panel.btn[B_HOME];
    fm1_in.buttons|=b;host_pressed|=b;frame();dial(role,steps);
    fm1_in.buttons&=~b;frame();assert(!ui.menu);
}
#include <math.h>
static double rack_test(int ph,int fl,int cut,int cr,int freq,int use_old){
    int32_t b[CTL];
    double energy=0,error=0;
    ins_t old={0};old.type=IT_CRUSH;
    static track_t ref;
    ref.p[P_IA]=76;ref.p[P_IB]=96;ref.p[P_IC]=64;
    memset(&rack[0],0,sizeof rack[0]);
    int8_t v[4]={ph,fl,cut,cr};
    memcpy(rack_knob[0],v,4);
    for(int i=0;i<500;i++){
        int32_t dry[CTL];
        for(int j=0;j<CTL;j++)dry[j]=b[j]=5000*sin(6.283185307*freq*(i*CTL+j)/44100.);
        if(use_old)ins_drive(&old,&ref,b,CTL,32768);
        else rack_run(0,b,CTL);
        if(i>40)for(int j=0;j<CTL;j++){
            double d=b[j]-dry[j];error+=d*d;energy+=(double)b[j]*b[j];
        }
    }
    return cr?sqrt(error):sqrt(energy);
}
static double clean_response(int freq,int level,int hiss,int rumble,int gate,int rel){
    uint8_t v[4]={hiss,rumble,gate,rel};
    memcpy(clean_knob[4],v,4);memset(&clean_state[4],0,sizeof(clean_t));
    double dry=0,processed=0;
    for(int i=0;i<400;i++){
        int32_t b[CTL];
        for(int j=0;j<CTL;j++){
            b[j]=level*sin(6.283185307*freq*(i*CTL+j)/44100.);
            if(i>=200)dry+=(double)b[j]*b[j];
        }
        clean_run(4,b,CTL);
        if(i>=200)for(int j=0;j<CTL;j++)processed+=(double)b[j]*b[j];
    }
    return sqrt(processed/dry);
}
static void verify_rack(void){
    for(int m=1;m<AE_COUNT;m++)for(int n=0;n<2;n++){
        eq_reset(1);ae_mode[1]=m;
        int32_t buf[CTL];
        for(int i=0;i<800;i++){
            for(int j=0;j<CTL;j++)buf[j]=8000*sin(6.283185307*(n?10000:60)*(i*CTL+j)/44100.);
            track_eq(&trk[1],buf,0,CTL);
        }
        assert(ae[1].lift[n]<-512 && ae[1].lift[!n]>128);
        for(int j=0;j<4;j++)assert(!trk[1].p[P_EQ_G0+j]);
    }
    ae_mode[1]=0;
    int32_t orig[CTL],processed[CTL];
    for(int j=0;j<CTL;j++)orig[j]=processed[j]=j*111-3000;
    track_eq(&trk[1],processed,0,CTL);
    assert(!memcmp(orig,processed,sizeof orig));eq_reset(1);
    puts("PASS adaptive EQ responds to bass and treble, preserves manual gains and bypasses exactly");
    assert(clean_response(1000,5000,0,0,0,0)==1.0);
    assert(clean_response(262,5000,60,12,20,52)>0.95);
    assert(clean_response(10000,5000,60,12,20,52)<0.4);
    assert(clean_response(30,5000,0,100,0,0)<0.3);
    assert(clean_response(1000,20,0,0,80,0)<0.1);
    assert(clean_response(1000,5000,0,0,80,0)>0.99);
    memset(clean_knob,0,sizeof clean_knob);memset(clean_state,0,sizeof clean_state);
    puts("PASS bypass, middle C, high-frequency attenuation, low cut and gate");

    double lp=rack_test(0,0,-127,0,60,0)/rack_test(0,0,-127,0,6000,0);
    double hp=rack_test(0,0,127,0,6000,0)/rack_test(0,0,127,0,60,0);
    double ratio=rack_test(0,0,0,127,440,0)/rack_test(0,0,0,127,440,1);
    printf("LP low/high %.1f HP high/low %.1f Crush error ratio %.2f\n",lp,hp,ratio);
    assert(lp>10 && hp>10 && ratio>1.25);
    double full=rack_test(99,110,-64,100,440,0);
    assert(full!=rack_test(0,110,-64,100,440,0));
    assert(full!=rack_test(99,0,-64,100,440,0));
    assert(full!=rack_test(99,110,0,100,440,0));
    assert(full!=rack_test(99,110,-64,0,440,0));
    memset(rack_knob,0,sizeof rack_knob);memset(rack,0,sizeof rack);
}
static void stage_test(const char *board){
    ui_power_on();frame();
    ui_set_rev=3;ui_prefs|=PREF_BPM_LOCK;unit_g_boot();assert(!(ui_prefs&PREF_BPM_LOCK));
    ui_prefs|=PREF_BPM_LOCK;unit_g_boot();assert(ui_prefs&PREF_BPM_LOCK);
    ui_prefs&=~PREF_BPM_LOCK;
    song.g[G_BPM]=11;dial(EN_SELECT,-1);dial(EN_SELECT,-1);
    assert(song.g[G_BPM]==10 && beat_samples()==6*FS && div_samples(2)==3*FS/2);
    TSEL->p[P_SDIV]=2;TSEL->p[P_SLEN]=16;TSEL->p[P_SSWING]=0;song.g[G_SWING]=0;
    seq_start();seq_tick(TSEL,CTL);assert(!TSEL->seq_idx);
    for(unsigned i=0;i<6u*FS;i+=CTL){
        seq_tick(TSEL,CTL);
        assert(TSEL->seq_idx==(i+CTL)/(FS*3/2));
    }
    seq_stop();frame();
    for(int bpm=10;bpm<=240;bpm++){
        song.g[G_BPM]=bpm;TSEL->p[P_SSWING]=100;
        for(int d=0;d<10;d++){
            uint32_t p=div_samples(d),l=step_samples(TSEL,p,0);
            assert(l==p+(uint64_t)p*100/250 && l+step_samples(TSEL,p,1)==2*p);
            assert(groove_gate(l,127)==(uint64_t)l*127/128);
        }
    }
    TSEL->p[P_SSWING]=0;song.g[G_BPM]=120;
    for(int mode=0;mode<3;mode++){
        song.g[G_BPM]=10;
        fx.dclr=1;for(int k=0;k<DLY_NCLR;k++)dly_clear(mode);
        assert(fx.dly_w==0 && !fx.dclr);
        unsigned size=mode==DM_MONO?DLY_LEN:DLY_HALF;
        unsigned delay=delay_samples()/(mode==DM_MONO?1:2);
        fx.dly_w=size-4;
        dly_buf[size-4-delay+(delay>size-4?size:0)]=12000;
        int32_t in[CTL]={0},out[CTL]={0},side[CTL]={0};
        if(mode==DM_MONO)dly_mono(in,out,CTL,0,8192,8192);
        else dly_stereo(in,in,out,side,0,8192,8192);
        assert(out[0]>0 && fx.dly_w==(mode==DM_MONO?CTL:HL_NC)-4);
    }
    fx.dclr=1;for(int k=0;k<DLY_NCLR;k++)dly_clear(DM_MONO);
    song.g[G_BPM]=120;
    puts("PASS mono, stereo and ping delay wrap and reset");
    puts("PASS 10 BPM clock and 231 tempos x 10 divisions");
    press(B_SCL);assert(cur_page()->graph==GR_CHORD);dial(EN_SELECT,1);assert(cur_page()->graph==GR_SCALE);
    press(B_HOME);press(B_ARP);assert(cur_page()->graph==GR_ARP);
    dial(EN_SELECT,1);assert(cur_page()->graph==GR_ARP2);
    press(B_HOME);press(B_SEQ);assert(groove_seq());
    press(B_SEQ);assert(cur_page()->graph==GR_STEPS);
    press(B_SEQ);assert(cur_page()->graph==GR_ROLL);
    frames(3100);capture(board,"seq");
    int start=ui.cursor;
    dial(EN_ALGO,1);assert(ui.cursor!=start && !song.sel);
    dial(EN_PRESET,1);assert(song.sel==1);
    dial(EN_PRESET,-1);assert(!song.sel);
    mode_hold();frames(1300);capture(board,"seq-full");assert(groove_seq());
    dial(EN_PRESET,1);assert(song.sel==1);dial(EN_PRESET,-1);
    mode_hold();press(B_HOME);
    press(B_FX);assert(cur_page()->graph==GR_FX);frames(3100);capture(board,"fx1");
    int pg1[]={P_DIST,P_CHOR,P_DLY,P_REV},held[4],type=TSEL->p[P_ITYPE];
    for(int i=0;i<4;i++){dial(EN_K1+i,3);held[i]=TSEL->p[pg1[i]];}
    dial(EN_SELECT,1);assert(groove_quick(cur_page()));
    for(int i=0;i<4;i++)dial(EN_K1+i,i==2?-12:12+i*4);
    for(int i=0;i<4;i++){assert(rack_knob[song.sel][i]);assert(TSEL->p[pg1[i]]==held[i]);}
    assert(TSEL->p[P_ITYPE]==type);
    frames(1200);capture(board,"fx2");
    dial(EN_K3,-40);assert(rack_knob[song.sel][2]==-127);
    dial(EN_K3,32);assert(rack_knob[song.sel][2]==0);
    dial(EN_K3,32);assert(rack_knob[song.sel][2]==127);
    for(int i=0;i<4;i++){
        groove_shift_dial(EN_K1+i,1);assert(!rack_knob[song.sel][i]);
        if(i<3)assert(rack_knob[song.sel][i+1]);
    }
    assert(!groove_advanced && !groove_clean(cur_page()));
    dial(EN_SELECT,1);assert(live_eq(cur_page()));
    int16_t *g=&TSEL->p[P_EQ_G0];
    for(int i=0;i<4;i++)g[i]=0;
    dial(EN_K1,3);dial(EN_K2,-2);dial(EN_K3,4);
    assert(g[0]==3 && g[1]==-2 && g[2]==-2 && g[3]==4);
    for(int m=1;m<AE_COUNT;m++){dial(EN_K4,1);assert(ae_mode[0]==m);}
    dial(EN_K4,1);assert(ae_mode[0]==AE_PUNCH);
    frames(3000);capture(board,"eq");
    mode_hold();assert(!live_eq(cur_page()) && cur_page()->graph==GR_TRACK_EQ);
    dial(EN_K2,2);assert(g[1]==0 && g[2]==-2);
    mode_hold();assert(live_eq(cur_page()));dial(EN_K2,1);assert(g[1]==1 && g[2]==-1);
    groove_shift_dial(EN_K4,1);assert(!ae_mode[0] && g[3]==4);
    for(int j=0;j<3;j++)groove_shift_dial(EN_K1+j,1);
    for(int j=0;j<4;j++)assert(!g[j]);
    dial(EN_SELECT,1);assert(cur_page()->graph==GR_FX);
    dial(EN_SELECT,-1);assert(live_eq(cur_page()));
    dial(EN_SELECT,-1);assert(groove_quick(cur_page()) && !groove_clean(cur_page()));
    mode_hold();assert(groove_advanced);
    dial(EN_SELECT,1);assert(groove_clean(cur_page()));
    int nr[]={60,12,20,52};
    for(int j=0;j<4;j++){dial(EN_K1+j,nr[j]/4);assert(clean_knob[0][j]==nr[j] && !rack_knob[0][j]);}
    frames(3100);capture(board,"noise");
    mode_hold();assert(ui.home && !groove_advanced && clean_on(0));
    for(int j=0;j<4;j++)assert(clean_knob[0][j]==nr[j]);
    press(B_FX);assert(!groove_clean(cur_page()) && page_visible(ui.page));
    mode_hold();
    for(int i=0;i<NPAGES && !groove_clean(cur_page());i++)dial(EN_SELECT,1);
    assert(groove_clean(cur_page()));
    for(int j=0;j<4;j++)assert(clean_knob[0][j]==nr[j]);
    puts("PASS three LIVE FX pages and FULL-only Noise Reduce with settings retained");
    for(int j=0;j<4;j++){groove_shift_dial(EN_K1+j,1);assert(!clean_knob[0][j]);}
    mode_hold();assert(ui.home);groove_shift_dial(EN_PRESET,1);assert(cur_page()->graph==GR_BROWSE && list_mode()==1);
    dial(EN_K3,1);assert(preset_favorite());dial(EN_K4,1);assert(groove_favs && list_mode()==1);
    dial(EN_K1,1);assert(list_mode()==1);
    int base=TSEL->p[P_ATK];TSEL->p[P_ATK]=117;groove_shift_dial(EN_K1,1);
    assert(TSEL->p[P_ATK]==base);
    dial(EN_K4,-1);assert(!groove_favs);press(B_HOME);
    puts("PASS chord, scale, arp 2, quick FX, resets, category and favourites");
    track_select(2);host_preset(TSEL,0,1);press(B_HOME);
    frames(1500);capture(board,"idle");
    for(int y=32;y<70;y++)for(int x=16;x<224;x++)assert(host_screen[y*240+x]==host_screen[32*240+16]);
    for(int i=0;i<3;i++)trk_note_on(TSEL,60+(int[]){0,4,7}[i],99);
    int32_t buf[CTL*2];for(int i=0;i<480;i++){mix_block(buf,CTL);for(int j=0;j<CTL;j++)scope_buf[scope_w++ & (SCOPE_N-1)]=(buf[j*2]+buf[j*2+1])>>1;}
    frames(1400);capture(board,"notes");
    int lit=0;
    for(int y=32;y<70;y++)for(int x=16;x<224;x++)lit+=host_screen[y*240+x]!=host_screen[32*240+16];
    assert(lit>500);press(B_HOME);
    puts("PASS idle text area clear, notes appear when played");
    for(int j=0;j<4;j++){
        TSEL->p[pg1[j]]=34+j*8;
        rack_knob[2][j]=j==2?-56:77;clean_knob[2][j]=nr[j];
    }
    ae_mode[2]=AE_CLEAR;
    for(int i=0;i<200;i++)mix_block(buf,CTL);
    assert(ae[2].profile==AE_CLEAR && !ae[0].profile);
    ae_mode[2]=AE_OFF;
    assert(clean_state[2].peak && rack[2].pw && rack[2].shared.w && rack[2].cw && rack[2].fw && !rack[0].running);
    puts("PASS concurrent FX 1, 2 and 3 on selected track");
    track_select(0);TSEL->p[P_SLEN]=16;
    seq_start();seq_tick(TSEL,CTL);dial(EN_K4,1);
    seq_tick(TSEL,div_samples(2));assert(TSEL->p[P_SLEN]==17);
    for(int j=17;j<65;j++)dial(EN_K4,1);
    frame();assert(chain_summary_total(0)==65);
    for(int j=0;j<63;j++){seq_tick(TSEL,div_samples(2));frame();}
    assert(lists.cur[0]==1 && TSEL->p[P_SLEN]==1);
    dial(EN_K4,-1);seq_tick(TSEL,div_samples(2));frame();
    assert(!lists.cur[0] && TSEL->p[P_SLEN]==64);
    dial(EN_K4,-1);seq_tick(TSEL,div_samples(2));frame();
    seq_stop();frame();assert(chain_summary_total(0)==63);
    puts("PASS playing resize from 16 through 65 and back to 63");
    track_select(1);TSEL->p[P_SLEN]=32;ui.cursor=23;
    groove_resize_part(0,0,-55);
    assert(trk[0].p[P_SLEN]==8 && ui.cursor==23);
    puts("PASS background resize preserves selected cursor");
    for(int k=0;k<NTRK;k++){
        track_select(k);
        host_preset(TSEL,0,1);
        TSEL->p[P_SPRD]=80;
        ae_mode[k]=1+k%4;
        for(int j=0;j<4;j++){
            rack_knob[k][j]=j==2 && k%2?-110:112;
            clean_knob[k][j]=60;
            TSEL->p[pg1[j]]=85;
            TSEL->p[P_EQ_G0+j]=(k%2?12:-12);
        }
        for(int j=0;j<3;j++)trk_note_on(TSEL,40+3*k+j*4,110);
    }
    for(int i=0;i<1200;i++){
        if(i%80==0){
            fx_lowcut=(i/80)%3;
            for(int k=0;k<NTRK;k++){
                ae_mode[k]=(k+i/80)%AE_COUNT;
                rack_knob[k][2]=-rack_knob[k][2];
            }
        }
        mix_block(buf,CTL);
    }
    puts("PASS eight-track stacked FX and EQ stress render");
}
static void pattern_test(const char *board){
    ui_power_on();frame();track_select(0);frame();assert(live_rows() && !live_pattern(0));
    uint8_t n=60;put_step(TSEL,0,1,&n,ST_NOTE,0);
    dial(EN_K3,1);assert(lists.cur[0]==1 && !TSEL->step[0].n);
    n=70;put_step(TSEL,0,1,&n,ST_NOTE,0);
    dial(EN_K4,1);assert(TSEL->p[P_SLEN]==17);
    frames(1800);capture(board,"pattern");
    dial(EN_K3,-1);assert(!lists.cur[0] && TSEL->step[0].note[0]==60 && chain_summary_total(0)==16);
    seq_start();dial(EN_K3,1);assert(user_staged(0) && bank_next(0)==1);
    dial(EN_K3,-1);assert(!user_staged(0));
    dial(EN_K3,1);frame();capture(board,"queued");
    for(int i=0;i<70 && !lists.cur[0];i++){seq_tick(TSEL,div_samples(2));frame();}
    assert(lists.cur[0]==1 && TSEL->step[0].note[0]==70 && chain_summary_total(0)==17);
    dial(EN_K4,-1);seq_tick(TSEL,div_samples(2));frame();assert(TSEL->p[P_SLEN]==16);
    dial(EN_K3,-1);assert(user_staged(0));dial(EN_K3,1);assert(!user_staged(0));
    seq_stop();frame();
    dial(EN_K3,-1);assert(TSEL->step[0].note[0]==60);
    for(int i=0;i<19;i++)dial(EN_K3,1);
    assert(lists.cur[0]==15);for(int i=0;i<20;i++)dial(EN_K3,-1);
    assert(!lists.cur[0] && TSEL->step[0].note[0]==60 && !lists.cur[1]);
    track_select(3);frame();groove_steps(112);assert(chain_summary_total(3)==128);
    assert(chain_simple_go(3,1));n=77;put_step(TSEL,63,1,&n,ST_NOTE,0);
    dial(EN_K3,1);assert(lists.cur[3]==4 && chain_summary_total(3)<=64);
    dial(EN_K3,-1);assert(lists.cur[3]==0 && chain_summary_total(3)==128);
    assert(chain_simple_go(3,1) && TSEL->step[63].note[0]==77);
    puts("PASS LIVE patterns A-P, notes, queued launch, cancel, K4 and chained note 128");
}
static void browse_test(void){

 ui_power_on();frame();assert(!smp_zone(0xffffu)->n && !smp_zone(0x801fu)->n && !smp_zone(31000)->n);
 for(int k=0;k<8;k++)for(int j=0;j<16;j+=2){uint8_t note=48+k;put_step(&trk[k],j,1,&note,ST_NOTE,0);trk[k].step[j].hit=1;}
 seq_start();song.g[G_BPM]=185;
 int32_t buf[CTL*2];
 uint32_t total;preset_pos(&total);
 printf("preset count %u\n",total);
 for(int i=0;i<total*2+12;i++){
   dial(EN_PRESET,i<total+6?1:-1);
  
   trk_note_on(TSEL,60+i%12,105);
   for(int j=0;j<1+(i%25);j++)mix_block(buf,CTL);
 }
 printf("PASS %u preset changes during playback\n",total*2+12);
}

int main(int argc,char **argv){
    setvbuf(stdout,NULL,_IONBF,0);
    if(argc==3 && argv[2][0]=='p'){pattern_test(argv[1]);return 0;}
    if(argc==3 && argv[2][0]=='b'){browse_test();return 0;}
    if(argc==3){verify_rack();stage_test(argv[1]);return 0;}
    ui_power_on();draw_splash();capture(argv[1],"boot");ui.force=1;frame();
    assert(NTRK==8 && ui.home);
    assert(palette_from_stored(UI_THEME_TAG+2)==1);
    menu_put(MI_COLOR,0);
    assert(menu_get(MI_COLOR)==0 && T_TEXT==0xffff && !ux.light);
    assert(palette_stored_ok(palette_to_stored(2)) && palette_from_stored(palette_to_stored(2))==2);
    for(int i=0;i<6;i++){
        menu_put(MI_COLOR,i);assert(menu_get(MI_COLOR)==i);
        assert(palette_stored_ok(palette_to_stored(i)) && palette_from_stored(palette_to_stored(i))==i);
        assert(T_TRK(4)==0xfb77 && T_TRK(0)==0xfac7 && T_THEME!=T_ACCENT);
    }
    menu_put(MI_COLOR,0);
    mode_test(argv[1]);
    assert(live_rows() && !perf_solo && !live_solo);
    for(int k=0;k<8;k++)assert(!trk[k].p[P_MUTE]);
    track_select(0);frame();
    int vol=TSEL->p[P_LEVEL],pan=TSEL->p[P_PAN],sw=TSEL->p[P_SSWING];
    dial(EN_K1,1);assert(TSEL->p[P_SSWING]>sw);TSEL->p[P_SSWING]=sw;
    dial(EN_K2,-1);dial(EN_K2,-1);assert(TSEL->p[P_MUTE]);
    track_select(4);frame();dial(EN_K2,1);frame();
    int32_t mixbuf[CTL*2];mix_block(mixbuf,CTL);
    assert(perf_solo==16 && pf.mute==239 && trk[0].p[P_MUTE]);
    track_select(1);frame();dial(EN_K2,1);frame();mix_block(mixbuf,CTL);
    assert(perf_solo==2 && pf.mute==253);
    dial(EN_K2,-1);frame();mix_block(mixbuf,CTL);assert(!perf_solo && !pf.mute && trk[0].p[P_MUTE]);
    track_select(0);frame();dial(EN_K2,1);assert(!TSEL->p[P_MUTE] && vol==TSEL->p[P_LEVEL] && pan==TSEL->p[P_PAN]);
    puts("PASS LIVE swing, mute, exclusive solo and restore");

    track_select(4);
    for(unsigned i=0;i<NTRK;i++)for(unsigned j=i%4;j<16;j+=i+2)trk[i].step[j].hit=1;
    ui.force=1;frames(1200);capture(argv[1],"contrast");
    {int a=trk[0].p[P_MUTE],b=trk[4].p[P_LEVEL];
    trk[0].p[P_MUTE]=1;dial(EN_K2,-1);frame();capture(argv[1],"muted");
    trk[0].p[P_MUTE]=a;dial(EN_K2,1);trk[4].p[P_LEVEL]=b;frame();
    dial(EN_K2,1);frame();mix_block(mixbuf,CTL);frame();capture(argv[1],"solo");
    dial(EN_K2,-1);frame();mix_block(mixbuf,CTL);frame();}
    const char *themes[]={"blue","mint","lilac","nuit","clair","skiff"};
    for(int i=1;i<6;i++){
        menu_put(MI_COLOR,i);ui.force=1;frames(1200);capture(argv[1],themes[i]);
    }
    menu_put(MI_COLOR,0);
    ui.menu=1;ui.menu_sel=MI_COLOR;ui.force=1;frame();capture(argv[1],"palette");
    ui.menu=0;
    for(unsigned i=0;i<NTRK;i++)for(unsigned j=0;j<16;j++)trk[i].step[j].hit=0;
    menu_put(MI_COLOR,0);track_select(0);ui.force=1;frame();
    for(unsigned j=0;j<SCOPE_N;j++)scope_buf[j]=(int16_t)(j*49-12000);
    press(B_HOME);assert(ui.home_scope);
    frames(80);
    go_page(GR_ADSR);frame();cv_begin(240,124,T_BG);cr_adsr(TSEL);
    int16_t envelope[217];
    memcpy(envelope,eg_lv,sizeof envelope);
    go_home();ui.home_scope=1;ui.force=1;frames(80);
    assert(memcmp(envelope,eg_lv,sizeof envelope)!=0);
    go_page(GR_ADSR);frame();cv_begin(240,124,T_BG);cr_adsr(TSEL);
    assert(!memcmp(envelope,eg_lv,sizeof envelope));
    go_home();ui.home_scope=0;frame();
    ui_prefs &= ~PREF_BPM_LOCK;
    song.g[G_BPM]=120;
    for(int i=0;i<8;i++)dial(EN_SELECT,1);
    assert(song.g[G_BPM]==128);
    ui_prefs |= PREF_BPM_LOCK;
    dial(EN_SELECT,-1);assert(song.g[G_BPM]==128);
    ui_prefs &= ~PREF_BPM_LOCK;
    frames(2000);
    dial(EN_PRESET,1);
    assert(!ui.home && cur_page()->graph==GR_BROWSE);
    dial(EN_K1,PT_DRUM+1);
    printf("%s list %u\n",argv[1],list_mode());
    assert(list_mode()==PT_DRUM+1);
    dial(EN_PRESET,1);
    frames(1200);
    capture(argv[1],"drums");
    assert(TSEL->p[P_SLEN]==16);
    unsigned total, pos=preset_pos(&total);
    assert(pos==0 && total>=23);
    dial(EN_K2,1);assert(preset_pos(&total)==8);
    dial(EN_K2,-1);assert(preset_pos(&total)==0);
    unsigned d=0,x=0;
    for(unsigned i=0;i<total;i++){
        unsigned k,e=preset_at(i,&k);
        if(i)dial(EN_PRESET,1);
        assert(preset_pos(&total)==i);
        if(e==ENGI_DRUM && !k){
            frames(1200);
            capture(argv[1],"kits");
        }
        assert(TSEL->eng_req==e && TSEL->preset==k);
        if(e==ENGI_DRUM && k<13)d|=1u<<k;
        if(e==ENGI_DRUMX && k<10)x|=1u<<k;
    }
    printf("%u drum entries, masks %x %x\n",total,d,x);
    assert(d==8191 && x==1023);
    press(B_HOME);assert(ui.home);
    mode_hold();assert(groove_advanced);
    go_page(GR_CHAIN_SIMPLE);
    song.playing=1; press(B_OCTDN); song.playing=0;
    assert(chain_summary_total(0)==16);
    assert(chain_summary_total(0)==16);
    TSEL->step[0].n=1;TSEL->step[0].note[0]=60;TSEL->step[0].vel=108;TSEL->step[0].time=ST_NOTE;
    for(unsigned i=0;i<5;i++){
        unsigned expected[]={32,64,128,16,32};
        press(B_OCTDN);
        printf("length %u\n",chain_summary_total(0));
        assert(chain_summary_total(0)==expected[i]);
        if(i==2){
            assert(chain_simple_go(0,1));
            TSEL->step[63].n=1;TSEL->step[63].note[0]=75;TSEL->step[63].vel=90;TSEL->step[63].time=ST_NOTE;
        }
    }
    song.playing=1;press(B_OCTDN);assert(chain_summary_total(0)==32);
    song.playing=0;
    press(B_OCTDN);press(B_OCTDN);
    assert(chain_summary_total(0)==128);
    assert(chain_simple_go(0,0));assert(TSEL->step[0].n==1 && TSEL->step[0].note[0]==60);
    assert(chain_simple_go(0,1));assert(TSEL->step[63].n==1 && TSEL->step[63].note[0]==75);
    puts("PASS first and last notes across resize");
    chain_simple_knob(2,64);
    assert(chain_summary_total(0)==192);
    press(B_OCTDN);
    assert(chain_summary_total(0)==192);
    chain_simple_knob(3,64);
    assert(chain_summary_total(0)==256);
    press(B_OCTDN);
    assert(chain_summary_total(0)==256);

    go_home();ui.home_scope=0;track_select(4);frame();
    for(int i=TSEL->p[P_SLEN];i>1;i--)dial(EN_K3,-1);
    for(int i=1;i<=128;i++){
        if(i>1)dial(EN_K3,1);
        if(chain_summary_total(4)!=i)printf("expected %d got %u\n",i,chain_summary_total(4));
        assert(chain_summary_total(4)==i);
    }
    frames(1200);capture(argv[1],"home");
    ui.force=1;chain_simple_draw();capture(argv[1],"chain");ui.force=1;
    seq_start();dial(EN_K3,-1);assert(chain_summary_total(4)==127);dial(EN_K3,1);seq_stop();frame();assert(chain_summary_total(4)==128);
    for(int i=127;i>=1;i--){dial(EN_K3,-1);assert(chain_summary_total(4)==i);}
    for(unsigned e=0;e<2;e++){
        go_home();track_select(3);host_preset(TSEL,e?ENGI_DRUMX:ENGI_DRUM,0);frame();
        press(B_EDIT);assert(!ui.home && cur_page()->graph==GR_LANES);
        *page_lane_p()=0;dial(EN_SELECT,1);assert(page_lane()==1);
        int v=TSEL->p[P_LN0+1],p=TSEL->p[P_LTUNE0+1],d=TSEL->p[P_LDECAY0+1],a=groove_punch[3][1];
        dial(EN_K1,-1);dial(EN_K2,1);dial(EN_K3,1);dial(EN_K4,-1);
        printf("controls %d %d %d %d\n",TSEL->p[P_LN0+1]-v,groove_punch[3][1]-a,TSEL->p[P_LTUNE0+1]-p,TSEL->p[P_LDECAY0+1]-d);
        assert(TSEL->p[P_LN0+1]<v && groove_punch[3][1]>a && TSEL->p[P_LTUNE0+1]>p && TSEL->p[P_LDECAY0+1]<d);
        frames(1200);capture(argv[1],e?"drumx":"editor");
        press(B_SEQ);assert(grid_on() && ui.lane==1);ui.lane=2;
        press(B_SEQ);assert(cur_page()->graph==GR_LANES && page_lane()==2);
        static project_t q;static project_store_t record;
        ae_mode[3]=AE_WARM;TSEL->p[P_EQ_G1]=5;clean_knob[3][0]=60;clean_knob[3][3]=52;rack_knob[3][2]=-84;rack_knob[3][1]=104;
        project_capture(&q);
        assert(proj_pack4(&record,&q,&PROJ_SKF8));
        assert(proj_unpack4(&q,record.raw,&PROJ_SKF8));
        assert(q.punch[3][1]==groove_punch[3][1]);
        int ids[]={P_LN0+1,P_LTUNE0+1,P_LDECAY0+1};
        for(int i=0;i<3;i++)assert(q.t[3].p[ids[i]]==TSEL->p[ids[i]]);
        assert(!project_save(1));
        groove_punch[3][1]=0;
        for(int i=0;i<3;i++)TSEL->p[ids[i]]=0;
        memset(rack_knob,0,sizeof rack_knob);
        memset(clean_knob,0,sizeof clean_knob);
        ae_mode[3]=AE_OFF;TSEL->p[P_EQ_G1]=0;
        project_load(1);assert(ae_mode[3]==AE_WARM && trk[3].p[P_EQ_G1]==5);
        assert(clean_knob[3][0]==60 && clean_knob[3][3]==52);
        assert(rack_knob[3][2]==-84 && rack_knob[3][1]==104);
        assert(groove_punch[3][1]==q.punch[3][1]);
        for(int i=0;i<3;i++)assert(q.t[3].p[ids[i]]==trk[3].p[ids[i]]);
    }
    unsigned studio=0;
    for(unsigned i=0;i<NELEM(DRUM_PRESETS);i++)if(str_eq(DRUM_PRESETS[i].name,"STUDIO DRY"))studio=i;
    assert(studio);host_preset(TSEL,ENGI_DRUM,studio);
    assert(drum_sampled(TSEL->p) && !drum_user(TSEL->p));
    song.master_q12=4096;
    for(int lane=0;lane<8;lane++){
        const smp_zone_t *z=smp_zone(SMP_STUDIO_Z0+lane);
        assert(z->n && z->off+(z->n+1)/2<=sizeof(SMP_DATA));
        int32_t pcm[CTL*2];int peak=0;
        voice_t *voice=&TSEL->v[0];
        memset(voice,0,sizeof *voice);
        voice->note=DRUM_LANE_NOTE[lane];voice->vel=100;
        drum_note_on(TSEL,voice);assert(voice->s[5]==SMP_STUDIO_Z0+lane);
        vmod_t mod={.amp0=25000,.amp1=25000};
        for(int b=0;b<FS*2/CTL;b++){
            memset(pcm,0,sizeof pcm);drum_render(TSEL,voice,pcm,CTL,&mod);
            if(b<128)for(int j=0;j<2*CTL;j++)if(abs(pcm[j])>peak)peak=abs(pcm[j]);
        }
        printf("studio %d peak %d\n",lane,peak);assert(peak>100);
    }
    printf("PASS %s\n",argv[1]);
}
