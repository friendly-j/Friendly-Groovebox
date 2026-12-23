# SPDX-License-Identifier: GPL-3.0-only
# Reproduced while sweeping the full preset bank over a running pattern.
for f,old,new in [
 ('eng_analog.c','16000) << 1;', '16000) * 2;'),
 ('eng_analog.c','(uint32_t)((m->shape - (64 << 8)) << 15)','((uint32_t)(m->shape - (64 << 8)) << 15)'),
 ('eng_fm6.c','lvl << 16','lvl * 65536'),
 ('eng_formant.c','(x << 6)','(x * 64)'),
 ('eng_trio.c','voice_amp2(y << 1,','voice_amp2(y * 2,'),
 ('eng_sample.c','(s >> sh) << sh','(s >> sh) * (1 << sh)'),
 ('fm6_core.c','FM6_OP_LOOP(phase + in[i],','FM6_OP_LOOP((uint32_t)phase + (uint32_t)in[i],'),
 ('drum_voice.c','((int32_t)(e >> 1) * c->g[0]) >> 15','((int64_t)(e >> 1) * c->g[0]) >> 15'),
 ('drumx_voice.c','clamp((OUT) << 1,','clamp((OUT) * 2,')]:
    every(f,old,new)
# Use the existing nest-safe interrupt guard while publishing parameters,
# including the engine remaps made by SAMPLE and GRAIN factory sounds.
f='ui.c'
sub(f,'    if(replacement!=255u){t->eng_req=', '''    if(!e->npresets){load_end(t);return;}
    uint32_t guard=motion_guard();
    if(replacement!=255u){t->eng_req=''')
change(f,'    if (!e->npresets) {\n        load_end(t);','    pi = preset_orig(e, pi % e->npresets);','')
sub(f,'    if(e==&ENG_DRUM && pi>=ROOM_START && t==TSEL && t->p[P_E0]==DK_STUDIO_DRY)\n        ui_message("USING STUDIO DRY");','')
sub(f,'    fm6_track_loaded(t);                              /* FM6: the preset\'s patch (its SLOT) */','''    fm6_track_loaded(t);
    motion_unguard(guard);
    if(e==&ENG_DRUM && pi>=ROOM_START && t==TSEL && t->p[P_E0]==DK_STUDIO_DRY)
        ui_message("USING STUDIO DRY");''')
# Use the requested sound on an engine change, avoiding a second, intermediate load.
sub(f,'static int set_engine_of(track_t *t, uint32_t ei)\n{','static int engine_preset(track_t *t, uint32_t ei, uint32_t preset)\n{')
sub(f,'    apply_preset_to(t, 0);\n    fm1_irq_on();','    apply_preset_to(t, preset);\n    fm1_irq_on();')
sub(f,'static void apply_preset(uint32_t pi) {','''static int set_engine_of(track_t *t,uint32_t ei){return engine_preset(t,ei,0);}
static void apply_preset(uint32_t pi) {''')
change(f,'    } else if (e == TSEL->eng_req || !select_engine(e))','    if(!list_mode()){home_nav', '''    } else if(e<NENGINES && k<ENGINES[e]->npresets){
        if(e==TSEL->eng_req)apply_preset(k);
        else if(engine_preset(TSEL,e,k))return;
    }else return;
''')
# Apply a one-time preference migration for previously locked units. Respect
# deliberate menu changes saved after the migration.
sub(f,'    if (save)\n        settings_save();','''    if(ui_set_rev<4u){
        ui_prefs&=~PREF_BPM_LOCK;
        ui_set_rev=4u;
        save=1;
    }
    if (save)
        settings_save();''')
sub('ui_input.c','(fm1_ms-mode_since)>=3000u','(fm1_ms-mode_since)>=1500u')
sub('ui_draw.c','MODE   LFO 3S','MODE   LFO 1.5S')
sub('ui_draw.c','MODE   REPEAT 3S','MODE   REPEAT 1.5S')
# SEQ taps change pages. SELECT can still move between pattern halves.
sub('ui_input.c','if(lytap==LAYER_SEQ && !grid_on() && !ui.home','''if(lytap==LAYER_SEQ && !groove_advanced && groove_seq() && !name_on()){
            if(grid_on())*page_lane_p()=ui.lane;
            open_family(FAM_SEQ);
            ui.force=1;
        }else if(lytap==LAYER_SEQ && !grid_on() && !ui.home''')
# More differentiated voicings, with adaptive trim and the existing +/-12 dB cap.
sub('track_eq.c','{2,1,0,-2},{-1,-1,1,2},{3,-2,0,1}', '{5,2,-1,-5},{-3,-2,3,5},{6,-4,-1,3}')
every('track_eq.c','?-3:', '?-5:')
every('track_eq.c','?-1:s->','?-2:s->')
every('track_eq.c','?1:0;', '?3:0;')
sub('track_eq.c','-s->lift[j],-3,3','-s->lift[j],-6,6')
# Keep upstream authors and licensing. The old QR points at the upstream project.
sub('main.c','"SKIFF CRASH"','"FRIENDLY GROOVE CRASH"')
for old,new in [('Based on Sillage by T-TAURI','Firmware by friendly-j'),('Skiff: illuminus5','T-TAURI, illuminus5'),('github.com/illuminus5','github.com/friendly-j'),('/skiff','/Friendly-FM-Switch')]:
    every('ui_menu.c',old,new)
sub('ui_menu.c','        draw_about_qr(158, y + 122);','')
# Sample indices cannot be shared across synth/sample transitions. Invalid
# zones (including the empty-user sentinel) point to a silent descriptor.
sub('eng_sample.c','    return zi < 0x8000u ? &SMP_ZONES[zi] : &usr_zone[(zi >> 5) & 3u][zi & 31u];','''    static const smp_zone_t empty={0};
    if(zi<NELEM(SMP_ZONES))return &SMP_ZONES[zi];
    if(zi<0x8000u || zi>=0x8000u+SMP_USER_SLOTS*32u)return &empty;
    uint32_t slot=(zi-0x8000u)>>5,index=zi&31u;
    if(index>=16u || index>=usr_nz[slot])return &empty;
    return &usr_zone[slot][index];''')
sub('eng_drum.c','    if (L->role != role || L->v.type != dv_run_type(role))', '''    v->s[5]=0;v->s[6]=1;
    if (L->role != role || L->v.type != dv_run_type(role))''')
sub('eng_drum.c','if (sampled && v->env && L->owner == i + 1u && v->s[5] && v->s[6] != 1)', '''if (sampled && v->env && L->owner == i + 1u && v->s[5] && v->s[6]!=1 &&
        v->ph[1]<65536u && (uint32_t)v->s[7]<=16777216u && smp_zone((uint32_t)v->s[5])->n)''')
sub('eng_drum.c','    if (!v->s[5] || !z->n || v->s[6] == 1)', '    if (!v->s[5] || !z->n || v->s[6] == 1 || frac>=65536u || (uint32_t)v->s[7]>16777216u)')
# Clear engine-specific values once the outgoing sound has faded.
sub('voice.c','        t->engine = eng_idx(t->eng_req);','''        memset(t->v,0,sizeof t->v);
        t->engine = eng_idx(t->eng_req);''')
# HOME in LIVE uses two LCD strips, so the same small canvas covers eight rows and a compact control strip.
sub('ui.c','static uint32_t large_kind(void)', '''static uint8_t live_solo;
static int user_staged(uint32_t);
static void live_pick(int);
static uint32_t live_pattern(uint32_t);
static int live_strip(void){return ui.home&&!groove_advanced&&!ui.home_scope;}
static int live_rows(void){return groove_home()&&!groove_advanced&&!ui.home_scope;}
static uint32_t large_kind(void)''')
sub('ui_draw.c','    draw_columns();\r\n    felucca_dbg.stage = 5;', '    if(!live_rows())draw_columns();\n    felucca_dbg.stage = 5;')
sub('ui_draw.c','    draw_foot();\r\n    ui.force = 0;', '    if(!live_rows())draw_foot();\n    ui.force = 0;')
sub('ui_graph.c','    ui.graph_sig = sig;\n    cv_begin(240, graph_h(), T_BG);','''    ui.graph_sig = sig;
    if(live_rows()){
        cv_oy=0;
        for(unsigned base=0;base<8;base+=4){
            cv_begin(240,88,T_BG);track_rows(base,4,22);
            cv_blit(0,24+base*22);
        }
        live_controls();
        return;
    }
    cv_begin(240, graph_h(), T_BG);''')
f='ui_home.c'
sub(f,'2166136261u ^ song.sel','2166136261u ^ (lists.cur[song.sel]*12347u) ^ (user_staged(song.sel)?(bank_next(song.sel)+1)*11939u:0u) ^ (live_solo*31337u) ^ (TSEL->p[P_SSWING]*65537u) ^ (chain_summary_total(song.sel)*271u) ^ pf.mute ^ song.sel')
p=src/f
edits[p]=edits[p].split('static void graph_tracks(void)')[0]+'''
static void track_rows(unsigned base,unsigned count,int h){
    int big=h>17;
    for(unsigned k=base;k<base+count;k++){
        const track_t *t=&trk[k];
        uint32_t n,first=hl_bar(t,&n);
        int y=(int)(k-base)*h,sel=k==song.sel;
        int muted=t->p[P_MUTE]||!t->p[P_LEVEL]||((pf.mute>>k)&1u);
        uint16_t col=T_TRK(k),bg=sel?col:T_SURF,fg=sel?0:T_TEXT;
        char name[40],num[5];
        sound_name(t,name);fmt_int(num,k+1);
        cv_rect(0,y,240,h-1,bg);
        if(!sel&&ux.light)cv_rect(0,y,17,h-1,col);
        cv_text_on(5,y+(big?CAP_IN(V,21):CAP_IN(S,16)),big?&AF_V:&AF_S,num,sel?fg:ux.light?0:col,!sel&&ux.light?col:bg);
        const char *label=trk_ext(k)?"EXT MIDI":name;
        int wide=big && text_w(&AF_M,label)<=85;
        if(muted && (sel||ux.light))cv_rect(18,y+1,big?89:81,h-3,0);
        cv_text_fit(20,y+(wide?CAP_IN(M,21):CAP_IN(S,h-1)),wide?&AF_M:&AF_S,label,
                    muted?RGB(255,42,42):fg,muted&&(sel||ux.light)?0:bg,big?85:78);
        for(unsigned i=0;i<n;i++){
            const step_t *st=&t->step[first+i];
            int x=hl_cell_x(i)+(big?8:0),hit=step_on(st)||st->hit;
            cv_rect(x,y+(big?3:2),6,big?14:11,hit?(sel?0:col):sel?ux_mix(bg,0,38):ux_mix(T_SURF,T_TEXT,16));
            if(song.playing && first+i==t->seq_idx)cv_rect(x,y+h-4,6,2,fg);
        }
    }
}
static void live_controls(void){
    static const char *const titles[]={"SWING","TRACK","PATTERN","STEPS"};
    char swing[12],steps[12];
    fmt_int(swing,TSEL->p[P_SSWING]);str_cpy(swing+str_len(swing),"%",2);
    fmt_int(steps,chain_summary_total(song.sel));
    int muted=TSEL->p[P_MUTE],solo=live_solo==(1u<<song.sel);
    char pat[4]={(char)('A'+live_pattern(song.sel)),0,0,0};
    if(user_staged(song.sel)){pat[1]='>';pat[2]=(char)('A'+bank_next(song.sel));}
    const char *values[]={swing,muted?"MUTE":solo?"SOLO":"ON",pat,steps};
    cv_begin(240,30,T_BG);
    for(int i=0;i<4;i++){
        int x=i*60;
        uint16_t bg=T_SURF,ink=T_THEME;
        if(i==1&&muted){bg=RGB(175,12,36);ink=0xffff;}
        if(i==1&&solo&&!muted){bg=RGB(255,216,16);ink=0;}
        cv_rect(x,1,59,28,bg);
        cv_text_in(x,2+CAP_IN(S,12),59,&AF_S,titles[i],bg==T_SURF?T_TEXT:ink,bg);
        cv_text_in(x,11+CAP_IN(M,18),59,&AF_M,values[i],ink,bg);
    }
    cv_blit(0,210);
}
static void graph_tracks(void){track_rows(0,8,17);}
'''
# Keep a single session solo alongside the existing momentary GLO keys.
sub('ui_layer.c','    perf_solo = (uint8_t)s;', '    perf_solo = (uint8_t)(s|live_solo);')
sub('ui_input.c','static int groove_reset(const page_t *p,uint32_t k){','''static void live_track(int delta){
    unsigned bit=1u<<song.sel;
    int mode=TSEL->p[P_MUTE]?-1:live_solo==bit?1:0;
    mode=clamp(mode+delta,-1,1);
    mute_arm[song.sel]=0;
    if(mode>0)live_solo=(uint8_t)bit;
    else if(live_solo==bit)live_solo=0;
    TSEL->p[P_MUTE]=mode<0;
}
static int groove_reset(const page_t *p,uint32_t k){''')
sub('ui_input.c','if(ui.home && k==2){if(!mom_down())groove_steps(s);continue;}', '''if(live_strip() && k>0){
            if(mom_down())continue;
            if(k==1)live_track(s);
            else if(k==2)live_pick(s);
            else groove_steps(s);
            continue;
        }
        if(ui.home && k==2){if(!mom_down())groove_steps(s);continue;}''')
sub('ui_input.c','    if(!ui.home && live_eq(p)){\n        if(k==3)ae_mode[song.sel]=0;', '''    if(live_strip() && k>0){
        if(k==3)return 0;
        if(k==1){mute_arm[song.sel]=0;TSEL->p[P_MUTE]=0;live_solo=0;}
        else{live_pick(-16);return 1;}
    }else if(!ui.home && live_eq(p)){
        if(k==3)ae_mode[song.sel]=0;''')
# Keep the session solo out of new or reloaded projects.
sub('project.c','    memset((void*)groove_total,0,sizeof groove_total);','    live_solo=0;\n    memset((void*)groove_total,0,sizeof groove_total);')
# A bank launch keeps outgoing edits, uses the normal queue and honours quantisation.
# A temporary REST exposes an empty slot without allocating or writing on every detent.
sub('chain_simple.c','static void groove_steps(int32_t delta){','''static uint32_t live_pattern(uint32_t k){
    uint32_t a,z;
    ent_block(k,lists.cur[k],&a,&z);
    return a;
}
static void live_pick(int delta){
    uint32_t k=song.sel,cur=live_pattern(k),a,z;
    if(groove_total[k] && groove_total[k]<=64 && groove_total[k]==trk[k].p[P_SLEN] &&
       !((chain_simple_mask>>k)&1u)){
        groove_total[k]=0;motion_rebase(&trk[k]);
    }
    if(groove_total[k] || poly_pending_len[k] || poly_live_len[k] || launch_q[k].done){
        ui_message("WAIT OR STOP");return;
    }
    int dest=user_staged(k)?(int)bank_next(k):(int)cur;
    int dir=delta>0?1:-1;
    for(int i=0;i<16 && delta;i++,delta-=dir){
        ent_block(k,dest,&a,&z);
        if(!a && ((chain_simple_mask>>k)&1u))z=3;
        if((dir>0 && z+1>=NENT)||(dir<0 && !a))break;
        int next=dir>0?(int)z+1:(int)a-1;
        if(next<4 && ((chain_simple_mask>>k)&1u))next=0;
        ent_block(k,next,&a,&z);dest=(int)a;
    }
    if(dest==(int)cur){bank_cancel(k);return;}
    if(!ent_on(k,dest)){
        if(lists.ent[k][dest][0] || lists.song){ui_message("EMPTY SLOT");return;}
        if(song.playing && ((chain_simple_mask>>k)&1u)){
            ui_message("STOP FOR NEW");return;
        }
        lists.ent[k][dest][0]=PAT_REST;
        entry_ui(dest);
        if(ent_rest(k,dest))lists.ent[k][dest][0]=0;
    }else entry_ui(dest);
    if(!song.playing){ui.cursor=0;sel_drop();}
    ui.force=1;
}
static int live_single(uint32_t k){
    if(lists.cur[k]>=4)return 1;
    return !((chain_simple_mask>>k)&1u) && (lists.cur[k] || lists.ent[k][1][0] ||
        lists.ent[k][2][0] || lists.ent[k][3][0]);
}
static void groove_steps(int32_t delta){''')
sub('chain_simple.c','    if(poly_meter[k] || lists.ent[k][2][0]', '''    if(user_staged(k)){ui_message("LAUNCH PENDING");return;}
    if(live_single(k)){
        uint32_t a,z;
        if(poly_meter[k] || lists.song || ent_block(k,lists.cur[k],&a,&z) || launch_q[k].done){
            ui_message("USE PATTERN");return;
        }
        if(target>64){ui_message("64 STEP SLOT");return;}
        if(poly_pending_len[k] || poly_live_len[k] || (transport_busy()&&!song.playing)){
            ui_message("TIMING BUSY");return;
        }
        if(song.playing){groove_part[k]=0;groove_total[k]=(uint8_t)target;}
        else{TSEL->p[P_SLEN]=target;motion_rebase(TSEL);ui.cursor%=target;}
        ui.force=1;return;
    }
    if(poly_meter[k] || lists.ent[k][2][0]''')
sub('chain_simple.c','static void groove_finish(uint32_t k){','''static int live_single(uint32_t);
static void groove_finish(uint32_t k){
    if(live_single(k)){
        trk[k].p[P_SLEN]=groove_total[k];groove_total[k]=0;motion_rebase(&trk[k]);
        if(k==song.sel)ui.cursor%=trk[k].p[P_SLEN];
        ui.force=1;return;
    }''')
sub('chain_simple.c',' if(groove_total[k])return groove_total[k];',''' if(groove_total[k])return groove_total[k];
 if(live_single(k))return (uint32_t)trk[k].p[P_SLEN];''')
sub('bank.c','uint32_t automatic=(chain_simple_mask>>k)&1u;', 'uint32_t automatic=lists.cur[k]<4u && ((chain_simple_mask>>k)&1u);')
sub('chain_simple.c',' int own=(chain_simple_mask>>k)&1u;', ' int own=lists.cur[k]<4u && ((chain_simple_mask>>k)&1u);')
sub('ui_input.c','int parts=chain_simple_mode&&((chain_simple_mask>>ck)&1u);','int parts=lists.cur[ck]<4u&&chain_simple_mode&&((chain_simple_mask>>ck)&1u);')
change('ui_blocks.c','    cv_rect(x-2,19,text_w(&AF_S,name)+4,2,T_ACCENT);','\n}', '''    uint16_t ink=groove_advanced?RGB(255,39,39):RGB(25,163,255);
    int end=cv_text_on(x,HEAD_SY,&AF_S,name,ink,T_BG);
    if(!groove_advanced){
        static const uint16_t star[]={16,16,56,511,254,124,108,198,130};
        for(int i=0;i<9;i++)for(int j=0;j<9;j++)
            if(star[i]&(1<<j))cv_rect(end+3+j,7+i,1,1,RGB(255,222,0));
        end+=12;
    }
    return end;''')
