# UnsolvedScience_Suraj (`@unsolvedscience_suraj`) — Content & Automation Plan

## 1. Channel Audit & Target Audience Fit
- **Channel Niche:** Dark science, human-body & everyday science myths, cosmic paradoxes, and unexplained phenomena (`categoryId: 28` — Science & Technology).
- **Language:** English (`en`) — matching your uploaded Short (*"Never clean your ears with buds"*, `47s`, `IItfP8Dde1g`).
- **Audience & Common Problem:** Curious viewers (16–35) who swipe past boring textbook science and generic fluff—they stop when a video immediately challenges an **everyday habit or assumption** and reveals the real mechanism in clear visuals.
- **Immediate Fixes from Live Audit:**
  1. Replace old `AnimationRelates` / `stickman animation` description and tags with **UnsolvedScience** Science & Mystery SEO tags.
  2. Tighten Shorts from `47s` to **`30–38s`** with word-by-word captions (`16s` avg view duration on `47s` = 34% retention -> target `75–85%+`).
  3. Set `categoryId: "28"` (Science & Technology) instead of `22`.

---

## 2. Publishing Schedule (IST)
### Daily: 3 English Shorts (`1080×1920` · `30 fps` · `30–38s`)
1. **9:00 AM IST — Everyday Science / Body Myth** *(same format as "Never clean your ears with buds")*
   - *Examples:* *"Why you should never hold a sneeze"*, *"What actually happens if you sleep with wet hair"*, *"Why cold water wakes you up faster than coffee"*
2. **2:00 PM IST — Dark Science & Brain Glitches**
   - *Examples:* *"Why your brain invents faces in the dark"*, *"The 7-minute activity burst after death"*, *"Why you hear your name when nobody called"*
3. **8:00 PM IST — Cosmic Paradox / Unexplained Truth (Funnel to Long Video)**
   - *Examples:* *"The star that appears older than the universe"*, *"Why time moves slower at your feet than your head"*

### Alternate Days (Mon / Wed / Fri / Sun · 6:30 PM IST): 1 Long-Form English Video (`1920×1080` · `8–10 min`)
- **Target Length:** `8:30 – 9:45` (`~1,250–1,450` spoken words) — qualifies for mid-roll ads and builds **8,000 watch hours** toward Feb 2027 YPP.
- **Sample Weekly Long-Form Topics:**
  - *Day 1 (Mon):* **7 Everyday Habits Science Says Are Slowly Harming You** (`9 min`)
  - *Day 3 (Wed):* **5 Terrifying Glitches Your Brain Plays On You Every Night** (`9 min`)
  - *Day 5 (Fri):* **The Darkest Paradoxes in Physics Scientists Still Can't Explain** (`9.5 min`)
  - *Day 7 (Sun):* **Deep-Sea & Space Signals We Were Never Meant to Hear** (`8.5 min`)

---

## 3. Repeatable Structure & Growth CTAs
### Shorts Structure (`30–38s`)
1. **0–3s Hook:** Challenge an everyday habit or drop a mind-bending question (`"Never do X..."`).
2. **3–14s Mechanism:** Show visually *what actually happens* inside the body/physics.
3. **14–27s Escalation / Shocking Truth:** The twist or hidden consequence.
4. **27–36s Safe Fix + CTA:** One practical takeaway + specific comment prompt + Subscribe/Related Video link (`"Do you still use cotton buds? Comment YES or NO, and watch the full 9-minute breakdown linked below."`).

### Long-Form Structure (`8–10 min`)
1. **0:00–0:30 Open Loop Hook:** State the mystery + promise the biggest revelation at the end.
2. **0:30–2:00 Relatable Baseline:** Ground the science in an everyday experience.
3. **2:00–7:30 3–5 Escalating Chapters:** Pattern interrupt every 15–20s (diagrams, B-roll, zoom callouts, sound risers, chapter cards).
4. **7:30–9:00 Payoff & Unanswered Question:** Tie back to the 0:00 hook.
5. **9:00–9:30 End-Screen Bridge CTA:** Point directly to the next related long-form video for binge sessions.

---

## 4. Feb 2027 YouTube Policy Compliance
- **Dual YPP Path:** 3 daily Shorts drive rapid subscriber/discovery growth (20M Shorts path), while alternate-day `8–10 min` videos build watch time efficiently (8,000 watch-hour path).
- **Avoid "Inauthentic Content" Flags:**
  - Never use static slideshows or mismatched copied descriptions (`AnimationRelates`).
  - Use dynamic Hyperframes motion, visual diagrams/HUD overlays, varied pacing, and **ideally record your own real English voiceover** for the 8–10 min long videos (keeping free TTS for Shorts or voice-assisted testing).
- **Synthetic Content Toggle:** Mark **Altered or synthetic content → Yes** in YouTube Studio whenever photorealistic AI scenes are included.

---

## 5. Free Cloud Automation Upgrade Path
1. **GitHub Actions Schedule:** Update `.github/workflows/daily_shorts.yml` cron to `30 3,8,14 * * *` (9 AM, 2 PM, 8 PM IST) for 3 English Shorts/day, and add `.github/workflows/alternate_long.yml` (`30 12 */2 * *` UTC) for the 8–10 min English video (`1920×1080`).
2. **Free Engines:** `Kokoro-82M` (`am_adam` / `af_heart` — 100% offline free) or `edge-tts` (`en-US-AndrewMultilingualNeural`), `Hyperframes` + FFmpeg rendering, and free **YouTube Data API v3** (`upload_youtube.py`, always `public` by default with auto `containsSyntheticMedia: true`).
