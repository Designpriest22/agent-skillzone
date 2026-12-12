# ODUMODUBLVCK: Rise of the Machine, 40 s promo

Kalacious Entertainment presents ODUMODUBLVCK, **Rise of the Machine**, Dec. 18th, Abuja. Tickets: odumodublvck.myflextickets.com.

The idea is **"The crowd is the machine."** It takes the poster's cyborg artwork (red eye, okpu agu, chrome) and turns it into a brutalist, machine-themed edit built from the crowd's energy. The look is red, black and off-white: condensed Anton type in hard black and red blocks, JetBrains Mono HUD and terminal text, photocopy-threshold and red-duotone frame treatments, stop-motion stutter (8–15 fps steps with jitter), and a hit on every kick of the track (shake, zoom pulse and RGB split).

| Time (s) | Scene |
|---|---|
| 0–1.1 | Kalacious logo flickers on over black and "PRESENTS" types on. Boot HUD |
| 1.1–2.4 | Extreme close-up of the red eye, pulling back in stop-motion steps. "> MACHINE DETECTED / > TARGET: ABUJA" |
| 2.4–3.0 | ABUJA knockout (crowd footage inside the letters) |
| 3.0–5.7 | THIS DECEMBER, then ARE / YOU / READY? over crowd shots |
| 5.7–7.8 | Stop-motion collage: crowd photo-cards slam down, faster and faster. THE CROWD / IS THE / MACHINE |
| 7.8–8.9 | Strobe build: head art, crowd and black alternate on 3, then 2, then 1 frames. LOADING MACHINE 100% |
| **8.9** | **Drop:** white flash, then the ODUMODUBLVCK slam over the head art (red, then black on the next kick) |
| 9.6–19.9 | Crowd montage cut on the kicks: OKPU AGU ON. · ABUJA · LOUDER · 18.12 · SING IT BACK · HANDS UP · NO SEATS. · ONLY NOISE. · THE MACHINE RUNS ON YOU |
| 19.9–22.3 | Head art stop-motion, then the chrome RISE OF THE MACHINE title slam with scrolling tickers |
| 22.3–26.6 | ONE NIGHT · ONE CITY · LOUD / LOUDER / LOUDEST · ABUJA STAND UP |
| 26.6–28.7 | "CAM" grid: crowd cells reveal in stop-motion, with THE CROWD IS THE MACHINE |
| 28.7–33.3 | Performer close-ups, LIVE IN ABUJA, DEC. 18TH |
| 33.3–40 | End card: name, head art (stop-motion in, eye glow pulsing on the kicks), chrome title, DEC. 18TH ★ ABUJA, ticket URL, Kalacious logo and partner strip |

## Deliverables

| File | Size | Use |
|---|---|---|
| `ROTM_40s_9x16_1080x1920.mp4` | 1080×1920 | Reels, TikTok, Stories, Shorts, Status |
| `ROTM_40s_4x5_1080x1350.mp4` | 1080×1350 | Instagram and Facebook feed |
| `ROTM_40s_1x1_1080x1080.mp4` | 1080×1080 | Square feed and X |
| `ROTM_40s_16x9_1920x1080.mp4` | 1920×1080 | YouTube and TV (HD) |
| `ROTM_40s_16x9_3840x2160_4K.mp4` | 3840×2160 | YouTube 4K and TV / LED screens (UHD) |

All files are 30 fps, H.264 High (CRF 18, capped at 20 Mbps for the social sizes, 25 Mbps for 1080p and 60 Mbps for 4K) with AAC 320k, 48 kHz audio, loudness-normalised to -14 LUFS with a -1 dBTP ceiling. Each format has its own layout. In 16:9 the vertical phone footage runs as a triptych (centre panel in colour, neighbouring shots in black and white either side). The hero moments run full-bleed, and the end card uses a two-column layout.

## Footage rules
- The source is crowd footage from the supplied clip, cropped to the top 1080 px so the ABJ watermark never shows.
- Shots with event or brand signage are not used: THE PLUG, Capital Block Party and Mainland Block Party (src 2.3–3.3 s and 5.0–7.0 s), and the closing ABJ card (41.9 s onward). No Bet9ja branding appears in any shot that is used.

## Audio
The audio is the supplied clip's own track, from 3.0 s to 43.0 s. The track's intro carries the teaser, and its drop (src 11.88 s) lands at 8.88 s in the ad. On top of that is a synthesized SFX layer: eye "beeps", glitch bursts on the word slams, a noise riser into the drop, sub booms on the drop, the title and the end card. `tools/audio.py` builds the mix, and kick times came from low-band onset analysis.

## Build
```
# from this folder, with the supplied clip saved as ./src.mp4
mkdir -p fr out && ffmpeg -i src.mp4 -vf crop=720:1080:0:0 -q:v 2 fr/%05d.jpg
cd tools && python3 audio.py && cd ..
ffmpeg -i out/mix.wav -af loudnorm=I=-14:TP=-1.0:LRA=11 -ar 48000 out/mix_norm.wav
AUD=out/mix_norm.wav MAXR=20 python3 tools/render.py 1080 1920 out/ROTM_40s_9x16_1080x1920.mp4
# also 1080 1350 / 1080 1080 (MAXR=20), 1920 1080 (MAXR=25), 3840 2160 (MAXR=60)
```
Needs `pip install numpy opencv-python-headless pillow scipy`. The source footage, extracted frames and all renders are git-ignored.

## Notes for paid placement
- The music is the recording from the supplied clip. Check that the sync licence covers paid media.
- For broadcast TV, re-run the loudness pass at the station's spec (for example -23 LUFS for EBU R128 or -24 LKFS for ATSC A/85). The video does not need to change.
- Partner logos are cropped from the official poster.

---

# Machine VFX reels (9:16, DEC. 18TH)

Two event reels told through the Machine's eye. Both use the song only, with no added SFX.

**Reel A: MACHINE VISION (20 s)**, `ROTM_REEL_A_MachineVision_20s_9x16.mp4`, audio from source 1.88–21.88 s (drop at 10.0 s)
| Time (s) | Scene |
|---|---|
| 0–1.4 | The optic boots: extreme close-up on the red eye pulling back in steps, crosshair and OPTIC_01 lock, typed "MACHINE VISION v2.0" |
| 1.4–4.2 | SCANNING CROWD: a scan line sweeps each shot, edge-detection vision below it and full colour above, and real faces get target locks (HUMAN_xxx) as the line passes. The HUMANS DETECTED counter climbs |
| 4.2–7.0 | Heat vision on the crowd, with a CROWD ENERGY bar rising to 99% |
| 7.0–10.0 | System overload: stills flicker through edge, heat, ASCII, colour and binary with growing glitch. ENERGY: CRITICAL, then a 3, 2, 1 countdown |
| 10.0–11.1 | Drop: ODUMODUBLVCK, with the real and edge-traced key art swapping on the kicks |
| 11.1–16.7 | Crowd cut on the kicks, an edge-vision flash on every hit, face locks throughout. TARGET ABUJA · THE MACHINE IS COMING · 18.12 · BIG KALA · ODUMODUBLVCK |
| 16.7–20 | End card with a TARGET LOCKED reticle on the eye and a scan sweep |

**Reel B: SYSTEM OVERRIDE (15 s)**, `ROTM_REEL_B_SystemOverride_15s_9x16.mp4`, audio from source 26.4–41.4 s
| Time (s) | Scene |
|---|---|
| 0–2.5 | Hacked terminal: `> sys.override --force`, `> load odumodublvck.exe` and more. Glitched key art, ASCII crowd and edge-traced head flip on every kick |
| 2.5–5.3 | INSTALLING THE MACHINE: an ASCII crowd resolves to real footage behind a scan wipe, with face locks and a progress bar to 100% |
| 5.3–7.9 | Datamosh montage (slice shifts, block displacement, RGB split, spiking on the kicks) under binary rain. ABUJA · 18.12 · BIG KALA |
| 7.9–11.4 | The chrome RISE OF THE MACHINE assembles from scattered slices, snaps together on the kick at 8.47 s, then ODUMODUBLVCK.EXE // LOADED |
| 11.4–15 | End card glitches in, with glitch pulses on the kicks |

The effects (`tools/reels.py`) are Canny edge vision, a heat-vision palette, a glyph-atlas ASCII/binary renderer, slice and block datamosh, scan lines, and HUD/terminal overlays. Face locks come from real detections. OpenCV 5 dropped the Haar cascades, so `tools/faces_opencv4.py` runs once under OpenCV 4.10 and writes `tools/faces.json`.
```
ffmpeg -ss 1.88 -t 20 -i src.mp4 -vn -af "afade=t=in:d=0.03,afade=t=out:st=19:d=1,loudnorm=I=-14:TP=-1.0:LRA=11" -ar 48000 out/reelA.wav
REEL=A DUR=20 OFF=1.88 python3 tools/reels.py 1080 1920 out/ROTM_REEL_A_MachineVision_20s_9x16.mp4 out/reelA.wav
ffmpeg -ss 26.4 -t 15 -i src.mp4 -vn -af "afade=t=in:d=0.03,afade=t=out:st=14:d=1,loudnorm=I=-14:TP=-1.0:LRA=11" -ar 48000 out/reelB.wav
REEL=B DUR=15 OFF=26.4 python3 tools/reels.py 1080 1920 out/ROTM_REEL_B_SystemOverride_15s_9x16.mp4 out/reelB.wav
```

---

# Coca-Cola × Rise of the Machine: 20 s sponsor spot and flyers

Date on all Coca-Cola assets: **DEC. 18TH** (18.12).

A "Powered by Coca-Cola" cut (the supplied logo is used as-is, with POWERED BY set above it) that applies Coca-Cola's design language to the event system. It uses the logo red (sampled at `#EA1F25`), white space, the dynamic white ribbon and rising fizz bubbles. The event system supplies Anton block type (with Coca-Cola inversion: red type in white boxes), the cyborg key art, stop-motion steps and the crowd footage. Treatments are recoloured to a red-to-white Coca-Cola duotone, the 16:9 triptych gutters are Coca-Cola red, and a "POWERED BY" + logo badge sits bottom-centre through the clips. Only Coca-Cola and the organiser (Kalacious) appear. No other partner logos are shown.

| Time (s) | Scene |
|---|---|
| 0–2.6 | Straight into three crowd clips. POWERED BY and the logo sit bottom-centre (no box) |
| 2.6–4.0 | REFRESH / THE / MACHINE over stop-motion crowd frames in Coca-Cola duotone with a riser |
| **4.0** | **Drop:** ODUMODUBLVCK on red, then on white with a red ribbon |
| 4.7–12.4 | Crowd montage cut on the kicks: ABUJA · ICE COLD. · TURN IT UP · LOUDER · 18.12 · BIG KALA · REFRESH THE MACHINE |
| 12.4–15.3 | Chrome RISE OF THE MACHINE title over the crowd, ribbon and a ticker that includes "Powered by Coca-Cola" |
| 15.3–20 | End card: key art, name, title, DEC. 18TH ★ ABUJA, ticket URL, POWERED BY / Coca-Cola, Kalacious |

Videos (20 s, 30 fps, -14 LUFS): `COKE_ROTM_20s_9x16_1080x1920.mp4`, `_4x5_1080x1350`, `_1x1_1080x1080`, `_16x9_1920x1080`.
The audio is the song only (no added SFX): source 7.877–27.877 s, so the track's drop lands at 4.0 s, with a 1 s fade-out.

Flyers (`out/coke-flyers/`, rendered at 2× and downsampled): **01 Main** (Coca-Cola red key-art poster), **02 Refresh** (Coca-Cola duotone crowd with the white-box headline) and **03 White** (white field, red-framed photo cards, the chrome title on a red band, the Coca-Cola logo with a red POWERED BY). Each comes in story 1080×1920, feed 1080×1350 and square 1080×1080.

```
ffmpeg -ss 7.877 -t 20 -i src.mp4 -vn -af "afade=t=in:d=0.03,afade=t=out:st=19:d=1,loudnorm=I=-14:TP=-1.0:LRA=11" -ar 48000 out/coke_song.wav
python3 tools/coke.py 1080 1920 out/COKE_ROTM_20s_9x16_1080x1920.mp4 out/coke_song.wav 20
python3 tools/coke.py 2160 3840 flyers     # also 2160 2700, 2160 2160
```
Get Coca-Cola's brand team to approve the logo use, the lockup and the copy ("REFRESH THE MACHINE", "ICE COLD.") before release.

---

# Flags: 5 × 3 ft (60 × 36 in), 150 dpi (9000 × 5400 px)

`out/flags/`: each flag comes as a print PDF (the JPEG embedded losslessly on an exact 60 × 36 in page) and a full-resolution JPG. Copy and logos stay clear of a 3 in pole-sleeve zone on the left (hoist) and 1.5 in on the other edges.

| # | File | Design |
|---|---|---|
| 01 | `ROTM_FLAG_01_Machine-Will-Speak_5x3ft` | THE MACHINE / WILL SPEAK / ON THE FIRST DAY / OF DECEMBER, with the red eye of the key art on black |
| 02 | `ROTM_FLAG_02_Machine-Will-Rise_5x3ft` | THE MACHINE / WILL RISE / ON THE 18TH DAY / OF DECEMBER, with the key art on red |
| 03 | `ROTM_FLAG_03_Rise-Of-The-Machine_5x3ft` | THE + the chrome RISE OF THE MACHINE title under the Odumodu head, on black |
| 04 | `ROTM_FLAG_04_Odumodu-Head_5x3ft` | The Odumodu head on red, with ODUMODUBLVCK and BIG KALA set vertically on either side |
| 05 | `ROTM_FLAG_05_Event-Banner_5x3ft` | Event banner: Kalacious, ODUMODUBLVCK, chrome title, DEC. 18TH ★ ABUJA, ticket URL, key art and the partner strip |

Each flag carries only its requested copy, with no extra labels, tickers or HUD text.

`ASSETS=assets/ python3 tools/flags.py 150 out/flags` (needs `pip install img2pdf`; use a low dpi such as 24 for quick previews).
The key art (1640 px) and partner strip (cropped from the poster) are upscaled for print, so source the original high-res art and vector partner logos before the final print run if they're available.

---

# Countdown flyers: 7 days to event day (DEC. 18TH)

`out/countdown/`: 8 flyers (7 DAYS TO GO … 1 DAY TO GO, then TODAY), each in story 1080×1920, feed 1080×1350 and square 1080×1080, so 24 PNGs rendered at 2× and downsampled.
The copy is the count plus the poster's own information: ODUMODUBLVCK, the chrome title, DEC. 18TH ★ OLD PARADE GROUND, ABUJA, the ticket URL, the Kalacious logo and the partner strip. The background has a poster-matched grunge treatment: blotchy distress, heavy speckle grain, scratches and dust, plus a light speckle over the type. The progression is purely visual: the background charges from near-black (7 days) to a deep blood red (event day), in a dark tone with a heavy vignette, the eye glow strengthens, and a 7-segment power bar fills one block per day.

`ASSETS=assets/ python3 tools/countdown.py 1080 1920 out/countdown` (also 1080 1350, 1080 1080)

## Countdown 4:5 final (Instagram post, 1080×1350), two versions
Layered design: a giant solid numeral behind the head that fades to black beneath the chin, the head in front (hat overlapping the ODUMODUBLVCK name, red halo, base feathered into black), and only the numeral's outline drawn over the head. DAYS TO GO sits beneath, followed by the day counter, title, DEC. 18TH ★ OLD PARADE GROUND, ABUJA, tickets and the partner logos. The logos are keyed individually off the poster texture into `assets/spons_clean.png`.
- `white-stroke`: thin white outline (`STROKE=white`)
- `red-metal-stroke`: metallic red outline with a red glow (`STROKE=red`)

`STROKE=white ASSETS=assets/ python3 tools/countdown.py 1080 1350 out/countdown` (or `STROKE=red`), zipped as `out/ROTM_COUNTDOWN_4x5_PNG.zip`.

## Countdown animations: 8 s, 4:5 (1080×1350), red-metal outline
`out/ROTM_COUNTDOWN_ANIM_4x5.zip` holds days 6 → 1 plus TODAY, 7 MP4s with song-only audio (source 10.88–18.88 s, so the drop lands at 1.0 s; -14 LUFS).
0–1 s power-up (the eye ignites, a scan line reveals the head, the Kalacious logo flickers on, the name glitches in) · 1.0 s drop flash and the solid numeral slams in behind the head · 1.05–2.2 s the metallic outline draws itself over the head, with sparks at the tips · 2.2 s DAYS TO GO slams in · 3.0–4.6 s the counter fills, the title assembles, the date wipes, tickets pop, partners fade up · then a hold with a slow push-in, kick-synced eye and outline pulses and a moving metal sheen.
```
ffmpeg -ss 10.88 -t 8 -i src.mp4 -vn -af "afade=t=in:d=0.05,afade=t=out:st=7.2:d=0.8,loudnorm=I=-14:TP=-1.0:LRA=11" -ar 48000 out/anim8.wav
STROKE=red DAYS=6,5,4,3,2,1,0 AUD=out/anim8.wav ASSETS=assets/ python3 tools/countdown_anim.py 1080 1350 out/countdown_anim
```
