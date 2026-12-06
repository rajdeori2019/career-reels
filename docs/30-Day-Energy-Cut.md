# 30-Day Energy Cut: the approved recipe

**Approved by Prafulla on 6 Dec 2026, on BM09 (BH01 + BM09 + BC01, @iamprafz).** He said: "this one is great. I can approve this video so save the process ... follow the same in all the upcoming videos."

Use this for every 30-Day reel recorded on the webcam (landscape, Teams/laptop). For phone-recorded reels the Daily Reel SOP still applies, with these same editing rules.

## 1. Rules Prafulla set (do not break)

1. **No background change.** He stays in his real room. No navy, no stripes, no cut-out, no white outline. ("the background change is making me look odd ... remove completely")
2. **Only Proven styles from the TRI Reel Style Guide**, inside the guide's limits: one camera shake, one showpiece (X4 glitch may be used at each section turn), max 2 clip-art, max 2 punch-ins, and the Energy v3 colour grade as it is.
3. **Cut every retake, repeat, false start and long pause.** Decide like a real editor; keep the last good take.
4. **High energy:** a new camera angle at least every 2.8 s, a graphic on almost every line, stock cutaways, transitions and SFX.
5. **Thumbnail in the start, and a strong cover** (from the thumbnail playbook, approved look on BM09): a text stack of at most 4 short boxes, each <= 8 words:
   credential pill ("RECRUITER · 13+ YEARS"), optional dark context line ("INTERVIEW KI LAST LINE"), **the mistake quote on yellow with a red X** ("SAB CLEAR HAI"), **the result on red** ("= OFFER GAYA").
   - Opening 2.6 s of the reel (`cover_stack`): pill + quote above his head, result box on his chest, live video, his face clear.
   - Cover / YouTube / LinkedIn thumbnail (`variants.stack_cover`): same boxes stacked above his head, sharp frame with a direct gaze (no blur, no shouting face), real room, everything inside the 3:4 grid crop (y 240-1680).
   - One yellow and one red accent only. Heavy sans (Poppins ExtraBold), no outlines or gradients.
6. **No text on his face.** Big words and captions sit on his chest. Cards and headers sit above his head.
7. **He approves the finished reel in Review before anything is scheduled.** Nothing posts on its own.

## 2. Steps

| # | Step | Tool | Output |
|---|---|---|---|
| 1 | Join hook + meat + CTA clips | studio `assemble.py` (via `step_prepare`) | `src.mp4`, `src.parts.json` |
| 2 | Transcribe (Groq Whisper large-v3, Hinglish hint) | studio `asr.py` | `words.json` |
| 3 | Map the speech: every stretch between pauses | `tools/retake_ear.py <a.wav>` | islands list |
| 4 | **Find retakes by sound**: phrases said twice | `tools/retake_ear.py` (MFCC + DTW, cost <= 4.05 = same words again) | repeats list |
| 5 | **Editor's decisions** in a cut sheet: which islands to keep per line (last good take), exact caption text (Roman Hinglish as said, checked against the bank script), one graphic per line | Claude, writing `specs/<reel>_cutsheet.json` | cut sheet |
| 6 | Reframe: face in the upper half, dark wall above, jacket fading to black below | `tools/energy_cut.py frame src.mp4 src_real.mp4` | `src_real.mp4` |
| 7 | Build the spec from the cut sheet | `tools/energy_cut.py spec cutsheet.json spec.json` | spec |
| 8 | `spec_lint.py` must PASS (`bg_change: false` mode) | engine | PASS |
| 9 | Cut + storyboard, check every frame against this page | engine `cut`, `storyboard` | storyboard |
| 10 | Render (studio, Windows, ~12 min for 37 s) | studio `step_render` | `Finished/<reel>.mp4`, real-room cover |
| 11 | QA: duration, loudness -14 LUFS, contact sheet, listen once | `qa_check.py`, contact sheet | |
| 12 | Prafulla approves in Review, then the studio schedules it | studio | |

## 3. What goes on screen (approved set)

| Moment | Style | How BM09 did it |
|---|---|---|
| First 2.6 s | Thumbnail stack (`cover_stack`) | "RECRUITER · 13+ YEARS" + "SAB CLEAR HAI" (yellow, red X) above the head, "= OFFER GAYA" (red) on the chest |
| Every cut + every 2.8 s | L1 / M1 angle change | wide 1.00 -> close 1.11 -> medium 1.05, centred on the face (`zoom_origin` [0.5, 0.4]), small white flash on cuts (`cut_flash` 0.12) |
| Almost every line | B9 keyword slam | small lead-in + BIG word on the chest (y 1330), yellow or white, plate on B-roll |
| Skit roles | H2 labels | HR / CANDIDATE yellow labels |
| Skit and story beats | R1 stock cutaways | 5 Pexels clips, each <= 1.8 s, trimmed to 3 s files first (HR asks, candidate answers, interview room, HR listens, team) |
| The mistake | P5 stamp + K6 red cross | "YAHIN GAYA OFFER" stamp at the bad answer |
| Section turns | X4 glitch + B10 header | "#1 Galti", "#2 Sahi sawaal" |
| The right question | P6 typing box + K5 green tick | the exact question types out at the top |
| The payoff | B11 build card | "Ek sahi sawaal" + 2 chips + badge |
| One big beat | camera shake (once) + punch-in (max 2) | on "INTEREST NAHI" |
| CTA | E2 comment card + E1 Save & Share | "COMMENT JAWAB", then the yellow pill with @handle |
| Always | C5 captions, S1 SFX, S2 music, G1 grade, A1 voice | captions y 1480 size 52; whoosh / swish / pop / chime on every graphic |

## 4. Retake rules (editor)

- Keep the **last complete** take of a line. Drop earlier tries, even partial ones ("aap koi ... koi sawaal" -> keep only the full line).
- `retake_ear.py` cost <= 4.05: treat as the same words again. Check the transcript around it, then drop the earlier island.
- Drop fragments: single words before a restart ("sir", "Instead, Insti", "ka?"), coughs, stray noises, Whisper hallucinations ("you" at the end).
- Natural repeats stay ("kuch aur bolte ho, HR kuch aur sunta hai").
- Lines that are not in the script and add nothing can go (BM09: "aur ye mera personal point of view hai").
- Pauses: gaps under 0.3 s stay natural; longer gaps inside a line are cut to about 0.16 s.

## 5. Files from BM09 (reference)

- Cut sheet: `specs/BM09_BH01_BC01_iamprafz_cutsheet.json`
- Tools: `tools/energy_cut.py`, `tools/retake_ear.py`
- Studio: `variants.real_cover()` makes the real-room cover when the spec has `bg_change: false`
