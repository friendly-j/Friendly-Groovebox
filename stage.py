# SPDX-License-Identifier: GPL-3.0-only
# Mode palettes use the three existing preference IDs. Keep custom colours intact.
sub('ui.c','static uint8_t groove_advanced;','')
sub('gfx.c','static const uint8_t *ux_cpal;', 'static uint8_t groove_advanced;\nstatic const uint8_t *ux_cpal;')
change('gfx.c','    if(i==2){','    if (ux_cpal)', '''    {
        static const uint16_t highlight[2][3]={
            {RGB(64,168,255), RGB(56,225,183), RGB(193,161,255)},
            {RGB(193,25,43), RGB(114,39,167), RGB(176,64,4)}};
        ux.skiff=1;
        ux.bg=groove_advanced?0xffff:RGB(5,11,18);
        ux.surf=groove_advanced?RGB(232,236,240):RGB(22,31,43);
        ux.text=groove_advanced?0:0xffff;
        ux.theme=ux.accent=highlight[groove_advanced][i%3];
        for(k=0;k<UI_NTRK;k++)ux.trk[k]=ux.theme;
    }
''')
sub('gfx.c','if(i==2 && !ux_cpal){ux.mid=0xdefb;ux.dim=0x9cf3;}','if(!ux_cpal){ux.mid=ux.text;ux.dim=ux_mix(ux.bg,ux.text,70);}')
sub('menu_items.c','(v==2 ? "DARK CONTRAST" : v ? "CLAIR" : "NUIT")','(v==2 ? "LILAC / RUST" : v ? "MINT / PLUM" : "BLUE / RED")')
sub('ui_menu.c','row != MI_COLOR || menu_get(MI_COLOR)==2u','row != MI_COLOR || !ux_cpal')
sub('ui_input.c','groove_advanced^=1;', 'groove_advanced^=1;theme_apply();')
sub('ui_draw.c','if (!ui.design_track || !ui.design_color || fam != FAM_EDIT)', 'if (!ux_cpal || !ui.design_track || !ui.design_color || fam != FAM_EDIT)')
sub('ui_draw.c','if(!ui.home&&!ui.menu&&!ui.confirm&&!ui.layer&&chain_simple_mode', 'if(ux_cpal&&!ui.home&&!ui.menu&&!ui.confirm&&!ui.layer&&chain_simple_mode')
sub('ui_home.c','dark=settings.palette==2 && !ux_cpal','dark=!ux_cpal')
sub('ui_home.c','bg=sel?(dark?T_TEXT:col):dark?T_SURF:T_BG','bg=sel?col:dark?T_SURF:T_BG')
sub('ui_home.c',':0x31a6',':ux_mix(T_SURF,T_TEXT,16)')
change('ui_blocks.c','    const uint16_t bg=RGB(5,12,22);','\n}', '''    cv_rect(x-2,19,text_w(&AF_S,name)+4,2,T_THEME);
    return cv_text_on(x,HEAD_SY,&AF_S,name,T_TEXT,T_BG);''')
sub('ui_draw.c','cv_icon_mid(bx, H_HEAD / 2, 24, batt_icon(lvl), 0xf986, T_BG);','''uint16_t back=ux.light?0x4208:T_BG;
    if(ux.light)cv_rect(bx,4,24,16,back);
    cv_icon_mid(bx,H_HEAD/2,24,batt_icon(lvl),0xffff,back);''')
sub('felucca.c','"Sillage 3.9.1"','"Friendly Groove"')
sub('ui_menu.c','"SKIFF", T_THEME','"FRIENDLY GROOVE", T_THEME')
sub('ui_menu.c','"Groovebox on Felucca"','"Based on Sillage by T-TAURI"')
sub('ui_menu.c','&AF_M, FELUCCA_VERSION,','&AF_M, "FM-1 / SMK-37 PRO",')
# Draw ears and earcups over a circular headphone band.
change('ui_draw.c','    static const uint8_t bars[]={10','    cv_blit(0,28);','''    lcd_fill(0,0,240,240,bg);
    cv_begin(240,116,bg);
    for(int y=0;y<66;y++)for(int x=-60;x<=60;x++){
        int r=x*x+(y-63)*(y-63);
        if(r<=3600 && r>2809)cv_rect(120+x,y,1,1,blue);
    }
    for(int d=-1;d<=1;d+=2){
        cv_rrect(112+d*57,53,16,38,6,blue,bg);
        cv_rect(120+d*47-2,54,5,35,0xffff);
        for(int y=0;y<37;y++){
            int w=y*32/37;
            cv_rect(120+d*38-(d>0?w:0),20+y,w+1,1,0xffff);
            if(y>10 && y<32){
                int a=(y-10)*2/3;
                cv_rect(120+d*32-(d>0?a:0),20+y,a+1,1,blue);
            }
        }
    }
    for(int j=0;j<65;j++){
        int y=j-32,w=40-y*y/106;
        if(j>52)w-=(j-52)*(j-52)/6;
        cv_rect(120-w,41+j,2*w+1,1,0xffff);
    }
    for(int d=-1;d<=1;d+=2){
        cv_rect(115+d*19,61,10,14,bg);
        cv_rect(117+d*19,63,3,4,blue);
        for(int j=0;j<2;j++)cv_line_t(120+d*25,80+j*6,120+d*43,78+j*10,bg,2);
        cv_line_t(120,82,120+d*6,87,bg,2);
        cv_line_t(120+d*6,87,120+d*11,83,bg,2);
    }
    for(int j=0;j<6;j++)cv_rect(115+j,76+j,11-2*j,1,bg);
''')
# Internal tempo. Split long products before scaling, preserving the remainder.
sub('params.c','F_BPM, 40, 240, 120','F_BPM, 1, 240, 120')
sub('core.h','track_swing(t) * (int32_t)base / 250','(uint32_t)track_swing(t) * base / 250u')
sub('seq.c','t->p[P_ASWING] * (int32_t)period / 250','(uint32_t)t->p[P_ASWING] * period / 250u')
sub('seq.c','/* an arp step starts','''static inline uint32_t groove_gate(uint32_t n,uint32_t v){
    return (n>>7)*v+(((n&127u)*v)>>7);
}
/* an arp step starts''')
for p in ['P_AGATE','P_SGATE']:
    sub('seq.c','period * (uint32_t)t->p['+p+'] / 128u','groove_gate(period,t->p['+p+'])')
sub('seq.c','step_samples(t, period, f) / hits * (uint32_t)t->p[P_SGATE] / 128u','groove_gate(step_samples(t,period,f)/hits,t->p[P_SGATE])')
sub('seq.c','rem * div_samples((uint32_t)t->p[P_SDIV]) / u','(div_samples(t->p[P_SDIV])/u)*rem + (div_samples(t->p[P_SDIV])%u)*rem/u')
sub('seq.c','int32_t target, loop;', 'uint32_t target, loop;')
sub('seq.c','loop = (int32_t)start;', 'loop = start;')
change('seq.c','    target = (int32_t)(((elapsed','    for (i = 0, start = 0;', '''    target = ((elapsed + grid/2u)/grid)*grid;
    if(target>=loop || loop-elapsed < (target>elapsed?target-elapsed:elapsed-target))target=0;
''')
change('seq.c','        int32_t delta = target - (int32_t)start;', '        if (distance < best', '''        uint32_t distance=target<start?start-target:target-start;
        int32_t offset=unit?(int32_t)((distance+unit/2u)/unit):0;
        if(target<start)offset=-offset;
''')
# Expose existing DSP with a four-mix shortcut. One insert per track.
f='params.c'
change(f,'    {"FX MIX",','    {"REVERB SEND TONE",','')
sub(f,'    {"INSERT FX",','''    {"FX MIX", FAM_FX, SC_TRACK, GR_FX, {P_DIST,P_CHOR,P_DLY,P_REV}},
    {"FX 2", FAM_FX, SC_TRACK, GR_INS, {P_IMIX,P_IMIX,P_IMIX,P_IMIX}},
    {"INSERT FX",''')
change(f,'    {"SCALE", FAM_SCL','    {"FOLLOW", FAM_SCL','''    {"CHORD", FAM_SCL, SC_TRACK, GR_CHORD, {P_CHRD,P_VOIC,P_STRUM,P_SDIR}},
    {"SCALE", FAM_SCL, SC_TRACK, GR_SCALE, {P_ROOT,P_SCALE,P_QUANT,P_TRANS}},
''')
sub('ui.c','case GR_SCALE: case GR_CHORD:', '''return 1;case GR_INS:return pg->id[0]==P_IMIX;
    case GR_ARP2: case GR_SCALE: case GR_CHORD:''')
sub('ui.c','static int groove_visible','''static uint8_t groove_favs;
static const uint8_t groove_fx[]={IT_PHASER,IT_FLANGER,IT_FILTER,IT_CRUSH};
static int groove_quick(const page_t *p){return p->graph==GR_INS && p->id[0]==P_IMIX;}
static int groove_visible''')
sub('ui_draw.c','    if (cur_page()->graph == GR_BROWSE) {','''    if(groove_quick(cur_page())){
        static const char *const names[]={"PHASER","FLANGER","FILTER","CRUSH"};
        for(int j=0;j<4;j++){
            int mix=TSEL->p[P_ITYPE]==groove_fx[j]?TSEL->p[P_IMIX]:0;
            fmt_int(val,(mix*100+63)/127);
            draw_column(j,names[j],mix?val:"OFF",mix?"%":"",VR_LIVE,mix*1000/127,ICON_NONE);
        }
        return;
    }
    if (cur_page()->graph == GR_BROWSE) {''')
sub('ui_input.c','    if(pg->graph==GR_STEPS && slot<=1u){','''    if(groove_quick(pg)){
        int16_t *p=TSEL->p;
        int ty=groove_fx[slot],same=p[P_ITYPE]==ty;
        int mix=clamp((same?p[P_IMIX]:0)+steps*4,0,127);
        if(!same && !mix)return;
        if(!same){
            p[P_IA]=ty==IT_FILTER?60:ty==IT_CRUSH?76:40;
            p[P_IB]=ty==IT_FILTER?24:96;
            p[P_IC]=ty==IT_CRUSH?64:48;
        }
        p[P_IMIX]=mix;p[P_ITYPE]=mix?ty:0;ui.force=1;return;
    }
    if(pg->graph==GR_STEPS && slot<=1u){''')
# Standalone LIVE filter. ADVANCED keeps the full catalogue.
sub('ui.c','    uint32_t list = ui.preset_lists','    if(!groove_advanced && groove_favs)return 1;\n    uint32_t list = ui.preset_lists')
sub('ui_draw.c','draw_column(3,"ENG",ENGINES[TSEL->eng_req]->name','''if(!groove_advanced)draw_column(3,"FAV ONLY",groove_favs?"ON":"OFF","",VR_LIVE,-1,ICON_NONE);
        else draw_column(3,"ENG",ENGINES[TSEL->eng_req]->name''')
sub('ui_input.c','            ui.preset_lists[song.sel%NTRK]=','''            if(!groove_advanced && groove_favs){ui_message("K4: FAV ONLY");return;}
            ui.preset_lists[song.sel%NTRK]=''')
sub('ui_input.c','        else select_engine(eng_step_for(song.sel,TSEL->eng_req,steps));','''        else if(!groove_advanced){
            groove_favs=steps>0;
            ui.force=1;
            if(groove_favs){uint32_t n;preset_pos(&n);if(!n)ui_message("K3: ADD FAVORITE");}
        }else select_engine(eng_step_for(song.sel,TSEL->eng_req,steps));''')
sub('ui_input.c','if (shift_held() && sel_shift(s)) {','''if(shift_held() && (ui.home || cur_page()->graph==GR_BROWSE)){
            shift_mark();home_long=0;
            if(!groove_advanced && groove_favs)ui_message("K4: FAV ONLY");
            else {
                int cat=((int)list_mode()+(s>0?1:PT_N))%(PT_N+1);
                edit_family(cat<2?cat+PT_N-1:cat-2);
                ui.force=1;
            }
        }else if (shift_held() && sel_shift(s)) {''')
# Reset controls deliberately scoped to editable parameters.
sub('ui_input.c','#define REC_DOUBLE_MS','''static int groove_reset(const page_t *p,uint32_t k){
    int16_t *v=0;
    if(!ui.home && p->graph==GR_BROWSE && !k){
        uint32_t u=user_of(TSEL);
        if(u<UP_SLOTS)up_load(u);
        else if(TSEL->preset<ENGINES[TSEL->eng_req]->npresets)apply_preset(TSEL->preset);
        else {ui_message("NO PRESET");return 1;}
        ui.force=1;ui_message("PRESET RELOADED");return 1;
    }
    if(!ui.home && groove_quick(p)){
        if(TSEL->p[P_ITYPE]==groove_fx[k])TSEL->p[P_ITYPE]=0;
    }else if(!ui.home && p->graph==GR_LANES && k==1){
        groove_punch[song.sel][page_lane()]=0;
    }else{
        if(ui.home?k==2:!(p->fam==FAM_FX || p->fam==FAM_ARP || p->fam==FAM_SCL ||
            p->graph==GR_GLOBAL || p->graph==GR_LFO || p->graph==GR_ADSR || p->graph==GR_LANES ||
            (p->fam==FAM_EDIT && p->scope==SC_ENGINE)))return 0;
        const param_desc_t *d=ui.home?home_param(k,&v):page_desc(p,k,&v);
        if(!d || !v)return 0;
        *v=d->def;
    }
    ui.force=1;ui_message("RESET");return 1;
}
#define REC_DOUBLE_MS''')
sub('ui_input.c','        if(ui.home && k==2){','''        if(shift_held() && !mom_down() && groove_reset(pg,k)){
            shift_mark();home_long=0;continue;
        }
        if(ui.home && k==2){''')
sub('ui_layer.c','        m[6 + i] = ALL[i < 3u && sel ? 6u + i : i];','''        m[6 + i] = ALL[i < 3u && sel ? 6u + i : i];
    if(ui.home||g==GR_BROWSE)m[6]=(smap_t){"+ PRESETS","CATEGORY",2};
    if(g==GR_BROWSE)m[7]=(smap_t){"+ K1","RELOAD",2};
    else if(!sel && (ui.home || cur_page()->fam==FAM_FX || cur_page()->fam==FAM_EDIT))
        m[7]=(smap_t){"+ KNOB","RESET",2};''')
# Selected-track voices include keyboard, MIDI and sequencer notes.
change('ui_graph.c','/* Sillage: frequency bands','/* oscilloscope of the output','''static void groove_scope(void){
    char names[96]={0};
    uint8_t on[12]={0},seen[128]={0};
    int n=0;
    for(int i=0;i<NVOICE;i++){
        const voice_t *v=&TSEL->v[i];unsigned key=v->note;
        if(!v->active || !v->gate || key>127)continue;
        seen[key]=1;on[key%12]=1;
    }
    for(int i=0;i<128 && n<89;i++)if(seen[i]){
        if(n)names[n++]=' ';
        note_name(names+n,i);n=str_len(names);
    }
    cv_text_in(0,3,240,&AF_M,n?names:"PLAY A NOTE",T_TEXT,T_SURF);
    unsigned w=scope_w;
    int prev=54;
    for(int i=0;i<240;i++){
        int s=scope_buf[(w+i)&(SCOPE_N-1)];
        groove_pixels[i]=s;
        int y=54-clamp(s/600,-28,28);
        if(i)cv_line(i-1,prev,i,y,T_THEME);
        prev=y;
    }
    static const uint8_t keys[]={0,2,4,5,7,9,11};
    for(int j=0;j<7;j++){
        int k=keys[j],x=8+j*32;
        uint16_t bg=on[k]?T_THEME:0xffff;
        cv_rect(x,87,31,45,bg);
        cv_text_in(x,116,31,&AF_S,N_NOTE[k],on[k]?T_INK:0,bg);
    }
    for(int j=0;j<6;j++)if(j!=2)
        cv_rect(31+j*32,87,17,26,on[keys[j]+1]?T_THEME:0);
}

''')
sub('ui_graph.c','sillage_scope();','groove_scope();')
# HOME length changes publish one byte. The audio thread updates only the
# active part at step edges. Pattern creation and storage stay on the UI side.
sub('seq.c','static volatile uint8_t poly_pending_len','''static volatile uint8_t groove_total[NTRK],groove_part[NTRK];
static uint32_t groove_len(uint32_t k){
    uint32_t n=groove_total[k];
    return n<=64?n:groove_part[k]?n-64:64;
}
static volatile uint8_t poly_pending_len''')
sub('project.c','memset((void*)poly_live_len,0,sizeof poly_live_len);','''memset((void*)poly_live_len,0,sizeof poly_live_len);
    memset((void*)groove_total,0,sizeof groove_total);''')
sub('launch.c','    if(poly_live_len[k])t->p[P_SLEN]=poly_live_len[k];','''    if(groove_total[k]){
        groove_part[k]=(uint8_t)q->slot;
        t->p[P_SLEN]=groove_len(k);
    }else if(poly_live_len[k])t->p[P_SLEN]=poly_live_len[k];''')
sub('launch.c','if (!launch_q[k].armed || !launch_due(t, len, period))','''if (!launch_q[k].armed ||
        (groove_total[k] && groove_total[k]<=64 && launch_q[k].slot==1 && launch_q[k].adv) ||
        (!(groove_total[k] && groove_total[k]<=64 && groove_part[k] && launch_q[k].adv) && !launch_due(t, len, period)))''')
sub('seq.c','        uint32_t apply_timing=','''        if(groove_total[pk] && len!=groove_len(pk)){
            uint32_t next=groove_len(pk);
            if(t->seq_pos>=0x7fffffffu || t->seq_idx>=next){
                t->seq_idx=(uint16_t)(next-1);t->seq_cnt=0;
            }
            t->p[P_SLEN]=len=ln=next;
            t->nud=0;t->rat_left=0;poly_live_redraw=1;
        }
        uint32_t apply_timing=''')
sub('ui.c','static void groove_steps(int32_t);','static void groove_steps(int32_t);\nstatic void groove_finish(uint32_t);')
sub('ui.c','  uint32_t pending=poly_pending_len[k],len=poly_live_len[k];','''  if(groove_total[k])groove_finish(k);
  uint32_t pending=poly_pending_len[k],len=poly_live_len[k];''')
f='chain_simple.c'
sub(f,'static void chain_simple_knob(uint32_t slot,int32_t steps){\n uint32_t k=song.sel%NTRK,old;', '''static void groove_resize_part(uint32_t k,uint32_t slot,int32_t steps){
 uint32_t old;''')
sub(f,'static void groove_steps(int32_t delta){','''static void chain_simple_knob(uint32_t slot,int32_t steps){
    groove_resize_part(song.sel%NTRK,slot,steps);
}
static void groove_finish(uint32_t k){
    int n=groove_total[k];
    groove_total[k]=0;
    if(n<=64 && lists.ent[k][1][0])groove_resize_part(k,1,-64);
    if(n<=64 && lists.ent[k][1][0])return;
    if(n<=64 && !((chain_simple_mask>>k)&1u)){
        trk[k].p[P_SLEN]=n;motion_rebase(&trk[k]);
    }else{
        groove_resize_part(k,0,(n>64?64:n)-(int)chain_part_len(k,0));
        if(n>64)groove_resize_part(k,1,n-64-(int)chain_part_len(k,1));
    }
    if(trk_keep(k))ui_message("STOP TO SAVE");
    ui.force=1;
}
static void groove_play_len(uint32_t k,uint32_t n){
    launch_t *q=&launch_q[k];
    if(lists.song || lists.cur[k]>1 || poly_pending_len[k] || poly_live_len[k] ||
       q->done || (q->armed && !q->adv)){ui_message("TIMING BUSY");return;}
    if(!((chain_simple_mask>>k)&1u)){
        for(int j=0;j<4;j++)if(lists.snd[k][j][0] || (j && lists.ent[k][j][0])){
            ui_message("TRACK HAS SONG");return;
        }
    }
    if(n>64 && !lists.ent[k][1][0]){
        if(!chain_simple_reserve(k,0)){ui_message("PATTERNS FULL");return;}
        if(!trk_pid[k])trk_pid[k]=lists.ent[k][0][0];
        if(!chain_simple_reserve(k,1)){ui_message("PATTERNS FULL");return;}
        chain_simple_links(k);
        chain_simple_mode=1;chain_simple_mask|=1u<<k;
    }
    fm1_irq_off();
    if(!q->done){
        groove_part[k]=lists.cur[k];
        groove_total[k]=n;
        if(n<=64 && q->armed && q->adv && q->slot==1)q->armed=0;
    }
    fm1_irq_on();
    ui.force=1;
}
static void groove_steps(int32_t delta){''')
sub(f,'    if(transport_busy()){ui_message("STOP FIRST");return;}\n    if(poly_meter[k]', '    if(poly_meter[k]')
sub(f,'    if(n==target)return;','''    if(n==target)return;
    if(song.playing){groove_play_len(k,target);return;}
    if(transport_busy()){ui_message("WAIT");return;}''')
sub(f,'static uint32_t chain_summary_total(uint32_t k){','''static uint32_t chain_summary_total(uint32_t k){
 if(groove_total[k])return groove_total[k];''')
sub('bank.c','        if (!lists.song && !automatic)','''        if(groove_total[k] && groove_total[k]<=64 && !cur)continue;
        if (!lists.song && !automatic)''')
sub('ui_input.c','if(pg->graph==GR_STEPS && slot<=1u){','''if(pg->graph==GR_STEPS && slot<=1u){
        if(groove_total[song.sel]){ui_message("USE HOME STEPS");return;}''')
sub('ui_input.c','if ((pressed >> panel.btn[B_OCTDN]) & 1u) { groove_length(); return; }','if ((pressed >> panel.btn[B_OCTDN]) & 1u) { if(!transport_busy())groove_length();return; }')
sub('fx.c','>> sh) << sh;', '>> sh) * (1 << sh);')
# Multiplication gives defined C semantics for signed audio samples.
every('eng_analog.c','s = y << 1;', 's = y * 2;')
for value in ('fx.cho_y','yl','yr','cho_read(cho_sweep(0u, fx.cho_ph, depth))'):
    every('fx.c',value+' << 1',value+' * 2')
sub('fm6_core.c','fm6_sin((int32_t)(l->phase >> 8)) << 8','fm6_sin((int32_t)(l->phase >> 8)) * 256')
exec(Path(__file__).with_name("rack.py").read_text())
