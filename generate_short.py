"""Reusable Shorts generator for the Daily YouTube Shorts automation.

Reads a JSON config (6 beats: hook, setup, escalate, panic, twist, cta),
generates expressive Hindi voiceover (calm pacing, de-essing, warm studio EQ),
mixes -14 LUFS horror soundtrack, builds animated handheld Hyperframes scenes
with consistent Aarav visuals and word-synced Devanagari captions, checks with
Hyperframes, and renders short.mp4 + youtube_upload_pack.md into --out-dir.
"""
import argparse
import asyncio
import glob
import json
import math
import os
import re
import shutil
import subprocess
import sys
import numpy as np
import edge_tts
import script_enhancer as SE

ROOT = os.path.dirname(os.path.abspath(__file__))
SHARED_DIR = os.path.join(ROOT, "shared_assets")
SK_SCRIPTS = SHARED_DIR if os.path.exists(os.path.join(SHARED_DIR, "hk_audio.py")) else os.path.join(ROOT, ".agents", "skills", "desi-horror-reel-generator", "scripts")
SHARED_SCENES = os.path.join(ROOT, "shared_assets", "scenes") if os.path.isdir(os.path.join(ROOT, "shared_assets", "scenes")) else os.path.join(ROOT, "realistic-v2-project", "assets", "scenes")
SHARED_FONTS = os.path.join(ROOT, "shared_assets", "fonts") if os.path.isdir(os.path.join(ROOT, "shared_assets", "fonts")) else os.path.join(ROOT, "realistic-v2-project", "assets", "fonts")
WIN_HF_CLI = r"C:\Users\KINGSURAJSUMAN\AppData\Local\npm-cache\_npx\702923228c2ce1e6\node_modules\hyperframes\bin\hyperframes.mjs"


def hf_cmd(*args: str) -> list[str]:
    if os.path.exists(WIN_HF_CLI):
        nvm_nodes = sorted(glob.glob(os.path.expanduser(r"~\AppData\Local\nvm\v*\node.exe")), reverse=True)
        node_bin = shutil.which("node") or (
            nvm_nodes[0] if nvm_nodes else (
                r"C:\Program Files\nodejs\node.exe" if os.path.exists(r"C:\Program Files\nodejs\node.exe") else "node"
            )
        )
        return [node_bin, WIN_HF_CLI, *args]
    hf_bin = shutil.which("hyperframes")
    if hf_bin:
        return [hf_bin, *args]
    npx_bin = shutil.which("npx.cmd") or shutil.which("npx") or "npx"
    return [npx_bin, "-y", "hyperframes", *args]

sys.path.insert(0, SK_SCRIPTS)
import hk_audio as A
import gemini_tts as GTTS
import unique_visuals as UV

VOICE = "en-US-AndrewMultilingualNeural"
SR = A.SR

HOST_BADGE_CSS = """
    .host-strip {
      position: absolute; left: 140px; top: 228px; width: 800px; z-index: 8; pointer-events: none;
      display: flex; justify-content: center;
    }
    .host-pill {
      display: inline-flex; align-items: center; gap: 12px; padding: 7px 18px 7px 9px; border-radius: 999px;
      background: rgba(6, 11, 20, 0.86); border: 1px solid rgba(34, 211, 238, 0.50);
      box-shadow: 0 8px 24px rgba(0, 0, 0, 0.45);
      color: #E2E8F0; font-size: 23px; font-weight: 700; letter-spacing: 0.08em;
    }
    .host-avatar {
      width: 42px; height: 42px; border-radius: 50%; object-fit: cover; object-position: 50% 25%;
      border: 2px solid rgba(34, 211, 238, 0.90); flex-shrink: 0;
    }
    .host-dot { width: 9px; height: 9px; border-radius: 50%; background: #22D3EE; display: inline-block; }
    .host-bars { display: inline-flex; align-items: flex-end; gap: 4px; height: 18px; }
    .host-bar { width: 4px; border-radius: 2px; background: #22D3EE; height: 8px; }
"""

HOST_WAVE_JS = """
    function pulseHostWave(t) {
      for (let i = 1; i <= 4; i++) {
        const el = document.getElementById("hb-" + i);
        if (el) {
          const h = 6 + Math.abs(Math.sin(t * (5.2 + i * 1.4) + i)) * 12;
          el.style.height = h.toFixed(1) + "px";
        }
      }
    }
"""

ATMO_SCRIPT = """
    const cvs = document.getElementById("atmo-canvas");
    const ctx = cvs ? cvs.getContext("2d") : null;
    const motes = [];
    for (let i = 0; i < 36; i++) {
      const s1 = Math.sin(i * 12.9898) * 43758.5453;
      const s2 = Math.sin(i * 78.233) * 43758.5453;
      motes.push({
        x: (s1 - Math.floor(s1)) * 1080,
        y: (s2 - Math.floor(s2)) * 1920,
        r: 1.4 + (i % 4) * 0.9,
        vx: ((i % 2 === 0 ? 1 : -1) * (10 + (i % 7) * 4)),
        vy: -(18 + (i % 9) * 5),
        a: 0.10 + (i % 5) * 0.04
      });
    }
    function renderAtmo(t) {
      if (!ctx) return;
      ctx.clearRect(0, 0, 1080, 1920);
      for (const m of motes) {
        const px = ((m.x + m.vx * t) % 1080 + 1080) % 1080;
        const py = ((m.y + m.vy * t) % 1920 + 1920) % 1920;
        ctx.fillStyle = `rgba(215, 228, 245, ${m.a})`;
        ctx.beginPath();
        ctx.arc(px, py, m.r, 0, Math.PI * 2);
        ctx.fill();
      }
      // Subtle 35mm sensor film grain specks to reduce static-image stiffness
      let seed = (Math.floor(t * 24) * 1664525 + 1013904223) >>> 0;
      for (let g = 0; g < 110; g++) {
        seed = (seed * 1664525 + 1013904223) >>> 0;
        const gx = seed % 1080;
        seed = (seed * 1664525 + 1013904223) >>> 0;
        const gy = seed % 1920;
        const ga = (g % 2 === 0) ? 0.032 : 0.022;
        ctx.fillStyle = (g % 3 === 0) ? `rgba(186, 230, 253, ${ga})` : `rgba(255, 255, 255, ${ga})`;
        ctx.fillRect(gx, gy, 2, 2);
      }
    }
"""


def ff_dur(path: str) -> float:
    return float(
        subprocess.check_output(
            [
                "ffprobe", "-v", "error", "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1", path,
            ],
            text=True,
        ).strip()
    )


async def synth_beat(proj: str, idx: int, b: dict, voice: str = VOICE):
    wav_path = os.path.join(proj, f"assets/vo_parts/beat_{idx}.wav")
    words, dur = await A.synth_natural_vo(
        b["text"],
        voice,
        wav_path,
        os.path.join(proj, "assets/vo_parts"),
        f"beat_{idx}",
        rate=b.get("rate", "+0%"),
        pitch=b.get("pitch", "+0Hz"),
        gain=float(b.get("gain", 1.0)),
    )
    return wav_path, words, dur


def place(buf, sfx, t_sec, gain=1.0):
    idx = int(t_sec * SR)
    end = min(len(buf), idx + len(sfx))
    if end > idx:
        buf[idx:end] += sfx[: end - idx] * gain


async def build_audio(proj: str, cfg: dict):
    os.makedirs(os.path.join(proj, "assets/vo_parts"), exist_ok=True)
    concat_files = []
    all_words = []
    beat_ranges = {}
    cursor = 0.20

    lead_wav = os.path.join(proj, "assets/vo_parts/lead.wav")
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "0.20", lead_wav],
        check=True,
    )
    concat_files.append(lead_wav)

    voice = cfg.get("voice", VOICE)
    gemini_beats: dict[int, tuple[str, list[dict], float]] = {}
    if GTTS._get_api_keys():
        g_wavs = [os.path.join(proj, f"assets/vo_parts/beat_{i}.wav") for i in range(len(cfg["beats"]))]
        g_res = GTTS.synth_batch_gemini(
            [b["text"] for b in cfg["beats"]],
            g_wavs,
            os.path.join(proj, "assets/vo_parts"),
            voice_name=os.environ.get("GEMINI_TTS_VOICE", GTTS.DEFAULT_GEMINI_VOICE),
            gain=1.0,
            batch_tag=f"b_{cfg.get('id', 'short')}",
        )
        if g_res:
            for i, (wp, (wds, d)) in enumerate(zip(g_wavs, g_res)):
                gemini_beats[i] = (wp, wds, d)

    for idx, b in enumerate(cfg["beats"]):
        if idx in gemini_beats:
            wav_path, words, dur = gemini_beats[idx]
        else:
            wav_path, words, dur = await synth_beat(proj, idx, b, voice)
        beat_start = cursor
        for w in words:
            all_words.append({
                "text": w["text"],
                "beat": b["name"],
                "start": round(beat_start + w["start"], 3),
                "end": round(beat_start + w["end"], 3),
            })
        beat_ranges[b["name"]] = {"start": round(beat_start, 3), "end": round(beat_start + dur, 3)}
        concat_files.append(wav_path)
        cursor += dur

        gap_wav = os.path.join(proj, f"assets/vo_parts/gap_{idx}.wav")
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error", "-f", "lavfi",
                "-i", "anullsrc=r=48000:cl=mono", "-t", str(b["pause_after"]), gap_wav,
            ],
            check=True,
        )
        concat_files.append(gap_wav)
        cursor += b["pause_after"]

    list_txt = os.path.join(proj, "assets/vo_parts/concat.txt")
    with open(list_txt, "w", encoding="utf-8") as f:
        for p in concat_files:
            f.write(f"file '{os.path.abspath(p)}'\n")

    vo_wav = os.path.join(proj, "assets/voiceover.wav")
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", list_txt, vo_wav],
        check=True,
    )

    total = min(float(math.ceil((ff_dur(vo_wav) + 0.6) * 2.0) / 2.0), 52.0)
    with open(os.path.join(proj, "assets/words.json"), "w", encoding="utf-8") as f:
        json.dump(all_words, f, ensure_ascii=False, indent=2)
    with open(os.path.join(proj, "assets/beats.json"), "w", encoding="utf-8") as f:
        json.dump(beat_ranges, f, ensure_ascii=False, indent=2)

    n = int(total * SR)
    vo_raw = A.load_audio(vo_wav, SR)
    vo = np.zeros(n, np.float32)
    vo[: min(n, len(vo_raw))] = vo_raw[: min(n, len(vo_raw))]
    vo = A.norm(vo, 0.90)

    is_science = cfg.get("theme", "science") == "science"
    if is_science:
        bed = A.science_bed(total, seed=cfg.get("seed", 77), sr=SR) * 0.11
    else:
        bed = A.horror_bed(total, seed=cfg.get("seed", 77), sr=SR) * 0.13
    fi = int(0.8 * SR)
    bed[:fi] *= np.linspace(0, 1, fi)

    t_tw = beat_ranges["twist"]["start"]
    d0, d1, d2 = int(max(0, (t_tw - 0.7)) * SR), int(max(0, (t_tw - 0.4)) * SR), int(min(total, (t_tw + 0.15)) * SR)
    if d1 > d0:
        bed[d0:d1] *= np.linspace(1, 0, d1 - d0)
    if d2 > d1:
        bed[d1:d2] = 0.0

    fo = int((total - 1.0) * SR)
    bed[fo:] *= np.linspace(1, 0, n - fo)

    sfx = np.zeros(n, np.float32)
    if is_science:
        place(sfx, A.sfx_sub_drop(SR), 0.12, 0.30)
        place(sfx, A.sfx_scan_pulse(SR), beat_ranges["setup"]["start"] + 0.4, 0.18)
        place(sfx, A.sfx_whoosh(SR, 0.7), beat_ranges["escalate"]["start"], 0.18)
        place(sfx, A.sfx_scan_pulse(SR), beat_ranges["panic"]["start"] + 0.2, 0.20)
        place(sfx, A.sfx_riser(SR, 2.2), max(0.0, beat_ranges["twist"]["start"] - 1.0), 0.22)
        place(sfx, A.sfx_sub_drop(SR), beat_ranges["twist"]["end"] - 0.75, 0.38)
        place(sfx, A.sfx_whoosh(SR, 0.8), beat_ranges["cta"]["start"], 0.16)
    else:
        place(sfx, A.sfx_hit(SR), 0.15, 0.28)
        place(sfx, A.sfx_bell(SR), beat_ranges["setup"]["start"] + 1.0, 0.18)
        place(sfx, A.sfx_wind(SR, 2.8), beat_ranges["escalate"]["start"] + 0.5, 0.24)
        place(sfx, A.sfx_knock(SR, 3), beat_ranges["escalate"]["start"] + 2.8, 0.34)
        place(sfx, A.sfx_heartbeat(SR, 3), beat_ranges["panic"]["start"], 0.34)
        place(sfx, A.sfx_riser(SR, 3.0), beat_ranges["twist"]["start"] + 1.6, 0.26)
        place(sfx, A.sfx_stinger(SR), beat_ranges["twist"]["end"] - 0.65, 0.52)
        place(sfx, A.sfx_hit(SR), beat_ranges["twist"]["end"] - 0.60, 0.46)
        place(sfx, A.sfx_whoosh(SR, 0.8), beat_ranges["cta"]["start"], 0.18)

    hop = int(0.02 * SR)
    vo_env = np.abs(vo[: (n // hop) * hop].reshape(-1, hop)).max(axis=1)
    vo_env = np.repeat(vo_env, hop)
    if len(vo_env) < n:
        vo_env = np.pad(vo_env, (0, n - len(vo_env)))
    duck = 1.0 - 0.38 * np.clip(vo_env * 2.5, 0.0, 1.0)

    mix = np.clip(vo + (bed + sfx) * duck, -0.98, 0.98)
    raw_mix = os.path.join(proj, "assets/master_raw.wav")
    A.save_wav(raw_mix, mix, SR)
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-i", raw_mix,
            "-af", "loudnorm=I=-14:TP=-1.5:LRA=9",
            "-ar", "48000", "-ac", "2", os.path.join(proj, "assets/master_audio.wav"),
        ],
        check=True,
    )
    os.remove(raw_mix)
    return total, all_words, beat_ranges


def write_composition(proj: str, cfg: dict, total: float, words: list, beats: dict):
    groups_words = []
    cur = []
    for i, w in enumerate(words):
        cur.append(w)
        if i + 1 < len(words):
            nxt = words[i + 1]
            if nxt["beat"] != w["beat"] or (nxt["start"] - w["end"]) > 0.20 or len(cur) >= 6:
                groups_words.append(cur)
                cur = []
        else:
            groups_words.append(cur)

    danger = {w.lower() for w in cfg.get("danger_words", [])}
    clue = {w.lower() for w in cfg.get("clue_words", [])}
    cta = {"कमेंट", "लिखें", "बताएं", "सब्सक्राइब", "शहर", "comment", "yes", "no", "subscribe", "watch", "below"}
    cta.update(w.lower() for w in cfg.get("cta_words", []))

    groups = []
    for gi, chunk in enumerate(groups_words):
        gs = max(0.0, round(chunk[0]["start"] - 0.07, 3))
        ge = round(chunk[-1]["end"] + 0.16, 3)
        if gi + 1 < len(groups_words):
            ns = round(groups_words[gi + 1][0]["start"] - 0.07, 3)
            if ge > ns:
                ge = round(ns - 0.02, 3)
        groups.append({"id": f"cap-g{gi}", "start": gs, "end": ge, "words": chunk})

    divs = []
    js_groups = []
    for g in groups:
        spans = []
        w_ent = []
        for wi, w in enumerate(g["words"]):
            wid = f"{g['id']}-w{wi}"
            t = w["text"]
            norm_t = re.sub(r"[^\w%]", "", t.lower())
            spans.append(f'      <span id="{wid}" class="cap-word">{t}</span>')
            col = "#EF4444" if norm_t in danger else ("#22D3EE" if norm_t in cta else ("#F59E0B" if norm_t in clue else "#FFFFFF"))
            w_ent.append({"id": f"#{wid}", "start": w["start"], "end": w["end"], "hiCol": col})
        divs.append(f'    <div id="{g["id"]}" class="cap-group">\n' + "\n".join(spans) + "\n    </div>")
        js_groups.append({"id": f"#{g['id']}", "start": g["start"], "end": g["end"], "words": w_ent})

    captions_html = f"""<template>
  <style>
    @font-face {{ font-family: "DevaBold"; src: url("assets/fonts/FreeSansBold.ttf") format("truetype"); font-weight: 700; }}
    #root {{ position: absolute; inset: 0; overflow: visible; font-family: "DevaBold", sans-serif; pointer-events: none; }}
    .cap-group {{
      position: absolute; left: 140px; top: 1120px; width: 760px;
      display: flex; flex-wrap: wrap; justify-content: center; align-items: baseline;
      gap: 10px 16px; padding: 16px 22px; border-radius: 18px;
      background: rgba(6, 7, 11, 0.80); border: 1px solid rgba(255, 255, 255, 0.14);
      opacity: 0; visibility: hidden; overflow: visible;
    }}
    .cap-word {{ display: inline-block; font-size: 42px; font-weight: 700; line-height: 1.3; color: #94A3B8; text-shadow: 0 2px 10px rgba(0,0,0,0.9); }}
  </style>
  <div id="root" data-composition-id="captions" data-width="1080" data-height="1920">
{chr(10).join(divs)}
  </div>
  <script>
    window.__timelines = window.__timelines || {{}};
    const tl = gsap.timeline({{ paused: true }});
    const groups = {json.dumps(js_groups, ensure_ascii=False)};
    for (const g of groups) {{
      tl.set(g.id, {{ visibility: "visible", opacity: 0 }}, g.start);
      tl.fromTo(g.id, {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.1 }}, g.start);
      for (const w of g.words) {{
        const endAt = Math.max(w.start + 0.08, w.end);
        tl.fromTo(w.id, {{ color: "#94A3B8", scale: 1 }}, {{ color: w.hiCol, scale: 1.07, duration: 0.06 }}, w.start);
        tl.fromTo(w.id, {{ color: w.hiCol, scale: 1.07 }}, {{ color: "#F1F5F9", scale: 1, duration: 0.06, immediateRender: false }}, endAt);
      }}
      tl.fromTo(g.id, {{ opacity: 1, y: 0 }}, {{ opacity: 0, y: -6, duration: 0.09, immediateRender: false }}, Math.max(g.start + 0.1, g.end - 0.09));
      tl.set(g.id, {{ opacity: 0, visibility: "hidden" }}, g.end);
    }}
    window.__timelines["captions"] = tl;
  </script>
</template>
"""
    os.makedirs(os.path.join(proj, "compositions"), exist_ok=True)
    with open(os.path.join(proj, "compositions/captions.html"), "w", encoding="utf-8") as f:
        f.write(captions_html)

    t_setup = beats["setup"]["start"]
    t_esc = beats["escalate"]["start"]
    t_panic = beats["panic"]["start"]
    t_tw = beats["twist"]["start"]
    t_tw_end = beats["twist"]["end"]
    t_cta = beats["cta"]["start"]

    split_t = round(t_panic - 0.1, 3)
    p2_dur = round(total - split_t, 3)

    part1_html = f"""<template>
  <style>
    @font-face {{ font-family: "DevaBold"; src: url("assets/fonts/FreeSansBold.ttf") format("truetype"); font-weight: 700; }}
    #root {{ position: absolute; inset: 0; overflow: hidden; background: #050608; font-family: "DevaBold", sans-serif; }}
    #cam-rig-1 {{ position: absolute; inset: -16px; }}
    .shot-layer {{ position: absolute; inset: 0; overflow: hidden; opacity: 0; }}
    .shot-img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
    .cold-tint {{ position: absolute; inset: 0; pointer-events: none; background: rgba(16, 42, 74, 0.30); mix-blend-mode: color; }}
    #atmo-canvas {{ position: absolute; inset: 0; width: 1080px; height: 1920px; pointer-events: none; z-index: 5; }}
    .vignette {{ position: absolute; inset: 0; pointer-events: none; background: radial-gradient(circle at 50% 42%, rgba(0,0,0,0) 34%, rgba(3,4,8,0.82) 100%); z-index: 6; }}
    .flash-white {{ position: absolute; inset: 0; pointer-events: none; background: rgba(220,235,255,0.72); opacity: 0; z-index: 7; }}
    {HOST_BADGE_CSS}
    .hook-badge {{ position: absolute; left: 140px; top: 298px; width: 800px; text-align: center; z-index: 8; pointer-events: none; }}
    .hook-pill {{ display: inline-block; padding: 10px 24px; border-radius: 999px; background: rgba(185,28,28,0.88); border: 1px solid rgba(252,165,165,0.5); color: #FFF; font-size: 32px; font-weight: 700; }}
  </style>
  <div id="root" data-composition-id="scenes-p1" data-width="1080" data-height="1920">
    <div id="cam-rig-1" data-layout-allow-overflow>
      <div id="p1-hook" class="shot-layer clip" data-start="0" data-duration="{round(t_setup + 0.15, 3)}" style="opacity: 1;">
        <img id="p1-img-hook" class="shot-img" data-layout-allow-overflow src="assets/scenes/{cfg['p1_imgs'][0]}" alt="Hook" />
      </div>
      <div id="p1-setup" class="shot-layer clip" data-start="{round(t_setup - 0.1, 3)}" data-duration="{round(t_esc - t_setup + 0.2, 3)}">
        <img id="p1-img-setup" class="shot-img" data-layout-allow-overflow src="assets/scenes/{cfg['p1_imgs'][1]}" alt="Setup" />
      </div>
      <div id="p1-esc" class="shot-layer clip" data-start="{round(t_esc - 0.1, 3)}" data-duration="{round(split_t - t_esc + 0.2, 3)}">
        <img id="p1-img-esc" class="shot-img" data-layout-allow-overflow src="assets/scenes/{cfg['p1_imgs'][2]}" alt="Escalate" />
        <div class="cold-tint" data-layout-allow-overlap></div>
      </div>
    </div>
    <div class="host-strip" data-layout-allow-overlap>
      <div class="host-pill"><img class="host-avatar" src="assets/scenes/{cfg.get('logo_img', 'channel_logo.jpg')}" alt="Channel Logo" /><span class="host-dot"></span><span>{cfg.get('host_badge', 'SURAJ • UNSOLVED SCIENCE')}</span><span class="host-bars"><span id="hb-1" class="host-bar"></span><span id="hb-2" class="host-bar"></span><span id="hb-3" class="host-bar"></span><span id="hb-4" class="host-bar"></span></span></div>
    </div>
    <div id="hook-badge" class="hook-badge clip" data-start="0" data-duration="{round(t_setup - 0.3, 3)}"><span class="hook-pill">{cfg['hook_pill']}</span></div>
    <canvas id="atmo-canvas" width="1080" height="1920" data-layout-allow-overlap></canvas>
    <div class="vignette" data-layout-allow-overlap></div>
    <div id="p1-flash" class="flash-white" data-layout-allow-overlap></div>
  </div>
  <script>
    window.__timelines = window.__timelines || {{}};
    {ATMO_SCRIPT}
    {HOST_WAVE_JS}
    const tl = gsap.timeline({{
      paused: true,
      onUpdate: function() {{
        const t = this.time();
        renderAtmo(t);
        pulseHostWave(t);
        const rig = document.getElementById("cam-rig-1");
        if (rig) {{
          const dx = Math.sin(t * 1.9) * 5 + Math.cos(t * 3.7) * 2.5;
          const dy = Math.cos(t * 1.5) * 6 + Math.sin(t * 2.9) * 2.5;
          rig.style.transform = `translate3d(${{dx.toFixed(2)}}px, ${{dy.toFixed(2)}}px, 0)`;
        }}
      }}
    }});
    tl.fromTo("#p1-img-hook", {{ scale: 1.05, y: 36 }}, {{ scale: 1.15, y: 16, duration: {t_setup}, ease: "none" }}, 0);
    tl.fromTo("#hook-badge", {{ opacity: 1, y: 0 }}, {{ opacity: 0, y: -10, duration: 0.25 }}, {max(0.5, t_setup - 0.5)});
    tl.fromTo("#p1-hook", {{ opacity: 1 }}, {{ opacity: 0, duration: 0.18 }}, {round(t_setup - 0.1, 3)});

    tl.fromTo("#p1-setup", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.18 }}, {round(t_setup - 0.08, 3)});
    tl.fromTo("#p1-img-setup", {{ scale: 1.03, y: 14 }}, {{ scale: 1.18, y: -14, duration: {round(t_esc - t_setup, 3)}, ease: "none" }}, {round(t_setup, 3)});
    tl.fromTo("#p1-setup", {{ opacity: 1 }}, {{ opacity: 0, duration: 0.18, immediateRender: false }}, {round(t_esc - 0.1, 3)});

    tl.fromTo("#p1-esc", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.18 }}, {round(t_esc - 0.08, 3)});
    tl.fromTo("#p1-img-esc", {{ scale: 1.04, y: 12 }}, {{ scale: 1.22, y: -16, duration: {round(split_t - t_esc, 3)}, ease: "none" }}, {round(t_esc, 3)});
    tl.fromTo("#p1-flash", {{ opacity: 0 }}, {{ opacity: 0.52, duration: 0.06 }}, {round(t_esc + 0.6, 3)});
    tl.fromTo("#p1-flash", {{ opacity: 0.52 }}, {{ opacity: 0, duration: 0.22, immediateRender: false }}, {round(t_esc + 0.66, 3)});
    tl.fromTo("#p1-esc", {{ x: 0 }}, {{ x: 9, duration: 0.06, immediateRender: false }}, {round(t_esc + 2.8, 3)});
    tl.fromTo("#p1-esc", {{ x: 9 }}, {{ x: -8, duration: 0.06, immediateRender: false }}, {round(t_esc + 2.86, 3)});
    tl.fromTo("#p1-esc", {{ x: -8 }}, {{ x: 0, duration: 0.07, immediateRender: false }}, {round(t_esc + 2.92, 3)});
    renderAtmo(0);
    window.__timelines["scenes-p1"] = tl;
  </script>
</template>
"""

    tw_loc = round(t_tw - split_t, 3)
    tw_end_loc = round(t_tw_end - split_t, 3)
    cta_loc = round(t_cta - split_t, 3)

    part2_html = f"""<template>
  <style>
    @font-face {{ font-family: "DevaBold"; src: url("assets/fonts/FreeSansBold.ttf") format("truetype"); font-weight: 700; }}
    #root {{ position: absolute; inset: 0; overflow: hidden; background: #050608; font-family: "DevaBold", sans-serif; }}
    #cam-rig-2 {{ position: absolute; inset: -16px; }}
    .shot-layer {{ position: absolute; inset: 0; overflow: hidden; opacity: 0; }}
    .shot-img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
    .night-blue {{ position: absolute; inset: 0; pointer-events: none; background: rgba(8, 22, 48, 0.44); mix-blend-mode: multiply; }}
    .crimson-tint {{ position: absolute; inset: 0; pointer-events: none; background: radial-gradient(circle at 50% 42%, rgba(165,14,24,0.28) 0%, rgba(18,4,8,0.78) 100%); opacity: 0; }}
    #atmo-canvas {{ position: absolute; inset: 0; width: 1080px; height: 1920px; pointer-events: none; z-index: 5; }}
    .vignette {{ position: absolute; inset: 0; pointer-events: none; background: radial-gradient(circle at 50% 42%, rgba(0,0,0,0) 34%, rgba(3,4,8,0.82) 100%); z-index: 6; }}
    .flash-red {{ position: absolute; inset: 0; pointer-events: none; background: rgba(195,12,24,0.68); opacity: 0; z-index: 7; }}
    .twist-card {{ position: absolute; left: 140px; top: 305px; width: 800px; text-align: center; opacity: 0; z-index: 8; pointer-events: none; }}
    .twist-year {{ font-size: 40px; font-weight: 700; letter-spacing: 0.16em; color: #FCA5A5; text-shadow: 0 4px 18px rgba(0,0,0,0.95); }}
    .twist-name {{ margin-top: 10px; font-size: 76px; font-weight: 900; color: #EF4444; text-shadow: 0 6px 28px rgba(0,0,0,0.98); }}
    .cta-card {{
      position: absolute; left: 140px; top: 302px; width: 800px; text-align: center; opacity: 0; z-index: 8; pointer-events: none;
      padding: 18px 22px; border-radius: 20px; background: rgba(8,12,22,0.86); border: 1px solid rgba(34,211,238,0.45);
    }}
    {HOST_BADGE_CSS}
    .cta-kicker {{ font-size: 28px; font-weight: 700; color: #22D3EE; }}
    .cta-main {{ margin-top: 8px; font-size: 40px; font-weight: 700; color: #FFF; line-height: 1.25; }}
  </style>
  <div id="root" data-composition-id="scenes-p2" data-width="1080" data-height="1920">
    <div id="cam-rig-2" data-layout-allow-overflow>
      <div id="p2-panic" class="shot-layer clip" data-start="0" data-duration="{round(tw_loc + 0.1, 3)}" style="opacity: 1;">
        <img id="p2-img-panic" class="shot-img" data-layout-allow-overflow src="assets/scenes/{cfg['p2_imgs'][0]}" alt="Panic" />
        <div class="night-blue" data-layout-allow-overlap></div>
      </div>
      <div id="p2-twist" class="shot-layer clip" data-start="{round(tw_loc - 0.1, 3)}" data-duration="{round(cta_loc - tw_loc + 0.3, 3)}">
        <img id="p2-img-twist" class="shot-img" data-layout-allow-overflow src="assets/scenes/{cfg['p2_imgs'][1]}" alt="Twist" />
        <div id="p2-crimson" class="crimson-tint" data-layout-allow-overlap></div>
      </div>
      <div id="p2-cta" class="shot-layer clip" data-start="{cta_loc}" data-duration="{round(p2_dur - cta_loc, 3)}">
        <img id="p2-img-cta" class="shot-img" data-layout-allow-overflow src="assets/scenes/{cfg.get('cta_img', 'host_suraj.jpg')}" alt="Host Suraj CTA" />
        <div class="night-blue" data-layout-allow-overlap></div>
      </div>
    </div>
    <div class="host-strip" data-layout-allow-overlap>
      <div class="host-pill"><img class="host-avatar" src="assets/scenes/{cfg.get('logo_img', 'channel_logo.jpg')}" alt="Channel Logo" /><span class="host-dot"></span><span>{cfg.get('host_badge', 'SURAJ • UNSOLVED SCIENCE')}</span><span class="host-bars"><span id="hb-1" class="host-bar"></span><span id="hb-2" class="host-bar"></span><span id="hb-3" class="host-bar"></span><span id="hb-4" class="host-bar"></span></span></div>
    </div>
    <div id="p2-twist-card" class="twist-card clip" data-start="{round(tw_end_loc - 2.3, 3)}" data-duration="2.3">
      <div class="twist-year">{cfg['twist_kicker']}</div>
      <div class="twist-name">{cfg['twist_main']}</div>
    </div>
    <div id="p2-cta-card" class="cta-card clip" data-start="{round(cta_loc + 0.15, 3)}" data-duration="{round(p2_dur - cta_loc - 0.15, 3)}">
      <div class="cta-kicker">{cfg['cta_kicker']}</div>
      <div class="cta-main">{cfg['cta_main']}</div>
    </div>
    <canvas id="atmo-canvas" width="1080" height="1920" data-layout-allow-overlap></canvas>
    <div class="vignette" data-layout-allow-overlap></div>
    <div id="p2-flash-red" class="flash-red" data-layout-allow-overlap></div>
  </div>
  <script>
    window.__timelines = window.__timelines || {{}};
    {ATMO_SCRIPT}
    {HOST_WAVE_JS}
    const tl = gsap.timeline({{
      paused: true,
      onUpdate: function() {{
        const t = this.time();
        renderAtmo(t + {split_t});
        pulseHostWave(t + {split_t});
        const rig = document.getElementById("cam-rig-2");
        if (rig) {{
          const dx = Math.sin(t * 2.1) * 5.5 + Math.cos(t * 4.1) * 2.5;
          const dy = Math.cos(t * 1.7) * 6 + Math.sin(t * 3.1) * 2.5;
          rig.style.transform = `translate3d(${{dx.toFixed(2)}}px, ${{dy.toFixed(2)}}px, 0)`;
        }}
      }}
    }});
    tl.fromTo("#p2-img-panic", {{ scale: 1.04, y: 12 }}, {{ scale: 1.16, y: -12, duration: {tw_loc}, ease: "none" }}, 0);
    tl.fromTo("#p2-panic", {{ x: 0 }}, {{ x: 8, duration: 0.05 }}, 0.15);
    tl.fromTo("#p2-panic", {{ x: 8 }}, {{ x: -8, duration: 0.05, immediateRender: false }}, 0.20);
    tl.fromTo("#p2-panic", {{ x: -8 }}, {{ x: 0, duration: 0.06, immediateRender: false }}, 0.25);
    tl.fromTo("#p2-panic", {{ opacity: 1 }}, {{ opacity: 0, duration: 0.15, immediateRender: false }}, {round(tw_loc - 0.1, 3)});

    tl.fromTo("#p2-twist", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.15 }}, {round(tw_loc - 0.08, 3)});
    tl.fromTo("#p2-img-twist", {{ scale: 1.04, y: 10 }}, {{ scale: 1.24, y: -25, duration: {round(cta_loc - tw_loc, 3)}, ease: "power1.in" }}, {tw_loc});
    tl.fromTo("#p2-crimson", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.6 }}, {round(tw_end_loc - 2.4, 3)});
    tl.fromTo("#p2-flash-red", {{ opacity: 0 }}, {{ opacity: 0.72, duration: 0.07 }}, {round(tw_end_loc - 0.65, 3)});
    tl.fromTo("#p2-flash-red", {{ opacity: 0.72 }}, {{ opacity: 0, duration: 0.35, immediateRender: false }}, {round(tw_end_loc - 0.58, 3)});
    tl.fromTo("#p2-twist-card", {{ opacity: 0, scale: 0.9 }}, {{ opacity: 1, scale: 1, duration: 0.22 }}, {round(tw_end_loc - 2.1, 3)});
    tl.fromTo("#p2-twist-card", {{ opacity: 1 }}, {{ opacity: 0, duration: 0.2, immediateRender: false }}, {round(cta_loc - 0.15, 3)});
    tl.fromTo("#p2-twist", {{ opacity: 1 }}, {{ opacity: 0, duration: 0.2, immediateRender: false }}, {round(cta_loc - 0.1, 3)});

    tl.fromTo("#p2-cta", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.25 }}, {cta_loc});
    tl.fromTo("#p2-img-cta", {{ scale: 1.06, y: 55 }}, {{ scale: 1.14, y: 40, duration: {round(p2_dur - cta_loc, 3)}, ease: "none" }}, {cta_loc});
    tl.fromTo("#p2-cta-card", {{ opacity: 0, y: 16 }}, {{ opacity: 1, y: 0, duration: 0.28 }}, {round(cta_loc + 0.18, 3)});
    renderAtmo({split_t});
    window.__timelines["scenes-p2"] = tl;
  </script>
</template>
"""
    with open(os.path.join(proj, "compositions/scenes_part1.html"), "w", encoding="utf-8") as f:
        f.write(part1_html)
    with open(os.path.join(proj, "compositions/scenes_part2.html"), "w", encoding="utf-8") as f:
        f.write(part2_html)

    index_html = f"""<!doctype html>
<html lang="{cfg.get('lang', 'en')}">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body, #root {{ margin: 0; width: 1080px; height: 1920px; overflow: hidden; background: #050608; }}
      #root {{ position: relative; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{total}" data-width="1080" data-height="1920" data-fps="30">
      <div id="scenes-p1" class="clip" data-composition-id="scenes-p1" data-composition-src="compositions/scenes_part1.html" data-start="0" data-duration="{round(split_t + 0.1, 3)}" data-track-index="0" data-track-kind="graphics" data-width="1080" data-height="1920" style="position: absolute; inset: 0; z-index: 1;"></div>
      <div id="scenes-p2" class="clip" data-composition-id="scenes-p2" data-composition-src="compositions/scenes_part2.html" data-start="{split_t}" data-duration="{p2_dur}" data-track-index="0" data-track-kind="graphics" data-width="1080" data-height="1920" style="position: absolute; inset: 0; z-index: 2;"></div>
      <div id="captions" class="clip" data-composition-id="captions" data-composition-src="compositions/captions.html" data-start="0" data-duration="{round(total - 0.3, 3)}" data-track-index="1" data-track-kind="captions" data-width="1080" data-height="1920" style="position: absolute; inset: 0; z-index: 10;"></div>
      <audio id="master-audio" class="clip" data-start="0" data-duration="{total}" data-track-index="2" src="assets/master_audio.wav"></audio>
    </div>
    <script>
      window.__timelines = window.__timelines || {{}};
      const tl = gsap.timeline({{ paused: true }});
      window.__timelines["main"] = tl;
      tl.seek(0);
    </script>
  </body>
</html>
"""
    with open(os.path.join(proj, "index.html"), "w", encoding="utf-8") as f:
        f.write(index_html)


async def run_pipeline(cfg_path: str, out_dir: str):
    with open(cfg_path, encoding="utf-8") as f:
        cfg = SE.enhance_short_config(json.load(f))
    os.makedirs(out_dir, exist_ok=True)
    proj = os.path.join(out_dir, "hf_project")
    if not os.path.exists(os.path.join(proj, "hyperframes.json")):
        subprocess.run(hf_cmd("init", proj, "--skip-skills", "--skill=hyperframes"), check=True)
    os.makedirs(os.path.join(proj, "assets", "scenes"), exist_ok=True)
    os.makedirs(os.path.join(proj, "assets", "fonts"), exist_ok=True)
    custom_scenes_dir = os.path.join(ROOT, "shared_assets", cfg.get("scenes_dir", "science_scenes"))
    for src_dir in (SHARED_SCENES, custom_scenes_dir):
        if os.path.isdir(src_dir):
            for fn in os.listdir(src_dir):
                shutil.copy2(os.path.join(src_dir, fn), os.path.join(proj, "assets", "scenes", fn))
    for fn in os.listdir(SHARED_FONTS):
        shutil.copy2(os.path.join(SHARED_FONTS, fn), os.path.join(proj, "assets", "fonts", fn))

    try:
        _uv_map = UV.fetch_unique_images(
            cfg,
            [b["text"] for b in cfg["beats"]],
            os.path.join(proj, "assets", "scenes"),
            os.path.join(ROOT, "used_visuals.json"),
            orient="portrait",
            niche="science",
            skip_indices={5},
        )
        p1 = list(cfg.get("p1_imgs", ["", "", ""]))
        while len(p1) < 3:
            p1.append(p1[0] if p1 else "host_suraj.jpg")
        p2 = list(cfg.get("p2_imgs", ["", ""]))
        while len(p2) < 2:
            p2.append(p2[0] if p2 else "host_suraj.jpg")
        for _i in range(3):
            if _i in _uv_map:
                p1[_i] = _uv_map[_i]
        for _i in range(2):
            if (_i + 3) in _uv_map:
                p2[_i] = _uv_map[_i + 3]
        cfg["p1_imgs"] = p1
        cfg["p2_imgs"] = p2
    except Exception as _exc:
        print(f"[WARN] unique_visuals skipped: {type(_exc).__name__}: {_exc}")

    total, words, beats = await build_audio(proj, cfg)
    write_composition(proj, cfg, total, words, beats)

    subprocess.run(hf_cmd("check", "--json"), cwd=proj, check=True)
    out_mp4 = os.path.abspath(os.path.join(out_dir, "short.mp4"))
    subprocess.run(hf_cmd("render", "--quality", "delivery", "-o", out_mp4), cwd=proj, check=True)

    meta_md = os.path.join(out_dir, "youtube_upload_pack.md")
    with open(meta_md, "w", encoding="utf-8") as f:
        f.write(
            f"# YouTube Shorts Upload Pack\n\n"
            f"- **Video File:** `{out_mp4}` ({total}s, 1080x1920, 30 fps)\n"
            f"- **Category:** {'Education' if str(cfg.get('category_id', '28')) == '27' else 'Science & Technology'} (`{cfg.get('category_id', '28')}`)\n"
            f"- **Language:** `{cfg.get('lang', 'en')}`\n"
            f"- **Title:** {cfg.get('yt_title', cfg['hook_pill'])}\n"
            f"- **Tags:** {', '.join(cfg.get('yt_tags', []))}\n"
            f"- **Description:**\n{cfg.get('yt_description', '')}\n\n"
            f"- **Pinned Comment CTA:** {cfg.get('cta_kicker', '')} — {cfg.get('cta_main', '')}\n"
            f"- **Feb 2027 YouTube Studio Disclosure:** Set **Altered or synthetic content** -> **Yes** if photorealistic AI visuals are included.\n"
        )
    print(f"RENDER_DONE={out_mp4}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--out-dir", required=True)
    args = ap.parse_args()
    asyncio.run(run_pipeline(args.config, args.out_dir))
