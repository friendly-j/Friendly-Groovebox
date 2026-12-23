# SPDX-License-Identifier: GPL-3.0-only
# HOME: move the four cards to the bottom, keeping all canvas sizes.
def sub(f,a,b): change(f,a,None,b)
def every(f,a,b):
    p=src/f
    s=edits.get(p,p.read_bytes().decode())
    assert a in s,a
    edits[p]=s.replace(a,b)
sub('ui.c','static uint32_t large_kind(void)','''static int groove_home(void){return ui.home && !ui.layer && !ui.shift;}
static uint32_t large_kind(void)''')
sub('ui.c','if (ui.home)\n        return LK_TALL;', 'if (ui.home) return LK_OFF;')
sub('ui.c','graph_y(void) { return','graph_y(void) { if(groove_home())return 28; return')
sub('ui.c','return Y_FOOT + foot_less();','return (groove_home()?154:Y_FOOT) + foot_less();')
for f in ['ui_draw.c','ui_blocks.c']:
    every(f,'cv_blit((uint32_t)CARD_X(c), Y_LABEL','cv_blit((uint32_t)CARD_X(c), (groove_home()?196:Y_LABEL)')
sub('ui_draw.c','    lcd_fill(0, H_HEAD, 240, Y_LABEL - H_HEAD, T_BG);','''    lcd_fill(0, H_HEAD, 240, Y_LABEL - H_HEAD, T_BG);
    if(groove_home()){
        lcd_fill(0,gy+gh,240,4,T_BG);
        lcd_fill(0,192,240,4,T_BG);
        lcd_fill(0,196,3,44,T_BG);
        for(i=0;i<4;i++)lcd_fill(CARD_X(i)+CARD_W,196,i<3?2:3,44,T_BG);
        return;
    }''')
p=src/'ui_home.c'
s=p.read_bytes().decode()
edits[p]=s[:s.index('static void graph_tracks(void)')].replace('first + 977u','first + 173u*trk_ext(k) + 91u*(!t->p[P_LEVEL]) + 977u')+'''
static void graph_tracks(void){
    for(uint32_t k=0;k<NTRK;k++){
        track_t *t=&trk[k];
        uint32_t n,first=hl_bar(t,&n);
        int y=17*k,sel=k==song.sel;
        uint16_t col=T_TRK(k),bg=sel?col:T_BG,fg=sel?T_INK:T_TEXT;
        char name[40],num[5];
        sound_name(t,name);fmt_int(num,k+1);
        cv_rect(0,y,240,16,bg);
        cv_text_on(5,y+CAP_IN(S,16),&AF_S,num,sel?fg:col,bg);
        cv_text_fit(21,y+CAP_IN(S,16),&AF_S,t->p[P_MUTE]?"MUTE":trk_ext(k)?"EXT MIDI":!t->p[P_LEVEL]?"VOL OFF":name,fg,bg,76);
        for(uint32_t i=0;i<n;i++){
            const step_t *st=&t->step[first+i];
            int x=hl_cell_x(i),hit=step_on(st)||st->hit;
            cv_rect(x,y+(hit?3:7),6,hit?10:2,hit?(sel?fg:col):sel?T_INK:T_DIM);
            if(song.playing && first+i==t->seq_idx)cv_rect(x,y+14,6,2,T_TEXT);
        }
    }
}
'''
sub('ui.c','uint32_t id = ENGINES[TSEL->eng_req % NENGINES]->knob[k & 3u];','''static const uint8_t ids[]={P_SSWING,P_LEVEL,P_SLEN,P_PAN};
    uint32_t id=ids[k&3u];''')
sub('ui.c','static void groove_length(void);','static void groove_length(void);\nstatic void groove_steps(int32_t);')
sub('ui_input.c','if (mom_down() && mom_turn(k, s))','if(ui.home && k==2){if(!mom_down())groove_steps(s);continue;}\n        if (mom_down() && mom_turn(k, s))')
change('ui_draw.c','const param_desc_t *d = home_param(c, &vp);','            card_mot_of(vp);','''const param_desc_t *d = home_param(c, &vp);
            if(c==2){
                int v=chain_summary_total(song.sel);
                fmt_int(val,v);draw_column(c,"STEPS",val,"",VR_LIVE,clamp(v*1000/128,0,1000),ICON_NONE);continue;
            }
            param_format(d, *vp, val, &unit);
            if(c==3){pan_txt(val,*vp);unit="";}
''')
sub('ui_draw.c','draw_column(c, d->label, val, unit, VR_LIVE, RATIO(d, enum_rank(d, *vp)), param_icon(d, *vp));','draw_column(c, c==1?"VOLUME":d->label, val, unit, VR_LIVE, RATIO(d, enum_rank(d, *vp)), param_icon(d, *vp));')
change('chain_simple.c','static void groove_length(void){','/* Explicit edit entry','''static void groove_steps(int32_t delta){
    uint32_t k=song.sel%NTRK;
    int n=chain_summary_total(k),target=clamp(n+delta,1,128);
    if(transport_busy()){ui_message("STOP FIRST");return;}
    if(poly_meter[k] || lists.ent[k][2][0] || lists.ent[k][3][0]){
        ui_message("USE PART KNOBS");return;
    }
    if(n==target)return;
    if(!((chain_simple_mask>>k)&1u)){
        for(uint32_t j=0;j<4;j++)if(lists.snd[k][j][0]||(j&&lists.ent[k][j][0])){ui_message("TRACK HAS SONG");return;}
        if(target<=64){
            TSEL->p[P_SLEN]=target;motion_rebase(TSEL);ui.cursor%=target;ui.force=1;return;
        }
    }
    if(target<=64){
        if(chain_part_len(k,1))chain_simple_knob(1,-64);
        if(!chain_part_len(k,1))chain_simple_knob(0,target-(int)chain_part_len(k,0));
    }else{
        if(chain_part_len(k,0)!=64)chain_simple_knob(0,64);
        if(chain_part_len(k,0)==64)chain_simple_knob(1,target-64-(int)chain_part_len(k,1));
    }
}
static void groove_length(void){
    int n=chain_summary_total(song.sel);
    groove_steps((n<16?16:n<32?32:n<64?64:n<128?128:16)-n);
}
''')
# Drum editing and attack shaping. Count down 32 audio blocks after each strike.
sub('eng_drum.c','    uint8_t pad;', '    uint8_t attack;')
sub('eng_drumx.c','} drumx_lane_t;', '    uint8_t attack;\n} drumx_lane_t;')
sub('eng_drum.c','static __attribute__((noinline)) void drum_smp(','''static int8_t groove_punch[NTRK][8] __attribute__((section(".pool")));
static int groove_attack(track_t *t,uint32_t ln,uint8_t *left){
    if(!*left)return 0;
    return groove_punch[(uint32_t)(t-trk)%NTRK][ln]*(*left)--;
}
static int groove_hit(int s,int punch){
    return punch?clamp(s+((clamp(s,-65535,65535)*punch)>>11),-32767,32767):s;
}
static __attribute__((noinline)) void drum_smp(''')
sub('eng_drum.c','uint32_t ln, int32_t st)','uint32_t ln, int32_t st,int punch)')
sub('eng_drum.c','drum_smp(t, v, out, n, m, ln, L->st);','drum_smp(t, v, out, n, m, ln, L->st,punch);')
sub('eng_drum.c','voice_amp2(s, m, i)','voice_amp2(groove_hit(s,punch), m, i)')
for f,lane in [('eng_drum.c','ln'),('eng_drumx.c','lane')]:
    sub(f,'L = &K[lane];','L = &K[lane]; L->attack=32;')
    sub(f,'m = vmod_level(m, &ml,','int punch=groove_attack(t,'+lane+',&L->attack);\n    m = vmod_level(m, &ml,')
    sub(f,'soft_knee(s + (s >> 2), 24000)','soft_knee(groove_hit(s + (s >> 2),punch), 24000)')
sub('eng_drumx.c','(p[P_E1] - 64) * 3, p[P_E3] - 64 + v->groove_decay','(p[P_E1] + p[P_LTUNE0+lane] - 128) * 3, p[P_E3] - 64 + p[P_LDECAY0+lane] + v->groove_decay')
f='project.c'
sub(f,'uint8_t poly_meter[NTRK];','int8_t punch[NTRK][8];\n    uint8_t poly_meter[NTRK];')
sub(f,'pos+4u+NTRK>PROJ_NAME_AT(f)','pos+4u+NTRK+sizeof q->punch>PROJ_NAME_AT(f)')
sub(f,'memcpy(b+pos,"PM01",4);','memcpy(b+pos+4+NTRK,q->punch,sizeof q->punch);memcpy(b+pos,"PM01",4);')
sub(f,'for(t=0;t<NTRK;t++)q->poly_meter[t]', '''{
        if(pos+4u+NTRK+sizeof q->punch<=end)memcpy(q->punch,b+pos+4+NTRK,sizeof q->punch);
        }
    if(f->magic==PROJ_MAGIC8 && pos+4u+NTRK<=end && !memcmp(b+pos,"PM01",4))
        for(t=0;t<NTRK;t++)q->poly_meter[t]''')
for a,b in [('p->',''),('','p->')]:
    sub(f,'memcpy('+a+'poly_meter,'+b+'poly_meter,NTRK);','memcpy('+a+'poly_meter,'+b+'poly_meter,NTRK);memcpy('+(a or 'groove_')+'punch,'+(b or 'groove_')+'punch,sizeof groove_punch);')
sub(f,'memset(poly_meter,0,sizeof poly_meter);','memset(poly_meter,0,sizeof poly_meter);memset(groove_punch,0,sizeof groove_punch);')
sub('ui.c','if (PAGES[i].graph == GR_LANES)\n        return TSEL->eng_req % NENGINES == ENGI_DRUM;', 'if (PAGES[i].graph == GR_LANES)return drum_engine(TSEL->eng_req % NENGINES);')
sub('ui.c','GR_LANES ? ((k & 3u) == 1u','GR_LANES ? ((k & 3u) == 0u')
sub('params.c','GR_LANES ? pg->id[slot] : slot == 1u','GR_LANES ? pg->id[slot] : slot == 0u')
sub('params.c','{"LANES", FAM_EDIT','{"DRUMS", FAM_EDIT')
f='ui_input.c'
sub(f,'if (b == B_EDIT) {\n        const sheet_t *sh;', '''if(drum_track(TSEL) && !lock_held() && (b==B_SEQ || (b==B_EDIT && (ui.home || cur_page()->fam!=FAM_EDIT)))){
        uint32_t g=b==B_SEQ && !grid_on()?GR_ROLL:GR_LANES;
        if(grid_on())*page_lane_p()=ui.lane;
        else if(!ui.home && cur_page()->graph==GR_LANES)ui.lane=page_lane();
        for(uint32_t i=0;i<NPAGES;i++)if(PAGES[i].graph==g){
            ui.home=0;ui.page=i;ui.fam_last[PAGES[i].fam]=i;page_entered();ui.force=1;return 1;
        }
    }
    if (b == B_EDIT) {
        const sheet_t *sh;''')
sub(f,'lytap==LAYER_SEQ && !ui.home','lytap==LAYER_SEQ && !grid_on() && !ui.home')
sub(f,'            select_turn(s);','''            if(cur_page()->graph==GR_LANES)*page_lane_p()=clamp((int)page_lane()+s,0,7);
            else select_turn(s);''')
sub(f,'if ((pg->graph == GR_LANES || pg->graph == GR_LMIX) && slot == 0u)', '''if(pg->graph==GR_LANES && slot==1){
        int8_t *v=&groove_punch[song.sel][page_lane()];
        *v=clamp(*v+steps,-64,63);return;
    }
    if (pg->graph == GR_LMIX && slot == 0u)''')
f='ui_draw.c'
every(f,'cur_page()->graph == GR_LANES || cur_page()->graph == GR_LMIX','cur_page()->graph == GR_LMIX')
sub(f,'if ((cur_page()->graph == GR_LMIX) && c == 0u)','''if(cur_page()->graph==GR_LANES && c==1){
            int v=groove_punch[song.sel][page_lane()];
            fmt_int(val,v);draw_column(c,"PUNCH",val,"",VR_LIVE,(v+64)*1000/127,ICON_NONE);continue;
        }
        if ((cur_page()->graph == GR_LMIX) && c == 0u)''')
sub(f,'draw_column(c, (cur_page()->graph == GR_LMIX) && c == 1u','draw_column(c, cur_page()->graph==GR_LANES && c==2?"PITCH":(cur_page()->graph==GR_LANES && !c) || (cur_page()->graph == GR_LMIX && c == 1u)')
change('ui_graph.c','static void graph_lanes(const track_t *t, uint16_t c)','/* PAN as the MIXER','''static void graph_lanes(const track_t *t, uint16_t c){
    cv_text_in(0,4,240,&AF_M,drum_lane_name(t,page_lane()),c,T_BG);
    for(uint32_t i=0;i<8;i++){
        int x=3+29*i,sel=i==page_lane();
        lane_fader_of(t,i,x,82,54,t->p[P_LN0+i]*48/127,sel,c);
        lane_tile(t,i,x,90,sel);
    }
}
''')

# Use menu index 2 but store a distinct tag so old PAPER still maps to CLAIR.
sub('menu_items.c','SILLAGE_PALETTES 2u','SILLAGE_PALETTES 3u')
sub('menu_items.c','(v == UI_SKIFF_INDEX ? "NUIT" : "CLAIR")','(v==2 ? "DARK CONTRAST" : v ? "CLAIR" : "NUIT")')
sub('ui.c','palette == UI_SILLAGE_LIGHT_INDEX || palette == 2u ? UI_SILLAGE_LIGHT_INDEX : UI_SKIFF_INDEX','palette<3 ? palette : UI_SKIFF_INDEX')
sub('ui_menu.c','if (row != MI_COLOR) {','if (row != MI_COLOR || menu_get(MI_COLOR)==2u) {')
f='gfx.c'
sub(f,'if (v >= UI_THEME_TAG && v - UI_THEME_TAG < NPALETTES) return v - UI_THEME_TAG;', '''if(v==UI_THEME_TAG+6u)return 2;
    if(v==UI_THEME_TAG+2u)return 1;
    if (v >= UI_THEME_TAG && v - UI_THEME_TAG < NPALETTES) return v - UI_THEME_TAG;''')
sub(f,'return UI_THEME_TAG + i % NPALETTES;', 'return UI_THEME_TAG + (i==2?6:i%NPALETTES);')
sub(f,'return v < 20u || (v >= UI_PAL_TAG','return v==UI_THEME_TAG+6u || v < 20u || (v >= UI_PAL_TAG')
sub(f,'    if (ux_cpal) {','''    if(i==2){
        static const uint16_t colors[8]={0xfac7,0x2699,0xfe40,0x9c3f,0xfb77,0xafa6,0x4d9f,0xfe0d};
        ux.skiff=1;ux.bg=0x0841;ux.surf=0x18c3;ux.text=0xffff;ux.theme=0xfb77;ux.accent=0xffff;
        memcpy(ux.trk,colors,sizeof colors);
    }
    if (ux_cpal) {''')
sub(f,'ux.light = ux_luma(ux.bg) > 128u;', '''if(i==2 && !ux_cpal){ux.mid=0xdefb;ux.dim=0x9cf3;}
    ux.light = ux_luma(ux.bg) > 128u;''')
sub('ui_home.c','int y=17*k,sel=k==song.sel;', 'int y=17*k,sel=k==song.sel,dark=settings.palette==2 && !ux_cpal;')
sub('ui_home.c','bg=sel?col:T_BG','bg=sel?col:dark?T_SURF:T_BG')
sub('ui_home.c','cv_rect(x,y+(hit?3:7),6,hit?10:2,hit?(sel?fg:col):sel?T_INK:T_DIM);','''if(dark)cv_rect(x,y+2,6,11,hit?(sel?fg:col):sel?ux_mix(bg,T_INK,38):0x31a6);
            else cv_rect(x,y+(hit?3:7),6,hit?10:2,hit?(sel?fg:col):sel?T_INK:T_DIM);''')
# Both boards already include the same eight zones. Append on Pro to keep preset indices stable.
f='eng_drum.c'
sub(f,'(SMP_STUDIO_COUNT == NLANE && !BOARD_SMK37)','(SMP_STUDIO_COUNT == NLANE)')
sub(f,'DK_PERC, DK_USR1, DK_USR2, DK_USR3,\n                                           DRUM_HAS_STUDIO','''DK_PERC, DK_USR1, BOARD_SMK37?DK_USR1:DK_USR2, BOARD_SMK37?DK_USR1:DK_USR3,
                                           DRUM_HAS_STUDIO''')
sub(f,'};\n\nstatic const engine_t ENG_DRUM = {','''#if SMP_STUDIO_COUNT && BOARD_SMK37
    {"STUDIO DRY", {DK_STUDIO_DRY,64,64,64,64,100,0,0}, {0,100,127,100},0,0,FX(0,0,0,0),TAG(PT_DRUM)},
#endif
};

static const engine_t ENG_DRUM = {''')
sub(f,'    if (l == DV_TOM && (kit & 1u))\n        return "CONGA";','''    if(t->eng_req==ENGI_DRUM && t->p[P_E0]==DK_STUDIO_DRY){
        if(l==DV_CLAP)return "FLAM";
        if(l==DV_BELL)return "RIDE";
    }
    if (l == DV_TOM && (kit & 1u))
        return "CONGA";''')
