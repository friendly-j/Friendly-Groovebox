# SPDX-License-Identifier: GPL-3.0-only
# Runtime UI state only. Never serialize a mode or change a synth parameter on toggle.
sub('ui.c','static int page_visible(uint32_t i)','''static uint8_t groove_advanced;
static int groove_visible(const page_t *pg){
    switch(pg->graph){
    case GR_TRK: case GR_GLOBAL: case GR_BROWSE: case GR_BANK: case GR_SLOTS:
    case GR_LANES: case GR_ROLL: case GR_STEPS: case GR_ARP: case GR_FX:
    case GR_SCALE: case GR_CHORD: case GR_LFO: return 1;
    case GR_ADSR:return pg->id[0]==P_ATK;
    case GR_NONE:return pg->fam==FAM_EDIT && pg->id[0]==P_E0;
    default:return 0;
    }
}
static int page_visible(uint32_t i)''')
sub('ui.c','const sheet_t *sh = sheet_of(PAGES[i].graph);','''const sheet_t *sh = sheet_of(PAGES[i].graph);
    if(!groove_advanced && !groove_visible(&PAGES[i]))return 0;''')
sub('ui.c','uint32_t i, last = ui.fam_last[FAM_GLO];','''uint32_t i, last = ui.fam_last[FAM_GLO];
    if(!groove_advanced){
        ui.page=page_vis_first(!ui.home && cur_page()->fam==FAM_TRK?FAM_GLO:FAM_TRK);
        ui.home=0;page_entered();return;
    }''')
# A tap still selects LFO. Turning a knob cancels pg_down in Sillage's
# momentary control path. Test the hold after all knob input has run.
f='ui_input.c'
sub(f,'static uint8_t home_long;', '''static uint32_t mode_since;
    const uint32_t mode_bit=1u<<panel.btn[B_LFO];
    if(pressed&mode_bit)mode_since=fm1_ms;
    static uint8_t home_long;''')
sub(f,'    ui_notices();','''    if((ui.pg_down & mode_bit) && (fm1_in.buttons & mode_bit)){
        if(fm1_in.buttons!=mode_bit || !mom_down() || ui.lock || fr.on || ui.ml.on){
            ui.pg_down &= (uint16_t)~mode_bit;
        }else if((uint32_t)(fm1_ms-mode_since)>=3000u){
            ui.pg_down &= (uint16_t)~mode_bit;
            groove_advanced^=1;
            if(!groove_advanced){
                if(menu_tab()>=MTAB_SYSTEM)ui.menu_sel=MI_COLOR;
                if(!ui.home && !page_visible(ui.page))go_home();
            }
            ui.force=1;
            ui_message(groove_advanced?"ADVANCED":"LIVE");
        }
    }
    ui_notices();''')
sub(f,'if(chain_simple_navigate(cg,d))continue;', '''if(!groove_advanced && parts && (cg==GR_ROLL || cg==GR_STEPS)){
            int next=cg==GR_ROLL?(int)(lists.cur[ck]&3u)+d:d>0?0:(int)chain_simple_count(ck)-1;
            if(!transport_busy() && next>=0 && next<(int)chain_simple_count(ck)){
                if(chain_simple_go(ck,next)){chain_simple_page(GR_ROLL);ui.cursor=0;}
            }else page_step(d);
            continue;
        }
        if(chain_simple_navigate(cg,d))continue;''')
# Filter the hardware menu only. External editor still sees all settings.
f='ui_menu.c'
sub(f,'static void menu_dots(void);','''static uint32_t groove_tabs(void){return groove_advanced?MTAB_COUNT:MTAB_SYSTEM;}
static void menu_dots(void);''')
every(f,'k < MTAB_COUNT;','k < groove_tabs();')
every(f,'MTAB_COUNT - 1u','groove_tabs() - 1u')
sub(f,'% MTAB_COUNT;', '% groove_tabs();')
change('ui_draw.c','        if (home_lanes() && !ui_hints_off)', '        if ((home_lanes() && !ui_hints_off) || hints)', '''        if (home_lanes() && !ui_hints_off)
            cv_text_on(8,ly,&AF_S,
#if BOARD_SMK37
                groove_advanced?"ADVANCED   REPEAT 3S":"LIVE   REPEAT 3S",
#else
                groove_advanced?"ADVANCED   LFO 3S":"LIVE   LFO 3S",
#endif
                T_TEXT,T_BG);
''')
sub('ui_draw.c','lvl == 1 ? T_ACCENT : lvl == 0 ? T_MID : T_THEME','0xf986')
sub('gfx.c','0x9c3f,0xfb77,','0x9c3f,0xffff,')
sub('gfx.c','ux.theme=0xfb77;', 'ux.theme=0xffff;')
sub('ui_home.c','bg=sel?col:dark?T_SURF:T_BG','bg=sel?(dark?T_TEXT:col):dark?T_SURF:T_BG')
# Sillage only exposes indices 0..2. Elide decorations for the retired
# CRYPT, NEON and QUARK palettes to recover space for the new kit bank.
for file in ('ui_graph.c','ui_draw.c'):
    for retired in ('crypt','neon','quark'):
        every(file,'ux.'+retired,'0')
# These are ordinary DRUM presets, appended after all stock IDs. A missing
# optional bank uses the built-in acoustic kit, never an unrelated USR slot.
sub('eng_drum.c','};\n\nstatic const engine_t ENG_DRUM = {','''    {"LIVE ROOM", {DK_STUDIO_DRY,64,64,64,64,100,0,0}, {0,100,127,100},0,0,FX(0,0,0,8),TAG(PT_DRUM)},
    {"ROCK ARENA",{DK_STUDIO_DRY,61,64,64,64,100,0,18},{0,100,127,100},0,0,FX(17,0,0,66),
      MORE({P_LTUNE0,57},{P_LTUNE1,69},{P_LN3,106},{P_LN4,104}),TAG(PT_DRUM)},
    {"DISCO FUNK",{DK_STUDIO_DRY,67,64,40,64,100,0,5},{0,100,127,100},0,0,FX(6,0,0,12),
      MORE({P_LDECAY0,-8},{P_LTUNE1,74},{P_LDECAY4,-10},{P_LN7,100}),TAG(PT_DRUM)},
    {"JAZZ CLUB",{DK_STUDIO_DRY,63,49,64,64,100,0,0},{0,100,127,100},0,0,FX(0,0,0,26),
      MORE({P_LN0,100},{P_LN1,106},{P_LN2,94},{P_LN3,112}),TAG(PT_DRUM)},
    {"VINTAGE TAPE",{DK_STUDIO_DRY,57,35,54,64,100,0,24},{0,100,127,100},0,0,FX(18,5,0,13),
      MORE({P_DTONE,-24},{P_LN3,98},{P_LN4,92},{P_LN7,88}),TAG(PT_DRUM)},
    {"BIG 80S",{DK_STUDIO_DRY,59,64,50,64,100,0,12},{0,100,127,100},0,0,FX(12,17,6,83),
      MORE({P_LTUNE1,54},{P_LDECAY1,-10},{P_LTUNE5,48},{P_LN3,99}),TAG(PT_DRUM)},
};
#define ROOM_START (NELEM(DRUM_PRESETS)-6u)
static uint32_t groove_room(void){
    for(uint32_t s=0;s<SMP_SHOWN;s++){
        char name[9];
        if(usr_nz[s]!=8)continue;
        smp_user_name(s,name);
        if(memcmp(name,"LIVEROOM",8))continue;
        uint32_t i=0;while(i<8 && drum_user_zone(s,i))i++;
        if(i==8)return DK_USR1+s;
    }
    return DK_STUDIO_DRY;
}

static const engine_t ENG_DRUM = {''')
sub('ui.c','p[P_ATK] = e->presets[pi].env[0];','''if(e==&ENG_DRUM && pi>=ROOM_START)p[P_E0]=groove_room();
    p[P_ATK] = e->presets[pi].env[0];''')
sub('ui.c','    preset_fill(t->p, e, pi);','''    preset_fill(t->p, e, pi);
    if(e==&ENG_DRUM && pi>=ROOM_START && t==TSEL && t->p[P_E0]==DK_STUDIO_DRY)
        ui_message("USING STUDIO DRY");''')
# Persistent mode indicator, independent of hints and transient messages.
f='ui_blocks.c'
sub(f,'static void draw_head_blocks(void)','''static int32_t groove_badge(int32_t x){
    const char *name=groove_advanced?"ADVANCED":"LIVE";
    const uint16_t bg=RGB(5,12,22);
    cv_rect(x-2,3,text_w(&AF_S,name)+4,17,bg);
    return cv_text_on(x,HEAD_SY,&AF_S,name,groove_advanced?0xffff:RGB(122,210,255),bg);
}
static void draw_head_blocks(void)''')
sub(f,'sig = str_hash(str_hash(id','sig = groove_advanced*317u + str_hash(str_hash(id')
sub(f,'if (ui.home) {\n        GFX_HOOK_ALIGN','if (ui.home && !msg) {\n        GFX_HOOK_ALIGN')
sub(f,'    lx = x;','''    x = groove_badge(x + (ui.home && !msg ? 6 : 0));
    lx = x + 4;''')
sub(f,'str_cpy(h, head_title(pn), sizeof h);','text_fit(h,sizeof h,head_title(pn),&AF_S,r-lx-(scope[0]?text_w(&AF_S,scope)+5:0));')
sub(f,'(!scope[0] || x - 22 >= lx + text_w(&AF_S, scope))','(x - 22 >= lx + text_w(&AF_S, scope))')
sub(f,'if (mark) {                                     /* ((Skiff phase 5)','if (mark && x-text_w(&AF_S,mk)>=lx) {           /* ((Skiff phase 5)')
sub('ui_menu.c','ui.menu == 2 ? "ABOUT / CREDITS" : "MENU", T_TEXT);','''ui.menu == 2 ? "ABOUT" : "MENU", T_TEXT);
    groove_badge(50);''')
for file in ['transpose_draw.c','evolve_draw.c']:
    sub(file,'cv_blit(0, 0);','groove_badge(6);cv_blit(0, 0);')
sub('chain_simple.c','cv_text_in(0,4,240,&AF_M,"CHAIN / LIVE RECORD"','groove_badge(6);cv_text_in(60,4,180,&AF_M,"CHAIN / LIVE RECORD"')
sub('ui_input.c','ui_message(groove_advanced?"ADVANCED":"LIVE");','/* Persistent header replaces the temporary mode notice. */')
every('ui_draw.c','groove_advanced?"ADVANCED   LFO 3S":"LIVE   LFO 3S"','"MODE   LFO 3S"')
every('ui_draw.c','groove_advanced?"ADVANCED   REPEAT 3S":"LIVE   REPEAT 3S"','"MODE   REPEAT 3S"')
# Draw the Friendly Groove waveform and smile directly on the LCD canvas.
change('ui_draw.c','static const char *const SPLASH_LINES[]','static void draw_uboot(void)', '''static void draw_splash(void){
    const uint16_t bg=RGB(5,12,22), blue=RGB(122,210,255);
    static const uint8_t bars[]={10,26,44,22,60,32,16,32,60,22,44,26,10};
    lcd_fill(0,0,240,240,bg);
    cv_begin(240,116,bg);
    for(int i=0;i<13;i++){
        int h=bars[i];
        cv_rrect(44+12*i,41-h/2,8,h,4,i==4||i==8?0xffff:blue,bg);
    }
    for(int x=-38;x<=38;x++)
        cv_rect(120+x,94-(x*x+32)/64,1,7,blue);
    cv_blit(0,28);
    cv_begin(240,66,bg);
    cv_text_in(0,2-AF_M_CAP_Y,240,&AF_M,"F R I E N D L Y",blue,bg);
    cv_text_in(0,24-AF_L_CAP_Y,240,&AF_L,"G R O O V E",0xffff,bg);
    cv_blit(0,154);
    lcd_sync();
}
''')

change('ui_menu.c','    GFX_HOOK_ALIGN(0, HEAD_MY + AF_M_CAP_Y','ui.menu == 2 ? "ABOUT"', '    cv_text(5, HEAD_MY, &AF_M, ')
