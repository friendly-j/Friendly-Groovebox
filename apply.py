# SPDX-License-Identifier: GPL-3.0-only
"""Apply to a disposable Sillage checkout, from its root. Never touches devices."""
from pathlib import Path
import sys
src = Path("firmware/src")
edits = {}
def change(file, start, end, new):
    path = src/file
    s = edits.get(path, path.read_bytes().decode())
    if s.count(start) != 1:
        sys.exit(f"Unexpected {file} anchor: {start}")
    a = s.index(start)
    b = s.index(end, a+len(start)) if end else a+len(start)
    edits[path] = s[:a]+new+s[b:]

# Keep stored preferences. First boot and a deliberate reset default to unlocked.
change("main.c","    if (settings_init())","    usb_serial_apply();",
       "    if (settings_init()) ui_prefs &= ~PREF_BPM_LOCK;\n")
change("main.c","    if (ui_set_rev < 1u)", "        ui_set_rev = 1;", "    if (ui_set_rev < 1u) {\n")
change("menu_items.c","ui_prefs = PREF_BPM_LOCK;",None,"ui_prefs = 0;")
change("menu_items.c","Skiff's palette, BPM LOCK ON",None,"Skiff's palette, BPM LOCK OFF")
change("ui_input.c","accel(EN_SELECT, s, 200)",None,"(glo ? accel(EN_SELECT, s, 200) : s)")
# Native chain operations retain disabled notes. One edit per press.
change("ui.c","static void chain_simple_edit(void);",None,
       "static void chain_simple_edit(void);\nstatic void groove_length(void);")
change("chain_simple.c","/* Explicit edit entry",None,'''static void groove_length(void){
    uint32_t k=song.sel%NTRK, n=chain_summary_total(k);
    if(transport_busy()){ui_message("STOP FIRST");return;}
    if(poly_meter[k] || lists.ent[k][2][0] || lists.ent[k][3][0]){
        ui_message("USE PART KNOBS");return;
    }
    if(n>=64 && n<128 && lists.ent[k][0][0]){
        chain_simple_knob(1,64);
        return;
    }
    /* An unlinked 64-step track needs to enter the chain before adding B. */
    if(n==64 && !lists.ent[k][0][0]){
        chain_simple_knob(0,64);
        if(lists.ent[k][0][0] && chain_part_len(k,0)==64)chain_simple_knob(1,64);
        return;
    }
    int32_t target=n<16?16:n<32?32:n<64?64:16;
    chain_simple_knob(0,target-(int32_t)chain_part_len(k,0));
}
/* Explicit edit entry''')
change("ui_input.c","{ return; } /* no redundant chain enable switch */",None,"{ groove_length(); return; }")
change("chain_simple.c","K1-K4: LENGTH | SELECT: EDIT",None,"OCT-: LENGTH   OCT+: EDIT")
# Open the existing browser page, leaving PLAY, note routing and HOME intact.
change("ui_input.c","static void presets_turn(int32_t s)",None,
       "static void edit_family(uint32_t key);\nstatic void presets_turn(int32_t s)")
change("ui_input.c","if (ui.home) ui.preset_lists[song.sel % NTRK] = 1u;", "        preset_step(s);",
       "if (ui.home) edit_family(PT_N-1u);\n")
change("ui_input.c","    if (pg->graph == GR_BROWSE) {", "#if FELUCCA_SLICE",'''    if (pg->graph == GR_BROWSE) {
        if (!slot) {
            ui.preset_lists[song.sel%NTRK]=(uint8_t)(1+clamp((int32_t)list_mode()+steps,0,PT_N));
            ui.force=1;
        } else if (slot==1u) {
            uint32_t total, pos=preset_pos(&total);
            if(total){
                int32_t page=pos<total?(int32_t)(pos/8u)+(steps>0?1:-1):0;
                preset_go(8u*(uint32_t)clamp(page,0,(int32_t)((total-1)/8u)));
            }
        } else if(slot==2u) preset_mark(steps>0);
        else select_engine(eng_step_for(song.sel,TSEL->eng_req,steps));
        return;
    }
''')
change("ui_graph.c","static void graph_browse(void)", "/* the EDIT layer (ui_layer.c): the sound loaded",'''static void graph_browse(void)
{
    uint32_t total,cur=preset_pos(&total),first=cur<total?(cur/8u)*8u:0;
    if(!total){panel_note(list_mode()==1u?"NO FAVORITES":"NO SOUNDS","K1: CATEGORY",0);return;}
    for(uint32_t i=0;i<8 && first+i<total;i++){
        uint32_t slot,e=preset_at(first+i,&slot);
        int32_t x=4+118*(i%2), y=2+30*(i/2);
        int active=first+i==cur;
        uint16_t bg=active?T_THEME:T_SURF,fg=active?T_INK:T_TEXT;
        char name[13];
        if(e==NENGINES)up_name(slot,name);
        else str_cpy(name,ENGINES[e]->presets[slot].name,sizeof name);
        cv_rect(x,y,114,27,bg);
        if(favorite_has(e,slot))cv_rect(x+2,y+4,3,19,active?T_INK:T_ACCENT);
        cv_text_fit(x+7,y+CAP_IN(S,27),&AF_S,name,fg,bg,104);
    }
}
''')
change("ui_draw.c","    if (cur_page()->graph == GR_BROWSE) {","    if (sheet_of(cur_page()->graph))",'''    if (cur_page()->graph == GR_BROWSE) {
        uint32_t total,cur=preset_pos(&total);
        char u[8];
        fmt_int(val,total?(cur<total?(int32_t)(cur/8+1):1):0);
        fmt_kn(u,-1,(int32_t)((total+7)/8));
        draw_column(0,"CAT",LIST_NAME[list_mode()],"",VR_LIVE,-1,ICON_X_FOLDER);
        draw_column(1,"PAGE",val,u,VR_LIVE,-1,ICON_NONE);
        draw_column(2,"FAV",preset_favorite()?"ON":"OFF","",VR_LIVE,-1,ICON_X_STAR);
        draw_column(3,"ENG",ENGINES[TSEL->eng_req]->name,"",VR_LIVE,-1,ICON_NONE);
        return;
    }
''')
# The envelope and the two scope renderers run synchronously, one at a time.
# Their scratch data is completely regenerated on each draw. Never alias the live ISR scope_buf.
change("ui_graph.c",'static int16_t eg_lv[217] __attribute__((section(".pool")));',None,
       '''_Static_assert(SCOPE_N >= 217, "graph scratch too small");
static int16_t groove_pixels[SCOPE_N];
#define eg_lv groove_pixels''')
change("ui_graph.c","static int16_t samples[SCOPE_N];",None,"int16_t *const samples=groove_pixels;")
change("ui_graph.c","static int16_t snap[SCOPE_N];",None,"int16_t *const snap=groove_pixels;")
exec(Path(__file__).with_name("panel.py").read_text())
exec(Path(__file__).with_name("performance.py").read_text())
exec(Path(__file__).with_name("stage.py").read_text())
exec(Path(__file__).with_name("performance_fix.py").read_text())
for path,content in edits.items():
    path.write_bytes(content.encode())
