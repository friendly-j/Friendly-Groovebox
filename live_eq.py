# SPDX-License-Identifier: GPL-3.0-only
# Leave the keyboard and scope visible when all notes are released.
sub('ui_graph.c','if(!n)cv_text_in(0,3,240,&AF_L,"PLAY A NOTE",T_TEXT,T_SURF);','if(!n){ /* idle */ }')
# Defined operations for negative stereo samples and filter error feedback.
sub('fx.c','(d[i] << 1) - b[i]', 'd[i] * 2 - b[i]')
sub('fx.c','*err = e - (d << 12);','*err = e - d * 4096;')
sub('fx.c','*err = e - (d << sh);','*err = e - d * (1 << sh);')
# Use the existing EQ for all channels and sends. The analysis runs once on
# the dry track. Gain trims are independent of stored manual parameters.
f='track_eq.c'
sub(f,'static void eq_reset(uint32_t track)', '''enum { AE_OFF,AE_BAL,AE_WARM,AE_CLEAR,AE_PUNCH,AE_COUNT };
static const char *const ae_name[AE_COUNT]={"OFF","BAL","WARM","CLEAR","PUNCH"};
static uint8_t ae_mode[NTRK];
typedef struct {
    int32_t bass,top;
    uint32_t total,low,high;
    int16_t lift[2]; // signed Q8 dB, low and high shelf
    int8_t target[2];
    uint8_t profile,blocks;
} ae_t;
static ae_t ae[NTRK];
static const int8_t ae_curve[AE_COUNT][4]={
    {0,0,0,0},{0,0,0,0},{2,1,0,-2},{-1,-1,1,2},{3,-2,0,1}
};
static uint32_t ae_abs(int32_t v){return (uint32_t)(v<0?-v:v);}
static void ae_analyse(uint32_t k,const int32_t *b,uint32_t n){
    ae_t *s=ae+k;
    unsigned mode=ae_mode[k];
    if(mode>=AE_COUNT)mode=0;
    if(s->profile!=mode){memset(s,0,sizeof *s);s->profile=mode;}
    if(!mode)return;
    // Compare the mean absolute input with the low and high bands over
    // 128 blocks (~93 ms). A silent window cannot request a boost.
    for(uint32_t j=0;j<n;j++){
        int x=clamp(b[j],-EQ_LIMIT,EQ_LIMIT);
        s->bass+=(x-s->bass)>>5;
        s->top+=(x-s->top)>>1;
        s->total+=ae_abs(x)>>3;
        s->low+=ae_abs(s->bass)>>3;
        s->high+=ae_abs(x-s->top)>>3;
    }
    if(++s->blocks==128){
        unsigned avg=s->total>>8;
        if(avg>96){
            s->target[0]=s->low>avg*188?-3:s->low>avg*140?-1:s->low<avg*27?1:0;
            s->target[1]=s->high>avg*68?-3:s->high>avg*32?-1:s->high<avg*7?1:0;
        }else s->target[0]=s->target[1]=0;
        s->total=s->low=s->high=s->blocks=0;
    }
    for(int j=0;j<2;j++)s->lift[j]+=clamp(s->target[j]*256-s->lift[j],-3,3);
}
static int ae_gain(const track_t *t,unsigned band){
    unsigned k=(uint32_t)(t-trk)%NTRK,mode=ae_mode[k];
    int gain=t->p[P_EQ_G0+band]*256;
    if(mode && mode<AE_COUNT){
        gain+=ae_curve[mode][band]*256;
        if(ae[k].profile==mode && (band==0 || band==3))gain+=ae[k].lift[band==3];
    }
    return clamp(gain,-3072,3072);
}
static void eq_reset(uint32_t track)''')
sub(f,'    eq_live[track] = 0;', '    memset(&ae[track],0,sizeof ae_t);eq_live[track] = 0;'.replace('sizeof ae_t','sizeof(ae_t)'))
sub(f,'int32_t gain = clamp(t->p[P_EQ_G0 + band], -12, 12);','int32_t gain=ae_gain(t,band);')
sub(f,'int32_t delta = EQ_DELTA[gain + 12];','''int index=(gain+3072)>>8,frac=(gain+3072)&255;
        int32_t delta=EQ_DELTA[index];
        if(frac)delta+=((EQ_DELTA[index+1]-delta)*frac)>>8;''')
sub(f,'    int32_t *streams[4] =','    ae_analyse(k,dry,n);\n    int32_t *streams[4] =')
sub('fx.c','int eq = t->p[P_EQ_G0]','int eq = ae_mode[track] | t->p[P_EQ_G0]')
sub('fx.c','(eq ? 180u : 0u)','(ae_mode[track]?220u:eq?180u:0u)')
# Preserve the native four-band editing page in FULL. LIVE combines its mids.
sub('ui.c','static int groove_visible(const page_t *pg){','''static int live_eq(const page_t *pg){
    return !groove_advanced && pg->graph==GR_TRACK_EQ && pg->id[0]==P_EQ_G0;
}
static int groove_visible(const page_t *pg){
    if(live_eq(pg))return 1;''')
sub('ui_blocks.c','    return ui.shift ? "SHIFT" : fr.on ?', '''    if(!ui.home&&!ui.shift&&!fr.on&&live_eq(cur_page()))return "3 BAND EQ";
    return ui.shift ? "SHIFT" : fr.on ?''')
sub('ui_input.c','    if(groove_clean(pg)){','''    if(live_eq(pg)){
        if(slot==3)ae_mode[song.sel]=clamp((int)ae_mode[song.sel]+steps,0,AE_COUNT-1);
        else{
            int16_t *v=&TSEL->p[P_EQ_G0];
            if(slot==1){
                int lo=v[1]<v[2]?v[1]:v[2],hi=v[1]>v[2]?v[1]:v[2];
                int d=clamp(steps,-12-lo,12-hi);
                v[1]+=d;v[2]+=d;
            }else{
                int j=slot==0?0:3;
                v[j]=clamp(v[j]+steps,-12,12);
            }
        }
        ui.force=1;return;
    }
    if(groove_clean(pg)){''')
sub('ui_input.c','    if(!ui.home && groove_quick(p)){','''    if(!ui.home && live_eq(p)){
        if(k==3)ae_mode[song.sel]=0;
        else if(k==1)TSEL->p[P_EQ_G1]=TSEL->p[P_EQ_G2]=0;
        else TSEL->p[k?P_EQ_G3:P_EQ_G0]=0;
    }else if(!ui.home && groove_quick(p)){''')
sub('ui_draw.c','    if(groove_clean(cur_page())){','''    if(live_eq(cur_page())){
        static const char *const label[]={"LOW","MID","HIGH"};
        const int16_t *g=&TSEL->p[P_EQ_G0];
        for(int j=0;j<3;j++){
            int v=j==0?g[0]:j==1?(g[1]+g[2])/2:g[3];
            if(v>0){val[0]='+';fmt_int(val+1,v);}else fmt_int(val,v);
            draw_column(j,j==1&&g[1]!=g[2]?"MID AVG":label[j],val,"dB",VR_LIVE,(v+12)*1000/24,ICON_NONE);
        }
        int a=ae_mode[song.sel]%AE_COUNT;
        draw_column(3,"AUTO EQ",ae_name[a],"",a?VR_ACCENT:VR_MID,a*1000/(AE_COUNT-1),ICON_NONE);
        return;
    }
    if(groove_clean(cur_page())){''')
sub('ui_track_eq.c','int32_t gain = clamp(t->p[P_EQ_G0 + band], -12, 12);','int32_t gain=(ae_gain(t,band)+128)>>8;')
sub('ui_track_eq.c', "char number[2] = {(char)('1' + band), 0};", """char number[2]={live_eq(cur_page())?"LMMH"[band]:(char)('1'+band),0};""")
sub('ui_graph.c','    if (pg->graph == GR_BAR)\n        h ^= (ui.cursor', '''    if(pg->graph==GR_TRACK_EQ){
        h^=ae_mode[song.sel]*233u+(uint32_t)((ae_gain(t,0)+128)>>8)*313u+(uint32_t)((ae_gain(t,3)+128)>>8)*719u;
    }
    if (pg->graph == GR_BAR)
        h ^= (ui.cursor''')
# Optional tagged data after NR01. Older projects default to OFF.
f='project.c'
sub(f,'uint8_t clean_values[NTRK][4];','uint8_t clean_values[NTRK][4],auto_eq[NTRK];')
sub(f,'if(at+4+sizeof q->clean_values>PROJ_NAME_AT(f))return 0;', '''uint32_t ae_at=at+4+sizeof q->clean_values;
        if(ae_at+4+NTRK>PROJ_NAME_AT(f))return 0;
        memcpy(b+ae_at,"AE01",4);memcpy(b+ae_at+4,q->auto_eq,NTRK);''')
sub(f,'memset(q->clean_values,0,sizeof q->clean_values);','''uint32_t ae_at=at+4+sizeof q->clean_values;
        memset(q->auto_eq,0,NTRK);
        if(ae_at+4+NTRK<=end && !memcmp(b+ae_at,"AE01",4))
            for(unsigned j=0;j<NTRK;j++)if(b[ae_at+4+j]<AE_COUNT)q->auto_eq[j]=b[ae_at+4+j];
        memset(q->clean_values,0,sizeof q->clean_values);''')
sub(f,'memcpy(p->clean_values,clean_knob,sizeof clean_knob);','memcpy(p->clean_values,clean_knob,sizeof clean_knob);memcpy(p->auto_eq,ae_mode,NTRK);')
sub(f,'memcpy(clean_knob,p->clean_values,sizeof clean_knob);','memcpy(clean_knob,p->clean_values,sizeof clean_knob);memcpy(ae_mode,p->auto_eq,NTRK);')
sub(f,'memset(clean_knob,0,sizeof clean_knob);','memset(clean_knob,0,sizeof clean_knob);memset(ae_mode,0,NTRK);')
# A queued resize may finish after the player has changed tracks.
sub('chain_simple.c','  ui.cursor%=(uint32_t)trk[k].p[P_SLEN];','  if(k==song.sel)ui.cursor%=(uint32_t)trk[k].p[P_SLEN];')
sub('chain_simple.c','trk[k].p[P_SLEN]=n;motion_rebase(&trk[k]);','trk[k].p[P_SLEN]=n;motion_rebase(&trk[k]);if(k==song.sel)ui.cursor%=n;')
exec(Path(__file__).with_name("performance_fix.py").read_text())
