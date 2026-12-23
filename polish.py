# SPDX-License-Identifier: GPL-3.0-only
sub('params.c','F_BPM, 1, 240, 120','F_BPM, 10, 240, 120')
for f in ['params.c','icons.c']:
    every(f,'"DIST"','"DISTORT"')
sub('ui_blocks.c','?"ADVANCED":"LIVE"','?"FULL":"LIVE"')
sub('ui.c','static int groove_quick(','''static int groove_seq(void){return !ui.home && !ui.menu && !ui.confirm && cur_page()->fam==FAM_SEQ;}
static int groove_quick(''')
sub('ui_blocks.c','if (ui.home)\n        fmt_int(b, song.g[G_BPM]);','if (ui.home || groove_seq())\n        fmt_int(b, song.g[G_BPM]);')
sub('ui_blocks.c','    lx = x + 4;', '''    if(groove_seq() && !ui.layer){
        x=cv_text(x+6,HEAD_MY,&AF_M,b,T_THEME);
        x=cv_text(x+3,HEAD_SY,&AF_S,"BPM",T_MID);
    }
    lx = x + 4;''')
sub('ui_input.c','if (!lay && (s = panel_enc(EN_PRESET)) != 0) {','''int seq_swap=groove_seq();
    if (!lay && (s = panel_enc(seq_swap?EN_ALGO:EN_PRESET)) != 0) {''')
sub('ui_input.c','if (!lay && (s = panel_enc(EN_ALGO)) != 0)','if (!lay && (s = panel_enc(seq_swap?EN_PRESET:EN_ALGO)) != 0)')
sub('ui_draw.c','KC_PRESETS, pg->graph == GR_DELAY','groove_seq()?KC_ALGO:KC_PRESETS, pg->graph == GR_DELAY')
sub('ui_draw.c','KC_PRESETS, "STEP"','groove_seq()?KC_ALGO:KC_PRESETS, "STEP"')
sub('ui_layer.c','    if(ui.home||g==GR_BROWSE)m[6]', '''    if(groove_seq()){
        m[0]=(smap_t){"PRESETS","TRACK",0};
        m[2]=(smap_t){"ALGO",pj,(uint8_t)(pj!=SND)};
        if(sel)m[6]=(smap_t){"+ ALGO","RANGE",2};
    }
    if(ui.home||g==GR_BROWSE)m[6]''')
sub('ui_layer.c','"+ PRESETS", "+ EDIT"};', '"+ PRESETS", "+ EDIT", "+ ALGO"};')
sub('ui_layer.c','"+ K4", "+ PARA"};', '"+ K4", "+ PARA", "+ K3"};')
# Expand the existing LCD glyphs backwards in place, no extra framebuffer.
change('ui_graph.c','    cv_text_in(0,3,240,&AF_M,n?names:', '    static const uint8_t keys[]={0,2,4,5,7,9,11};','''    if(!n)cv_text_in(0,3,240,&AF_L,"PLAY A NOTE",T_TEXT,T_SURF);
    else if(text_w(&AF_L,names)<=116 && cv_w==240 && !cv_oy){
        cv_text_in(0,1-AF_L_CAP_Y,120,&AF_L,names,T_TEXT,T_SURF);
        for(int y=22;y>=0;y--)for(int x=119;x>=0;x--){
            uint16_t c=cv_px[y*240+x];
            int at=2*y*240+2*x;
            cv_px[at]=cv_px[at+1]=cv_px[at+240]=cv_px[at+241]=c;
        }
    }else if(text_w(&AF_L,names)<=236)cv_text_in(0,11-AF_L_CAP_Y,240,&AF_L,names,T_TEXT,T_SURF);
    else{
        int split=n/2;
        while(split>0 && names[split]!=' ')split--;
        names[split]=0;
        const aafont_t *font=text_w(&AF_V,names)>232 || text_w(&AF_V,names+split+1)>232?&AF_M:&AF_V;
        cv_text_in(0,3-(font==&AF_M?AF_M_CAP_Y:AF_V_CAP_Y),240,font,names,T_TEXT,T_SURF);
        cv_text_in(0,25-(font==&AF_M?AF_M_CAP_Y:AF_V_CAP_Y),240,font,names+split+1,T_TEXT,T_SURF);
    }
    unsigned w=scope_w;
    int prev=65;
    for(int i=0;i<240;i++){
        int s=scope_buf[(w+i)&(SCOPE_N-1)];
        groove_pixels[i]=s;
        int y=65-clamp(s/740,-18,18);
        if(i)cv_line(i-1,prev,i,y,T_THEME);
        prev=y;
    }
''')
# Track cleanup before saturation and time effects. No processing with all
# three controls off. A falling peak detector opens immediately on attack
# and attenuates quiet signals gradually rather than chopping the note.
f="fx.c"
sub(f,'static inline int rack_on(unsigned i){','''typedef struct { int32_t low,lp1,lp2,peak,gain; } clean_t;
static uint8_t clean_knob[NTRK][4] __attribute__((section(".pool")));
static clean_t clean_state[NTRK] __attribute__((section(".pool")));
static inline int clean_on(unsigned i){
    const uint8_t *p=clean_knob[i];
    return p[0]|p[1]|p[2];
}
static __attribute__((noinline)) void clean_run(unsigned i,int32_t *b,uint32_t n){
    clean_t *s=&clean_state[i];
    const uint8_t *p=clean_knob[i];
    int hiss=p[0],rumble=p[1],gate=p[2],rel=p[3];
    if(!(hiss|rumble|gate)){memset(s,0,sizeof *s);return;}
    int k=65536-hiss*456,lo=90+rumble*10;
    int threshold=8+gate*gate/8;
    int peak=0;
    for(unsigned j=0;j<n;j++){
        int x=b[j];
        if(rumble){
            // Fractional state keeps the low cut from leaving a DC offset.
            s->low+=mulq16(x*256-s->low,lo);
            x-=(s->low+128)>>8;
        }
        if(hiss){
            s->lp1+=mulq16(x*256-s->lp1,k);
            s->lp2+=mulq16(s->lp1-s->lp2,k);
            x=(s->lp2+128)>>8;
        }
        if(gate){
            int a=x<0?-x:x;
            if(a>peak)peak=a;
        }
        b[j]=x;
    }
    if(!hiss)s->lp1=s->lp2=0;
    if(!rumble)s->low=0;
    if(gate){
        int fall=1+(s->peak/(80+rel*6));
        s->peak=s->peak-fall>peak?s->peak-fall:peak;
        int target=s->peak>=threshold?32768:s->peak*32768/threshold;
        int gain=s->gain;
        for(unsigned j=0;j<n;j++){
            gain+=clamp(target-gain,-128,4096);
            b[j]=mulq16(b[j],(uint32_t)gain*2u);
        }
        s->gain=gain;
    }else {s->peak=0;s->gain=32768;}
}
static inline int rack_on(unsigned i){''')
sub(f,'    track_dist(t, b, n);\n    if(rack_on(k))','''    if(clean_on(k)||clean_state[k].gain)AUDIO_FAR(clean_run)(k,b,n);
    track_dist(t, b, n);
    if(rack_on(k))''')
sub(f,'        track_dist(t, b, n);\n        if(rack_on(track))','''        if(clean_on(track)||clean_state[track].gain)AUDIO_FAR(clean_run)(track,b,n);
        track_dist(t, b, n);
        if(rack_on(track))''')
sub(f,'60u + (rack_on(track)?330u:0u)','60u + (clean_on(track)?90u:0u) + (rack_on(track)?330u:0u)')
sub(f,'if(rack[track].running)memset','''if(clean_state[track].gain || clean_state[track].peak || clean_state[track].lp1 || clean_state[track].low)memset(&clean_state[track],0,sizeof(clean_t));
        if(rack[track].running)memset''')
# Extend the SKF5 data only after the existing FX02 record.
f="project.c"
sub(f,'int8_t punch[NTRK][8],rack_values[NTRK][4];','int8_t punch[NTRK][8],rack_values[NTRK][4];uint8_t clean_values[NTRK][4];')
sub(f,'if(off+4+sizeof q->rack_values>PROJ_NAME_AT(f))return 0;', '''uint32_t at=off+4+sizeof q->rack_values;
        if(at+4+sizeof q->clean_values>PROJ_NAME_AT(f))return 0;
        memcpy(b+at,"NR01",4);memcpy(b+at+4,q->clean_values,sizeof q->clean_values);''')
sub(f,'memset(q->rack_values,0,sizeof q->rack_values);','''uint32_t at=off+4+sizeof q->rack_values;
        memset(q->clean_values,0,sizeof q->clean_values);
        if(at+4+sizeof q->clean_values<=end && !memcmp(b+at,"NR01",4)){
            memcpy(q->clean_values,b+at+4,sizeof q->clean_values);
            for(unsigned i=0;i<NTRK;i++)for(unsigned j=0;j<4;j++)q->clean_values[i][j]&=127;
        }
        memset(q->rack_values,0,sizeof q->rack_values);''')
sub(f,'memcpy(p->rack_values,rack_knob,sizeof rack_knob);','memcpy(p->rack_values,rack_knob,sizeof rack_knob);memcpy(p->clean_values,clean_knob,sizeof clean_knob);')
sub(f,'memcpy(rack_knob,p->rack_values,sizeof rack_knob);','memcpy(rack_knob,p->rack_values,sizeof rack_knob);memcpy(clean_knob,p->clean_values,sizeof clean_knob);')
sub(f,'memset(rack_knob,0,sizeof rack_knob);','memset(rack_knob,0,sizeof rack_knob);memset(clean_knob,0,sizeof clean_knob);')
# A third FX page independent of the advanced insert and second page.
sub('params.c','    {"FX 2", FAM_FX, SC_TRACK, GR_INS, {P_IMIX,P_IMIX,P_IMIX,P_IMIX}},','''    {"FX 2", FAM_FX, SC_TRACK, GR_INS, {P_IMIX,P_IMIX,P_IMIX,P_IMIX}},
    {"NOISE REDUCE", FAM_FX, SC_TRACK, GR_INS, {P_IMIX,0xFF,0xFF,0xFF}},''')
sub('ui.c','static int groove_quick(','''static int groove_clean(const page_t *p){return p->graph==GR_INS && p->id[0]==P_IMIX && p->id[1]==0xff;}
static int groove_quick(''')
sub('ui_input.c','    if(groove_quick(pg)){','''    if(groove_clean(pg)){
        uint8_t *v=&clean_knob[song.sel][slot];
        *v=clamp(*v+steps*4,0,127);ui.force=1;return;
    }
    if(groove_quick(pg)){''')
sub('ui_input.c','rack_knob[song.sel][k]=0;', '''if(groove_clean(p))clean_knob[song.sel][k]=0;
        else rack_knob[song.sel][k]=0;''')
sub('ui_draw.c','    if(groove_quick(cur_page())){','''    if(groove_clean(cur_page())){
        static const char *const labels[]={"HISS","RUMBLE","GATE","RELEASE"};
        for(int j=0;j<4;j++){
            int a=clean_knob[song.sel][j];
            fmt_int(val,j==3?((80+a*6)*CTL*1000+FS/2)/FS:(a*100+63)/127);
            draw_column(j,labels[j],j==3||a?val:"OFF",j==3?"ms":a?"%":"",VR_LIVE,a*1000/127,ICON_NONE);
        }
        return;
    }
    if(groove_quick(cur_page())){''')
sub('ui_graph.c','            if(groove_quick(cur_page())){','''            if(groove_clean(cur_page())){
                static const char *const label[]={"HISS","RUMBLE","GATE","RELEASE"};
                for(int j=0;j<4;j++){
                    int a=clean_knob[song.sel][j],y=6+j*27;
                    cv_text(6,y,&AF_S,label[j],j==3||a?T_TEXT:T_DIM);
                    cv_rect(72,y+4,156,9,T_RAISE);
                    if(a)cv_rect(72,y+4,156*a/127,9,j==3?T_ACCENT:T_THEME);
                }
            }else if(groove_quick(cur_page())){''')
# CHAIN and EVOLVE draw their own headers instead of draw_head_blocks.
sub('ui_blocks.c','static void draw_head_blocks(void)','''static void groove_seq_badge(void){
    char bpm[8];fmt_int(bpm,song.g[G_BPM]);
    int x=groove_badge(6);
    x=cv_text(x+6,HEAD_MY,&AF_M,bpm,T_THEME);
    cv_text(x+3,HEAD_SY,&AF_S,"BPM",T_MID);
}
static void draw_head_blocks(void)''')
sub('chain_simple.c','groove_badge(6);cv_text_in(60,4,180,&AF_M,"CHAIN / LIVE RECORD"','groove_seq_badge();cv_text_in(94,4,146,&AF_S,"CHAIN / LIVE RECORD"')
sub('evolve_draw.c','groove_badge(6);','groove_seq_badge();')
sub('evolve_draw.c','cv_text_in(0, 2, 240, &AF_M, "EVOLVE"', 'cv_text_in(94, 2, 146, &AF_M, "EVOLVE"')
sub('evolve_draw.c','if (!ui.force && previous == sig)', 'sig+=song.g[G_BPM]*421u; if (!ui.force && previous == sig)')

# Hide only the editor. The per-track audio path stays active in LIVE.
sub('ui.c','case GR_INS:return pg->id[0]==P_IMIX;', 'case GR_INS:return groove_quick(pg) && !groove_clean(pg);')
exec(Path(__file__).with_name("live_eq.py").read_text())
