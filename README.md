# Friendly Groovebox

**Experimental Sillage firmware overlay and host-side test tools.**

This repository contains the Friendly Groovebox overlay as a standalone project. It applies to a disposable checkout of the pinned upstream Sillage source; it does not contain or redistribute the complete Sillage firmware.

GPL-3.0-only. Overlay for [Sillage 3.9.1](https://github.com/lelacnoir-lab/Sillage/tree/c8c65afbbe1fd0b159a6b2cebef59c7569a4928b) by T-TAURI, derived from Skiff and Felucca. Keep upstream attribution, licence files and asset credits. Only apply this overlay to a disposable checkout. It does not modify the upstream Sillage repository.

## LIVE and FULL

The instrument starts in LIVE on each boot. Hold LFO alone for 1.5 seconds to switch either way. On the Pro use NOTE REPEAT. Release before turning a knob. Tapping opens LFO and turning a parameter knob while holding uses the existing momentary control. HOME, PLAY and the OCT buttons keep their normal behaviour. Switch on an ordinary page with menus, dialogs and held layers closed. The top bar names the mode even with hints off. LIVE uses white text on dark panels. FULL uses black text on light panels. The white battery indicator has a dark backing.

![Startup](fm1-boot.png) ![Live](fm1-contrast.png) ![Full](fm1-advanced.png)

LIVE keeps the overview, preset browser, drum editor, basic engine controls, main envelope where available, first LFO, FX mix, scale and chord, arp, notes, pattern timing, mixer, tempo, pattern bank and projects. SELECT on NOTES still visits linked parts when stopped. The menu shows Display, Control and Audio. Performance shortcuts stay active.

FULL restores the full page list and System and MIDI tabs. Switching back hides deeper pages and returns to HOME if the current page is hidden. Switching does not reset sound settings, mute, tempo, playback, routing or patterns.

LIVE has a bright blue label and yellow star. FULL has a bright red label. LIVE shows eight track rows and a compact control strip. FULL keeps the detailed controls. A muted track or one at zero level keeps its name in bright red.

| LIVE Home | Turn left | Turn right |
| --- | --- | --- |
| K1 SWING | Reduce swing | Increase swing |
| K2 TRACK | SOLO → ON → MUTE | MUTE → ON → SOLO |
| K3 PATTERN | Previous slot | Next slot |
| K4 STEPS | Shorten | Lengthen |

New tracks start ON at A. K2 leaves volume alone. Only one track can have a latched solo. Turn K2 left once on that track to return to ON. Muted tracks stay muted when you solo a different track.

![Mute](fm1-muted.png) ![Solo](fm1-solo.png)

Each track has its own A–P bank. A blank slot starts silent. Record notes there to create a pattern. When stopped, K3 switches immediately. During playback A>B means B is queued for the launch point. Turn back to A before then to cancel. K4 edits the playing pattern after any pending launch completes. Stop if a length change or a new slot on a linked track needs to finish first.

![Pattern B](fm1-pattern.png) ![Queued change](fm1-queued.png)

A standalone slot holds 64 steps. For 65–128 steps, start at A with B–D free. The chain editor reserves A–D together, so K3 moves from A to E on these tracks. It leaves both halves and disabled parts intact. Keep other patterns in E–P if you plan to extend A later. Save your project while stopped to retain edits.

The square means stopped and the triangle means playing. The selected track starts at 1.1 (bar 1, beat 1), counting four steps per beat and 16 per bar. P066 means factory preset 66 in the browser order.

### Performance controls

![Keyboard and note names](fm1-notes.png) ![Second FX page](fm1-fx2.png)

Hold HOME for Shift on the FM-1. On the Pro you can use KNOB BANK. K1 to K4 run left to right.

| Action | Control |
| --- | --- |
| Jump between sound categories | Hold Shift and turn PRESETS from HOME or the browser. Switch off FAV ONLY first. |
| Choose LIVE favourites | In the browser turn K3 clockwise to add the current sound or anticlockwise to remove it. K4 clockwise limits LIVE browsing to favourites. Turn back to see everything. The filter lasts for this session. FULL always has access to the full library. |
| Reset a parameter | Hold Shift and turn its knob on FX, ARP, SEL, LFO, envelope, drum, global tempo/swing or engine edit pages. On HOME this works for swing, volume and pan. |
| Undo edits to a sound | In the browser hold Shift and turn K1. This reloads the current factory or saved user preset immediately, discarding unsaved sound edits. |
| Stack effects | On FX page 2 turn K1 for Phaser, K2 for Flanger, K3 for Filter and K4 for Crush. All four work together with page 1. Shift-turn any knob to bypass just that effect. |
| Check notes | Tap HOME from the overview. The waveform view labels sounding notes by octave and highlights keys across one octave for the selected track. |
| Chords, scale and arpeggiator | SEL opens chords first and scale second. Both ARP pages are accessible in LIVE. |

### Sequencer

![LIVE sequencer](fm1-seq.png) ![FULL sequencer](fm1-seq-full.png)

In LIVE, tap SEQ once on NOTES to open PATTERN and again to return. SELECT can still move between linked halves. In SEQ the tempo sits next to the mode name. PRESETS switches tracks. ALGORITHM moves the step cursor on NOTES and FEEL. Hold Shift and turn ALGORITHM to extend the selection. On other SEQ pages ALGORITHM takes the former PRESETS action, such as changing direction on PATTERN. On the Pro the corresponding controls are K4 for tracks and K3 for steps. Outside SEQ the two knobs keep their usual assignments.

On the playing notes screen, short note lists use double-size lettering. Wider chords automatically use a smaller font or wrap to two lines.

### LIVE EQ

![LIVE EQ with Punch selected](fm1-eq.png) ![Idle playing notes view](fm1-idle.png)

In LIVE, press FX and turn SELECT to page 3. K1 adjusts Low, K2 adjusts Mid and K3 adjusts High. Each band has a range of −12 to +12 dB. Mid moves both FULL mid bands together, keeping their relative settings. If they differ, MID AVG shows their average rounded towards zero. Use FULL for separate mid gains and all four centre frequencies.

K4 chooses a per-track Auto EQ profile. The curve shows the combined response. The knob values always show your manual adjustments. Hold Shift and turn K4 to return to OFF. Shift-turning K2 resets both mid bands.

| K4 | Starting sound |
| --- | --- |
| OFF | Manual EQ only |
| BAL | Neutral balance |
| WARM | More low end and less treble |
| CLEAR | Less low-mid buildup and more presence |
| PUNCH | Stronger bass with a low-mid cut |

Every active profile measures bass and treble against the incoming track roughly every 93 ms. It gradually trims excess energy by up to 5 dB and adds up to 3 dB to weak bands. The combined gain stays within ±12 dB per filter. Auto EQ remains active when switching to FULL. Projects store the selected profile per track. New and older projects without a saved profile start with Auto EQ off.

The playing-notes screen keeps the waveform and keyboard visible while idle. Note names appear as you play.

### Noise reduction

![FX page one](fm1-fx1.png) ![FX page three](fm1-noise.png)

In FULL, press FX and use SELECT to reach NOISE REDUCE on page 3. LIVE has 3 BAND EQ in this position. Switching back to LIVE keeps the noise reduction settings active. Cleanup is per track and saved in the project. New projects start with the three processing controls off. Shift-turn each to reset it. Release sets how slowly the gate responds to a fading sound and has no effect on its own.

| Control | Plain piano starting point | Adjustment |
| --- | --- | --- |
| K1 HISS | 47% | Increase to soften high-frequency fizz while notes play. Reduce if the attack loses brightness. |
| K2 RUMBLE | 9% | Increase for unwanted low frequencies. Keep low for bass or left-hand piano. |
| K3 GATE | 16% | Attenuates quiet tails. Lower it if soft notes disappear early. |
| K4 RELEASE | 284 ms | Increase for a slower fade, decrease for a tighter stop. |

These are suggested settings based on a simulated middle C. The filters also affect musical frequencies. Noise embedded in the recording may still be audible.

### Stacking effects

Page 1 controls DISTORT, Chorus, Delay and Reverb. Turn SELECT to FX page 2. The four meters show independent amounts for the selected track. Start with Phaser at 30%, Flanger at 20% and Crush at 65%. Turn Filter left to soften the top end or right to thin out the bass. Centre is dry for the filter. Crush adds drive and reduces both bit depth and sample rate as you turn it up.

The signal runs through track EQ → Noise Reduce → DISTORT → Phaser → Flanger → Crush → Filter → the existing FULL insert. The chorus, delay and reverb sends receive the processed sound. Projects save these four new amounts per track. A previous build's single effect may still be active under FULL → FX → INSERT. Set that insert to OFF for a clean comparison. Back up projects before testing. Running all effects on many tracks increases processor load, which has only been tested in simulation.

The internal tempo range is 10–240 BPM. At 10 BPM a quarter note takes six seconds and a straight sixteenth takes 1.5 seconds. External MIDI clock and tap detection retain their original limits. Maximum delay is now 1.434 seconds, about 52 ms shorter than before. This frees 4,608 bytes for independent effects while preserving the 8 KiB pool reserve.

## Live Room variations

The DRUMS list includes six new entries after the existing DRUM engine presets. These share one optional LIVEROOM bank. Load it once in any available slot, then reselect the preset. With no matching eight-zone bank the presets use Studio Dry and show a notice. Save projects with the same sample slot available when reopening. The Pro has USR1 only.

Listen to Six-Kits.wav in the acoustic artifact. Each five-second section plays the same beat through the FM-1 host mixer, in this order.

| Start | Kit | Treatment |
| --- | --- | --- |
| 0s | Live Room | Natural pitch, light ambience |
| 5s | Rock Arena | Lower kick, driven attack, bigger reverb send |
| 10s | Disco Funk | Tight kick and hats, brighter snare |
| 15s | Jazz Club | Softer tone and backing drums |
| 20s | Vintage Tape | Lower pitch, warm drive and subtle chorus |
| 25s | Big 80s | Short drum tails with chorus and a large reverb send |

These use the existing shared reverb. Rock Arena does not change the project's global room model. Big 80s approximates the style without gating the reverb return. KEEP SENDS can override the send changes. The recording is a software preview.

## Themes and acoustic drums

![Palette menu](fm1-palette.png)

Under DISPLAY → PALETTE choose BLUE / RED (default), MINT / PLUM or LILAC / RUST. Both colours are visible. LIVE uses the first for values and the second for accents on the controls. FULL swaps them. NUIT, CLAIR and DARK CONTRAST keep their original background in both modes. All six use the same eight Skiff track colours. The browser highlights your selected preset in its track colour.

| Blue / Red | Mint / Plum | Lilac / Rust |
| --- | --- | --- |
| ![Blue and red](fm1-contrast.png) | ![Mint and plum](fm1-mint.png) | ![Lilac and rust](fm1-lilac.png) |

| Nuit | Clair | Dark Contrast |
| --- | --- | --- |
| ![Nuit](fm1-nuit.png) | ![Clair](fm1-clair.png) | ![Dark Contrast](fm1-skiff.png) |

![Preset browser](fm1-drums.png)

For an acoustic kit, select DRUMS → STUDIO DRY. Both boards use eight built-in [Virtuosity Drums recordings](https://github.com/lelacnoir-lab/Sillage/blob/c8c65afbbe1fd0b159a6b2cebef59c7569a4928b/assets/studio-dry/ATTRIBUTION.md). The third sound is a flam and the last is ride bell.

Optional Live Room uses eight other CC0 takes from the [same session](https://github.com/sfzinstruments/virtuosity_drums/tree/9f04cf9a734527edfbb0a4eee1f674e45bbf71bc). The optional bank can be generated with `livekit.py`; it creates WAV previews, user-bank files, source credits and transfer instructions. Generated bank files are not committed to this repository. Use an empty USR slot only. Hardware upload remains untested. To regenerate on Linux with SoX and FLAC support, run `python3 ../Friendly-Groovebox/livekit.py` from inside the pinned Sillage checkout (adjust the sibling directory name if needed).

## Reproduce the panel tests

Run from the root of a disposable Sillage checkout. Keep this repository cloned alongside that checkout (for example, `../Friendly-Groovebox`). You need Git, Python 3 and Clang with ASan and UBSan.

```sh
bash kit/test.sh
git clone https://github.com/lelacnoir-lab/Sillage.git sillage
cd sillage
git checkout --detach c8c65afbbe1fd0b159a6b2cebef59c7569a4928b
python3 ../Friendly-Groovebox/apply.py
CC=clang GROOVE_CAPTURE=1 bash ../Friendly-Groovebox/check.sh
python3 ../Friendly-Groovebox/frame.py *.rgb565
```

The overlay edits the disposable checkout once. The two test programs exercise real upstream UI code with simulated controls, screen and pattern storage. They simulate the sequencer clock and stub hardware audio timing. No device, installer, USB host or physical flash is involved.

| HOME on FM-1 | DRUM on FM-1 | DRUM-X on Pro |
| --- | --- | --- |
| ![HOME](fm1-home.png) | ![Snare](fm1-editor.png) | ![Snare](smk37-drumx.png) |

- FULL Home and the scope view keep K1 swing, K2 volume, K3 track length and K4 pan. Use K4 for length on the LIVE track overview. Changes take effect at step boundaries. Stop playback before saving. At 65 a second pattern is needed. Keep free pattern slots. Use SELECT on NOTES while stopped to move between parts. The overview shows the current 16 steps. Song arrangements, polymeter and longer chains have their own controls.
- On a drum track tap EDIT, turn SELECT to pick one of eight sounds, then adjust Level, Punch, Pitch and Decay with K1–K4. Punch changes the initial transient over 32 audio blocks and can affect peak level. Zero keeps the original response. SEQ switches between kit and grid. EDIT again from the kit continues through advanced pages. Armed step deletion and held-step shortcuts still take priority.
- Punch is saved by track and lane in the reserved space after PM01 in SKF5 projects. Previous zero-filled records give neutral punch. Older firmware may discard punch on resave. Back up existing projects.
- HOME SELECT adjusts tempo one BPM per detent. New settings default to unlocked. Older saved locks clear once on upgrade. You can lock tempo again in settings. GLO + SELECT retains acceleration.
- HOME PRESETS changes sound and opens eight tiles. PRESETS browses, K1 filters, K2 loads the first sound of the adjacent page, K3 toggles favourite by direction and K4 controls FAV ONLY in LIVE or selects an engine in FULL. Play normally to audition, tap HOME to exit. Selecting a sound changes the track immediately.
- On SEQ → CHAIN while stopped, OCT− cycles 16, 32, 64 and 128. OCT+ edits the selected part. The two 64-step parts use native Sillage chaining. K1–K4 still support custom lengths. Three- and four-part chains keep manual controls.

The Linux workflow attempts FM-1 and SMK-37 Pro builds independently. Both panels are simulated only. No hardware validation, persistence guarantee, or release. SDK files are in the pinned tree. The Linux build uses Sillage's external compiler download and original size checks. Never install this experimental build as an official Sillage release.

## Simulator evidence • 23 December 2026

| Drums | CHAIN at 128 steps |
| --- | --- |
| ![Kit grid](fm1-kits.png) | ![Two linked 64-step parts](fm1-chain.png) |

The preset test changes sounds 932 times per panel during eight-track playback with memory and arithmetic checks enabled. This does not reproduce hardware interrupt timing. If a device stops on the crash screen, photograph all codes and note the track, preset and direction of scrolling.

Both host simulations verified the idle display, all four adaptive profiles, EQ bypass, project reload, a background resize with a different track selected, and an eight-track effects stress render. These tests do not measure physical CPU load. Both host targets passed rapid tempo changes, BPM lock, category and page changes, stepping through the full DRUMS list, HOME exit, 16/32/64/128 cycling, live resizing across the 64-step boundary and preservation of three- and four-part lengths. Both targets now have 70 drum entries. The Pro keeps STUDIO DRY after its original DRUM presets.

Compared against [Skiff](https://github.com/illuminus5/skiff/tree/8df2d05dd7ded400a22a272ad514db3619814a8b). All 13 DRUM and 10 DRUM-X rows, the eight factory DX_KITS and first ten kit mappings are present. This checks selections and parameters, not sound reproduction. No duplicate bank added.

Development identity remains the upstream build identifier. Do not use an identifier to distinguish builds. Compare the SHA256SUMS file. Physical audio timing, controls, save compatibility, recovery and flash layout still require verification on each unit. Never use a package on another board.

## Display memory

The first Pro link exceeded main RAM by 784 bytes. The two scope views and the envelope now reuse one temporary array. These render synchronously and refill the array before drawing. The audio interrupt's live sample buffer is separate. Host tests alternate envelope and scope draws, then compare the reconstructed envelope. In simulated pattern storage the notes at steps 1 and 128 survived shortening to 16 and expanding back to 128 within the same session.
