# SPDX-License-Identifier: GPL-3.0-only
# One delay line per track. The phaser uses the all-pass history in the same
# structure. Its phase, level and DC blocker remain independent of the flanger.
f='fx.c'
sub(f,'ins_swept(ins_t *s, const track_t *t,','ins_swept(ins_t *s, int rate, int depth, int feedback,')
sub(f,'LFO_INC[clamp(t->p[P_IA], 0, 127)] / CTL, dep = (uint32_t)clamp(t->p[P_IB], 0, 127);\n    int32_t c = clamp(t->p[P_IC], 0, 127);',
      'LFO_INC[clamp(rate,0,127)] / CTL, dep = (uint32_t)clamp(depth,0,127);\n    int32_t c = clamp(feedback,0,127);')
sub(f,'ins_filter(ins_t *s, const track_t *t,','ins_filter(ins_t *s, int cutoff, int res, int shape,')
sub(f,'sh = clamp(t->p[P_IC], 0, 127), k = 8192 - clamp(t->p[P_IB], 0, 127)', 'sh = clamp(shape,0,127), k = 8192 - clamp(res,0,127)')
sub(f,'tsvf_coef_k(&c, clamp(t->p[P_IA], 0, 127) << 8, k);','tsvf_coef_k(&c, clamp(cutoff,0,127) << 8, k);')
for fn in ('ins_filter','ins_swept'):
    sub(f,fn+'(s, t, b, n, tw);',fn+'(s,t->p[P_IA],t->p[P_IB],t->p[P_IC],b,n,tw);')
for v in ('y','v'):
    sub(f,v+' <<= 2;                                    /* ('+v+':',v+' *= 4; /* ('+v+':')
    every(f,'s->dc += (('+v+' << 8) - s->dc) >> 9;','s->dc += ('+v+' * 256 - s->dc) >> 9;')
sub(f,'/* the INSERT at rest at once', '''typedef struct {
    ins_t shared;
    uint32_t phase;
    int32_t dc, pw, fw, cw, held, count, last_filter;
    int running;
} rack_t;
static rack_t rack[NTRK] __attribute__((section(".pool")));
static int8_t rack_knob[NTRK][4] __attribute__((section(".pool")));
static inline int rack_on(unsigned i){
    const int8_t *p=rack_knob[i];
    return p[0]|p[1]|p[2]|p[3]|rack[i].running;
}
static __attribute__((noinline)) void rack_run(unsigned i,int32_t *b,uint32_t n){
    rack_t *r=&rack[i];
    ins_t *s=&r->shared;
    const int8_t *p=rack_knob[i];
    int ph=p[0],fl=p[1],cut=p[2],cr=p[3];
    if(ph||r->pw){
        uint32_t phase=s->ph;
        int dc=s->dc,w=s->w;
        s->ph=r->phase;s->dc=r->dc;s->w=r->pw;s->type=IT_PHASER;
        ins_swept(s,40,96,48,b,n,ins_mixq(ph));
        r->phase=s->ph;r->dc=s->dc;r->pw=s->w;
        s->ph=phase;s->dc=dc;s->w=w;
        if(!r->pw){
            memset(s->px,0,sizeof s->px);memset(s->py,0,sizeof s->py);
            s->fb=r->dc=0;
        }
    }
    if(fl||s->w){
        s->type=IT_FLANGER;
        ins_swept(s,40,96,48,b,n,ins_mixq(fl));
        if(!s->w){memset(s->line,0,sizeof s->line);s->dc=0;}
    }
    if(cr||r->cw){
        // Increase drive, sample hold and quantisation together. Round around
        // zero so silence stays silent. Compensate gain on the wet signal.
        int wet=ins_mixq(cr),shift=6+cr/24,hold=2+cr*cr/900;
        for(unsigned j=0;j<n;j++){
            r->cw+=clamp(wet-r->cw,-SL_SLOPE,SL_SLOPE);
            if(r->count<=0){
                int x=clamp(b[j],-65535,65535);
                int q=clamp(x*(32+cr)>>4,-16384,16384);
                int mag=((q<0?-q:q)+(1<<(shift-1)))>>shift;
                r->held=(q<0?-mag:mag)*(1<<(shift-1));r->count=hold;
            }
            r->count--;
            b[j]=pf_mix(b[j],r->held,r->cw);
        }
        if(!r->cw)r->count=0;
    }
    if(cut||r->fw){
        int w=s->w;
        if(cut)r->last_filter=cut;
        int a=r->last_filter,amount=a<0?-a:a;
        s->w=r->fw;
        ins_filter(s,a<0?127-amount*100/127:amount*106/127,34,a<0?0:127,
                   b,n,cut?ins_mixq(clamp(amount*8,0,127)):0);
        r->fw=s->w;s->w=w;
        if(!r->fw)s->lp1=s->lp2=0;
    }
    r->running=!!(r->pw|s->w|r->cw|r->fw);
}
/* the INSERT at rest at once''')
sub(f,'    track_dist(t, b, n);\n    if (t->p[P_ITYPE]', '''    track_dist(t, b, n);
    if(rack_on(k))AUDIO_FAR(rack_run)(k,b,n);
    if (t->p[P_ITYPE]''')
sub(f,'        track_dist(t, b, n);\n        int32_t side','''        track_dist(t, b, n);
        if(rack_on(track))AUDIO_FAR(rack_run)(track,b,n);
        int32_t side''')
sub(f,'60u + (eq ? 180u : 0u) +','60u + (rack_on(track)?330u:0u) + (eq ? 180u : 0u) +')
sub(f,'t->tail = t->p[P_ITYPE] ? 64 : 16;', 't->tail = (t->p[P_ITYPE] || rack_on(track)) ? 64 : 16;')
sub(f,'!(t->p[P_DIST] | t->p[P_ITYPE])','!(t->p[P_DIST] | t->p[P_ITYPE] | rack_on(track))')
sub(f,'        if (t->ins_run && !t->p[P_ITYPE])','''        if(rack[track].running)memset(&rack[track],0,sizeof(rack_t));
        if (t->ins_run && !t->p[P_ITYPE])''')
# Save the four signed settings after the punch data, without moving old fields.
f='project.c'
sub(f,'int8_t punch[NTRK][8];','int8_t punch[NTRK][8],rack_values[NTRK][4];')
sub(f,'if(pos+4u+NTRK+sizeof q->punch>PROJ_NAME_AT(f))return 0;', '''uint32_t off=pos+4u+NTRK+sizeof q->punch;
        if(off+4+sizeof q->rack_values>PROJ_NAME_AT(f))return 0;
        memcpy(b+off,"FX02",4);memcpy(b+off+4,q->rack_values,sizeof q->rack_values);''')
sub(f,'if(pos+4u+NTRK+sizeof q->punch<=end)', '''uint32_t off=pos+4u+NTRK+sizeof q->punch;
        memset(q->rack_values,0,sizeof q->rack_values);
        if(off+4+sizeof q->rack_values<=end && !memcmp(b+off,"FX02",4)){
            memcpy(q->rack_values,b+off+4,sizeof q->rack_values);
            for(unsigned i=0;i<NTRK;i++)for(unsigned j=0;j<4;j++)
                q->rack_values[i][j]=clamp(q->rack_values[i][j],j==2?-127:0,127);
        }
        if(pos+4u+NTRK+sizeof q->punch<=end)''')
sub(f,'memcpy(p->punch,groove_punch,sizeof groove_punch);','memcpy(p->punch,groove_punch,sizeof groove_punch);memcpy(p->rack_values,rack_knob,sizeof rack_knob);')
sub(f,'memcpy(groove_punch,p->punch,sizeof groove_punch);','memcpy(groove_punch,p->punch,sizeof groove_punch);memcpy(rack_knob,p->rack_values,sizeof rack_knob);')
sub(f,'memset(groove_punch,0,sizeof groove_punch);','memset(groove_punch,0,sizeof groove_punch);memset(rack_knob,0,sizeof rack_knob);')
# Each knob edits its own signed amount. Centre detent for the bipolar filter.
sub('ui.c','static const uint8_t groove_fx[]={IT_PHASER,IT_FLANGER,IT_FILTER,IT_CRUSH};','')
change('ui_input.c','        int16_t *p=TSEL->p;\n        int ty=groove_fx','    }\n    if(pg->graph==GR_STEPS','''        int8_t *v=&rack_knob[song.sel][slot];
        int a=clamp(*v+steps*4,slot==2?-127:0,127);
        *v=(*v<0 && a>0)||(*v>0 && a<0)?0:a;
        ui.force=1;return;
''')
sub('ui_input.c','if(TSEL->p[P_ITYPE]==groove_fx[k])TSEL->p[P_ITYPE]=0;', 'rack_knob[song.sel][k]=0;')
change('ui_draw.c','            int mix=TSEL->p[P_ITYPE]==groove_fx','        }\n        return;','''            int a=rack_knob[song.sel][j],mix=a<0?-a:a;
            fmt_int(val,(mix*100+63)/127);
            const char *label=j==2&&a?(a<0?"LOW PASS":"HIGH PASS"):names[j];
            draw_column(j,label,mix?val:"OFF",mix?"%":"",VR_LIVE,j==2?500+a*500/127:mix*1000/127,ICON_NONE);
''')
sub('ui_graph.c','            graph_insert(t, c);','''            if(groove_quick(cur_page())){
                static const char *const title[]={"PHASER","FLANGER","FILTER","CRUSH"};
                for(int j=0;j<4;j++){
                    int a=rack_knob[song.sel][j],y=6+j*27;
                    cv_text(6,y,&AF_S,title[j],a?T_TEXT:T_DIM);
                    cv_rect(72,y+4,156,9,T_RAISE);
                    if(j==2){
                        int w=a*78/127;
                        if(w)cv_rect(150+(w<0?w:0),y+4,w<0?-w:w,9,T_THEME);
                        cv_rect(149,y+1,2,15,T_TEXT);
                    }else if(a)cv_rect(72,y+4,156*a/127,9,T_THEME);
                }
            }else graph_insert(t, c);''')
# Do not let the quick page adjust the separate advanced insert with PRESETS.
sub('ui_input.c','} else if (g == GR_INS) {','} else if (g == GR_INS && !groove_quick(cur_page())) {')
sub('ui_layer.c','g == GR_INS ? "MIX" :','g == GR_INS && !groove_quick(cur_page()) ? "MIX" :')
# Restore the historic themes, retaining the previous three saved IDs.
sub('menu_items.c','SILLAGE_PALETTES 3u','SILLAGE_PALETTES 6u')
sub('menu_items.c','(v==2 ? "LILAC / RUST" : v ? "MINT / PLUM" : "BLUE / RED")',
    '((const char *const[]){"BLUE / RED","MINT / PLUM","LILAC / RUST","NUIT","CLAIR","DARK CONTRAST"})[v]')
sub('ui.c','palette<3 ? palette','palette<6 ? palette')
f='gfx.c'
sub(f,'if(v==UI_THEME_TAG+6u)return 2;', '''if(v>=UI_THEME_TAG+7u && v<=UI_THEME_TAG+9u)return v-UI_THEME_TAG-4u;
    if(v==UI_THEME_TAG+6u)return 2;''')
sub(f,'(i==2?6:i%NPALETTES)', '(i>=3&&i<6?i+4:i==2?6:i%NPALETTES)')
sub(f,'return v==UI_THEME_TAG+6u ||','return (v>=UI_THEME_TAG+6u && v<=UI_THEME_TAG+9u) ||')
sub(f,'const ui_pal_t *p = &UI_PALETTES[i % NPALETTES];','const ui_pal_t *p = &UI_PALETTES[i==4?1:0];')
change(f,'    ux.crypt = i == UI_CRYPT_INDEX;', '    uf.f =', '''    ux.crypt=ux.neon=ux.quark=0;
    ux.skiff=1;
''')
change(f,'    for (k = 0; k < UI_NTRK; k++)\n        ux.trk[k] = UI_TRACKS','    if (ux_cpal)', '''    static const uint16_t colors[8]={0xfac7,0x2699,0xfe40,0x9c3f,0xfb77,0xafa6,0x4d9f,0xfe0d};
    memcpy(ux.trk,colors,sizeof colors);
    if(i<3){
        static const uint16_t pair[2][3][2]={
            {{RGB(64,168,255),RGB(255,98,108)},{RGB(56,225,183),RGB(213,143,251)},{RGB(193,161,255),RGB(255,145,80)}},
            {{RGB(193,25,43),RGB(0,92,196)},{RGB(114,39,167),RGB(0,119,94)},{RGB(176,64,4),RGB(112,64,188)}}};
        ux.bg=groove_advanced?0xffff:RGB(5,11,18);
        ux.surf=groove_advanced?RGB(232,236,240):RGB(22,31,43);
        ux.text=groove_advanced?0:0xffff;
        ux.theme=pair[groove_advanced][i][0];ux.accent=pair[groove_advanced][i][1];
    }else if(i==5){
        ux.bg=0x0841;ux.surf=0x18c3;ux.text=ux.accent=0xffff;ux.theme=0xfb77;
    }
''')
sub(f,'if(!ux_cpal){ux.mid=ux.text;ux.dim=ux_mix(ux.bg,ux.text,70);}', '''if(!ux_cpal && i<3){ux.mid=ux.text;ux.dim=ux_mix(ux.bg,ux.text,70);}
    if(!ux_cpal && i==5){ux.mid=0xdefb;ux.dim=0x9cf3;}''')
sub('ui_blocks.c','cv_rect(x-2,19,text_w(&AF_S,name)+4,2,T_THEME);','cv_rect(x-2,19,text_w(&AF_S,name)+4,2,T_ACCENT);')
sub('ui_home.c','fg=sel?T_INK:T_TEXT;', 'fg=sel?0:T_TEXT;')
sub('ui_home.c','sel?ux_mix(bg,T_INK,38)','sel?ux_mix(bg,0,38)')
sub('ui_home.c','cv_text_on(5,y+CAP_IN(S,16),&AF_S,num,sel?fg:col,bg);','''if(!sel&&ux.light)cv_rect(0,y,17,16,col);
        cv_text_on(5,y+CAP_IN(S,16),&AF_S,num,sel?fg:ux.light?0:col,!sel&&ux.light?col:bg);''')
sub('ui_graph.c','uint16_t bg=active?T_THEME:T_SURF,fg=active?T_INK:T_TEXT;','uint16_t bg=active?T_TRK(song.sel):T_SURF,fg=active?0:T_TEXT;')
sub('ui_graph.c','active?T_INK:T_ACCENT);','active?0:T_ACCENT);')
sub('fx.c','y <<= 4;                                        /* (x16:', 'y *= 16; /* (x16:')
sub('fx.c','((x << 8) - s->hp)', '(x * 256 - s->hp)')
# Keep the board's 8 KiB pool margin. The slightly shorter delay line must
# wrap explicitly and divide evenly into the 32 background clear blocks.
f='fx.c'
sub(f,'65536u           /* 1.49 s: 1/4 at 40 BPM fits */','63232u           /* 1.434 s, reserving 4608 bytes for the rack */')
sub(f,'the same 128 KiB, 1.49 s each','the same buffer, 1.434 s each')
sub(f,'(fx.dly_w - dl) & (DLY_LEN - 1u)','fx.dly_w + (fx.dly_w<dl?DLY_LEN:0u) - dl')
sub(f,'fx.dly_w & (DLY_LEN - 1u)','fx.dly_w')
sub(f,'fx.dly_w++;\n        wet[i] += mulq15(x << 1, dmix);','if(++fx.dly_w==DLY_LEN)fx.dly_w=0;\n        wet[i] += mulq15(x * 2, dmix);')
sub(f,'uint32_t w = fx.dly_w & (DLY_HALF - 1u), r = (fx.dly_w - dl) & (DLY_HALF - 1u);','uint32_t w=fx.dly_w, r=w+(w<dl?DLY_HALF:0u)-dl;')
sub(f,'fx.dly_w++;','if(++fx.dly_w==DLY_HALF)fx.dly_w=0;')
sub(f,'fx.dmode = (uint8_t)want;', 'fx.dly_w=0;fx.dmode = (uint8_t)want;')
sub(f,'#define DLY_NCLR 32u','#define DLY_NCLR 32u\n_Static_assert(DLY_LEN % DLY_NCLR == 0,"whole delay clear blocks");')
exec(Path(__file__).with_name("polish.py").read_text())
