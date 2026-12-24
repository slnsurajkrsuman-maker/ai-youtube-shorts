"""Fast 1080p Documentary Generator for UnsolvedScience_Suraj (8-10 min English Long Videos).

Reads a multi-chapter JSON config (beats grouped by chapter with visual plate + telemetry HUD),
synthesizes expressive English narration via edge-tts with WordBoundary alignment,
quantizes every sub-beat segment to exact 30 fps frame boundaries (zero drift over 10 minutes),
renders dynamic 1920x1080 motion + documentary HUD plates + word-synced .ass subtitles via FFmpeg,
generates a 1280x720 high-CTR thumbnail.jpg, mixes -14 LUFS dark-science audio,
and outputs long_video.mp4 + youtube_upload_pack.md into --out-dir.
"""
from concurrent.futures import ThreadPoolExecutor
import argparse
import asyncio
import hashlib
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
SK_SCRIPTS = (
    SHARED_DIR
    if os.path.exists(os.path.join(SHARED_DIR, "hk_audio.py"))
    else os.path.join(ROOT, ".agents", "skills", "desi-horror-reel-generator", "scripts")
)
SCI_SCENES = os.path.join(ROOT, "shared_assets", "science_scenes")
FALLBACK_SCENES = os.path.join(ROOT, "shared_assets", "scenes")
SHARED_FONTS = os.path.join(ROOT, "shared_assets", "fonts")

sys.path.insert(0, SK_SCRIPTS)
import hk_audio as A
import gemini_tts as GTTS
import unique_visuals as UV

DEFAULT_VOICE = "en-US-AndrewMultilingualNeural"
FPS = 30
SR = A.SR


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


def place(buf: np.ndarray, sfx: np.ndarray, t_sec: float, gain: float = 1.0):
    idx = int(t_sec * SR)
    end = min(len(buf), idx + len(sfx))
    if end > idx:
        buf[idx:end] += sfx[: end - idx] * gain


def esc_dt(text: str) -> str:
    """Escape text safely for FFmpeg drawtext filter strings (used with expansion=none)."""
    s = text.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\u2019")
    return s


def esc_ass(text: str) -> str:
    return text.replace("{", "(").replace("}", ")").replace("\n", " ")


async def synth_subbeat(proj: str, idx: int, b: dict, voice: str):
    wav_path = os.path.join(proj, f"assets/vo_parts/seg_{idx:02d}.wav")
    padded_wav = os.path.join(proj, f"assets/vo_parts/seg_{idx:02d}_pad.wav")
    gain = float(b.get("gain", 1.0))
    rate = b.get("rate", "+0%")
    pitch = b.get("pitch", "+0Hz")
    pause_after = float(b.get("pause_after", 0.25))

    cache_dir = os.path.join(proj, "assets/vo_cache")
    os.makedirs(cache_dir, exist_ok=True)
    sig = hashlib.sha1(f"{voice}|{rate}|{pitch}|{gain}|{pause_after}|{b['text']}".encode("utf-8")).hexdigest()[:16]
    cache_wav = os.path.join(cache_dir, f"{sig}.wav")
    cache_meta = os.path.join(cache_dir, f"{sig}.json")
    if os.path.exists(cache_wav) and os.path.exists(cache_meta):
        with open(cache_meta, encoding="utf-8") as f:
            meta = json.load(f)
        shutil.copy2(cache_wav, padded_wav)
        return padded_wav, meta["words"], meta["n_frames"], meta["exact_dur"]

    words, raw_dur = await A.synth_natural_vo(
        b["text"],
        voice,
        wav_path,
        os.path.join(proj, "assets/vo_parts"),
        f"seg_{idx:02d}",
        rate=rate,
        pitch=pitch,
        gain=gain,
    )
    # Quantize exact segment duration to whole 30fps frames to guarantee 0.000s A/V drift across 9+ min
    n_frames = max(60, int(math.ceil((raw_dur + pause_after) * FPS)))
    exact_dur = n_frames / float(FPS)
    exact_gap = max(0.02, exact_dur - raw_dur)

    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-i", wav_path,
            "-af", f"apad=pad_dur={exact_gap:.6f}", "-t", f"{exact_dur:.6f}",
            "-ac", "1", "-ar", str(SR), padded_wav,
        ],
        check=True,
    )
    shutil.copy2(padded_wav, cache_wav)
    with open(cache_meta, "w", encoding="utf-8") as f:
        json.dump({"words": words, "n_frames": n_frames, "exact_dur": exact_dur}, f)
    return padded_wav, words, n_frames, exact_dur


async def build_audio_and_timeline(proj: str, cfg: dict):
    os.makedirs(os.path.join(proj, "assets/vo_parts"), exist_ok=True)
    voice = cfg.get("voice", DEFAULT_VOICE)
    segments = cfg["segments"]

    concat_files = []
    timeline = []
    cursor = 0.0

    gemini_map: dict[int, tuple[str, list[dict], int, float]] = {}
    if GTTS._get_api_keys():
        vo_parts = os.path.join(proj, "assets/vo_parts")
        os.makedirs(vo_parts, exist_ok=True)
        for c_start in range(0, len(segments), 6):
            chunk = segments[c_start : c_start + 6]
            c_raw = [os.path.join(vo_parts, f"gem_{c_start + j:02d}.wav") for j in range(len(chunk))]
            g_res = GTTS.synth_batch_gemini(
                [s["text"] for s in chunk],
                c_raw, vo_parts,
                voice_name=os.environ.get("GEMINI_TTS_VOICE", GTTS.DEFAULT_GEMINI_VOICE),
                gain=1.0,
                batch_tag=f"long_{cfg.get('id', 'ep')}_c{c_start}",
            )
            if not g_res:
                break
            for j, (seg_cfg, raw_wav, (words, raw_dur)) in enumerate(zip(chunk, c_raw, g_res)):
                gi = c_start + j
                pause_after = float(seg_cfg.get("pause_after", 0.25))
                n_frames = max(60, int(math.ceil((raw_dur + pause_after) * FPS)))
                exact_dur = n_frames / float(FPS)
                exact_gap = max(0.02, exact_dur - raw_dur)
                pad_wav = os.path.join(vo_parts, f"seg_{gi:02d}_pad.wav")
                subprocess.run(
                    ["ffmpeg", "-y", "-v", "error", "-i", raw_wav, "-af", f"apad=pad_dur={exact_gap:.6f}", "-t", f"{exact_dur:.6f}", "-ac", "1", "-ar", str(SR), pad_wav],
                    check=True,
                )
                gemini_map[gi] = (pad_wav, words, n_frames, exact_dur)

    for idx, b in enumerate(segments):
        if idx in gemini_map:
            pad_wav, words, n_frames, exact_dur = gemini_map[idx]
        else:
            pad_wav, words, n_frames, exact_dur = await synth_subbeat(proj, idx, b, voice)
        concat_files.append(pad_wav)
        local_words = []
        for w in words:
            local_words.append({
                "text": w["text"],
                "start": round(w["start"], 3),
                "end": round(w["end"], 3),
            })
        timeline.append({
            "idx": idx,
            "cfg": b,
            "start": round(cursor, 4),
            "end": round(cursor + exact_dur, 4),
            "dur": exact_dur,
            "n_frames": n_frames,
            "words": local_words,
        })
        cursor += exact_dur

    list_txt = os.path.join(proj, "assets/vo_parts/concat_vo.txt")
    with open(list_txt, "w", encoding="utf-8") as f:
        for p in concat_files:
            f.write(f"file '{os.path.abspath(p)}'\n")

    vo_wav = os.path.join(proj, "assets/voiceover.wav")
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", list_txt, vo_wav],
        check=True,
    )

    total = ff_dur(vo_wav)
    n = int(round(total * SR))
    vo_raw = A.load_audio(vo_wav, SR)
    vo = np.zeros(n, np.float32)
    vo[: min(n, len(vo_raw))] = vo_raw[: min(n, len(vo_raw))]
    vo = A.norm(vo, 0.90)

    bed = A.science_bed(total + 1.0, seed=cfg.get("seed", 301), sr=SR)[:n] * 0.095
    fi = min(n, int(1.2 * SR))
    fo = min(n, int(2.0 * SR))
    bed[:fi] *= np.linspace(0, 1, fi)
    bed[n - fo :] *= np.linspace(1, 0, fo)

    sfx = np.zeros(n, np.float32)
    for seg in timeline:
        st = seg["start"]
        b = seg["cfg"]
        if seg["idx"] == 0:
            place(sfx, A.sfx_sub_drop(SR), 0.10, 0.28)
        elif b.get("chapter_open"):
            place(sfx, A.sfx_whoosh(SR, 0.65), max(0.0, st - 0.12), 0.15)
            place(sfx, A.sfx_scan_pulse(SR), st + 0.08, 0.16)
        elif b.get("sfx") == "riser":
            place(sfx, A.sfx_riser(SR, 1.8), st, 0.16)
        elif b.get("sfx") == "sub":
            place(sfx, A.sfx_sub_drop(SR), st, 0.24)
        else:
            place(sfx, A.sfx_scan_pulse(SR), st + 0.05, 0.09)

    hop = int(0.02 * SR)
    n_hops = n // hop
    if n_hops > 0:
        vo_env = np.abs(vo[: n_hops * hop].reshape(-1, hop)).max(axis=1)
        vo_env = np.repeat(vo_env, hop)
        if len(vo_env) < n:
            vo_env = np.pad(vo_env, (0, n - len(vo_env)))
    else:
        vo_env = np.zeros(n, np.float32)
    duck = 1.0 - 0.42 * np.clip(vo_env * 2.5, 0.0, 1.0)

    mix = np.clip(vo + (bed + sfx) * duck, -0.98, 0.98)
    raw_mix = os.path.join(proj, "assets/master_raw.wav")
    master_wav = os.path.join(proj, "assets/master_audio.wav")
    A.save_wav(raw_mix, mix, SR)
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-i", raw_mix,
            "-af", "loudnorm=I=-14:TP=-1.5:LRA=9",
            "-ar", "48000", "-ac", "2", master_wav,
        ],
        check=True,
    )
    os.remove(raw_mix)

    with open(os.path.join(proj, "assets/timeline.json"), "w", encoding="utf-8") as f:
        json.dump(timeline, f, indent=2)
    return total, timeline, master_wav


def ass_time(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60.0
    return f"{h}:{m:02d}:{s:05.2f}"


def write_segment_ass(ass_path: str, words: list, dur: float, danger: set, clue: set, cta: set):
    groups = []
    cur = []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        char_len = sum(len(x["text"]) + 1 for x in cur)
        if nxt is None or (nxt["start"] - w["end"]) > 0.28 or len(cur) >= 7 or char_len >= 42:
            groups.append(cur)
            cur = []

    lines = [
        "[Script Info]",
        "ScriptType: v4.00+",
        "PlayResX: 1920",
        "PlayResY: 1080",
        "WrapStyle: 0",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        # Clean pill box (BorderStyle=4), dark navy backing, white crisp text, MarginV=56
        "Style: Default,FreeSans,46,&H00FFFFFF,&H00EED322,&H00080C14,&H48060A12,1,0,0,0,100,100,0.4,0,4,14,0,2,120,120,54,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]

    for gi, grp in enumerate(groups):
        g_start = max(0.0, grp[0]["start"] - 0.05)
        g_end = min(dur - 0.02, grp[-1]["end"] + 0.16)
        if gi + 1 < len(groups):
            next_s = max(0.0, groups[gi + 1][0]["start"] - 0.05)
            g_end = min(g_end, max(g_start + 0.15, next_s - 0.02))

        for wi, active_w in enumerate(grp):
            w_start = max(g_start, active_w["start"])
            w_end = grp[wi + 1]["start"] if wi + 1 < len(grp) else g_end
            w_end = min(g_end, max(w_start + 0.06, w_end))
            parts = []
            for kj, w in enumerate(grp):
                tok = esc_ass(w["text"])
                norm_tok = re.sub(r"[^\w%]", "", w["text"].lower())
                if kj == wi:
                    # ASS uses &HBBGGRR&
                    if norm_tok in danger:
                        col = "&H4444EF&"  # Red #EF4444
                    elif norm_tok in cta:
                        col = "&HEED322&"  # Cyan #22D3EE
                    elif norm_tok in clue:
                        col = "&H0B9EF5&"  # Amber #F59E0B
                    else:
                        col = "&HEED322&"  # Cyan active spotlight
                    parts.append(f"{{\\c{col}\\b1}}{tok}{{\\c&H00D4DCE8&}}")
                elif kj < wi:
                    parts.append(f"{{\\c&H00F8FAFC&}}{tok}")
                else:
                    parts.append(f"{{\\c&H0094A3B8&}}{tok}")
            lines.append(f"Dialogue: 0,{ass_time(w_start)},{ass_time(w_end)},Default,,0,0,0,,{' '.join(parts)}")

    with open(ass_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def bake_plate(proj: str, img: str, grade: str) -> str:
    """Pre-scale, color-grade, and vignette 2240x1260 base plate once per (img, grade)."""
    os.makedirs(os.path.join(proj, "assets/plates"), exist_ok=True)
    plate_rel = f"assets/plates/{grade}_{img}"
    plate_abs = os.path.join(proj, plate_rel)
    if os.path.exists(plate_abs) and os.path.getsize(plate_abs) > 20_000:
        return plate_rel

    if grade == "amber":
        grade_f = "eq=contrast=1.08:saturation=1.12:brightness=-0.02,colorbalance=rm=0.05:bm=-0.04"
    elif grade == "crimson":
        grade_f = "eq=contrast=1.10:saturation=1.10:brightness=-0.03,colorbalance=rs=0.06:gs=-0.03:bs=-0.03"
    elif grade == "violet":
        grade_f = "eq=contrast=1.07:saturation=1.14:brightness=-0.02,colorbalance=bs=0.05:rs=0.02"
    else:
        grade_f = "eq=contrast=1.06:saturation=1.08:brightness=-0.02,colorbalance=bm=0.04:gm=0.02"

    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-i", f"assets/scenes/{img}",
            "-vf", f"scale=2240:1260:flags=bicubic,setsar=1,{grade_f},vignette=PI/4.5",
            "-frames:v", "1", "-q:v", "2", plate_rel,
        ],
        cwd=proj,
        check=True,
    )
    return plate_rel


def render_segment(proj: str, seg: dict, total_segs: int, danger: set, clue: set, cta: set):
    idx = seg["idx"]
    b = seg["cfg"]
    dur = seg["dur"]
    n_frames = seg["n_frames"]
    out_seg_rel = f"assets/segs/seg_{idx:02d}.mp4"
    out_seg = os.path.join(proj, out_seg_rel)
    if os.path.exists(out_seg) and os.path.getsize(out_seg) > 50_000:
        try:
            probe_dur = ff_dur(out_seg)
            if abs(probe_dur - dur) < 0.15:
                return out_seg
        except Exception:
            pass

    ass_rel = f"assets/seg_{idx:02d}.ass"
    write_segment_ass(os.path.join(proj, ass_rel), seg["words"], dur, danger, clue, cta)

    plate_rel = f"assets/plates/{b.get('grade', 'cyan')}_{b['img']}"

    # Pick smooth motion pattern from 4 sinusoidal/diagonal crop paths over 2240x1260 pre-baked plate
    m_mode = idx % 4
    D = f"{dur:.6f}"
    if m_mode == 0:
        crop = f"crop=1920:1080:'(iw-1920)*(0.12+0.76*(t/{D}))':'(ih-1080)*(0.45+0.12*sin(t*0.42))'"
    elif m_mode == 1:
        crop = f"crop=1920:1080:'(iw-1920)*(0.88-0.76*(t/{D}))':'(ih-1080)*(0.55-0.12*sin(t*0.38))'"
    elif m_mode == 2:
        crop = f"crop=1920:1080:'(iw-1920)*(0.20+0.60*(t/{D}))':'(ih-1080)*(0.82-0.64*(t/{D}))'"
    else:
        crop = f"crop=1920:1080:'(iw-1920)*(0.50+0.38*sin(t*0.35))':'(ih-1080)*(0.22+0.56*(t/{D}))'"

    top_left = esc_dt(b.get("chapter_tag", "UNSOLVED SCIENCE"))
    top_right = esc_dt(b.get("stat_pill", "DOCUMENTARY BRIEF"))
    bar_w = max(24, int(1920 * (idx + 1) / float(total_segs)))

    filters = [
        "format=yuv420p",
        crop,
        *(["fade=t=in:st=0:d=0.40"] if b.get("chapter_open") else []),
        *(["fade=t=out:st={:.3f}:d=0.60".format(max(0.2, dur - 0.6))] if idx == total_segs - 1 else []),
        # Top-left Chapter HUD pill (beside 56x56 channel logo badge)
        "drawbox=x=104:y=32:w=680:h=52:color=0x060b14@0.84:t=fill",
        "drawbox=x=104:y=32:w=6:h=52:color=0x22d3ee@0.95:t=fill",
        f"drawtext=fontfile=assets/fonts/FreeSansBold.ttf:expansion=none:text='{top_left}':x=122:y=46:fontsize=24:fontcolor=0xF1F5F9",
        # Top-right Metric HUD pill (right-aligned text)
        "drawbox=x=1226:y=32:w=650:h=52:color=0x060b14@0.82:t=fill",
        "drawbox=x=1869:y=32:w=7:h=52:color=0xf59e0b@0.95:t=fill",
        f"drawtext=fontfile=assets/fonts/FreeSansBold.ttf:expansion=none:text='{top_right}':x=1852-text_w:y=46:fontsize=22:fontcolor=0xFDE68A",
        # Telemetry REC indicator dot (live pulse)
        "drawbox=x=44:y=100:w=10:h=10:color=0x22d3ee@0.9:t=fill:enable='lt(mod(t,1.4),0.7)'",
        # Bottom episode progress bar
        "drawbox=x=0:y=1072:w=1920:h=8:color=0x0f172a@0.85:t=fill",
        f"drawbox=x=0:y=1072:w={bar_w}:h=8:color=0x22d3ee@0.92:t=fill",
    ]

    if b.get("chapter_open"):
        kicker = esc_dt(b.get("chapter_kicker", b.get("chapter_tag", "CHAPTER")))
        headline = esc_dt(b.get("chapter_headline", ""))
        filters.extend([
            "drawbox=x=260:y=130:w=1400:h=136:color=0x050811@0.86:t=fill:enable='between(t,0.12,3.4)'",
            "drawbox=x=260:y=130:w=1400:h=4:color=0x22d3ee@0.95:t=fill:enable='between(t,0.12,3.4)'",
            f"drawtext=fontfile=assets/fonts/FreeSansBold.ttf:expansion=none:text='{kicker}':x=(w-text_w)/2:y=152:fontsize=24:fontcolor=0x22D3EE:enable='between(t,0.12,3.4)'",
            f"drawtext=fontfile=assets/fonts/FreeSansBold.ttf:expansion=none:text='{headline}':x=(w-text_w)/2:y=194:fontsize=44:fontcolor=0xFFFFFF:enable='between(t,0.12,3.4)'",
        ])

    filters.append(f"ass={ass_rel}:fontsdir=assets/fonts")
    vf_body = ",".join(filters)
    host_badge = "assets/host_badge.jpg"
    has_badge = os.path.exists(os.path.join(proj, host_badge))

    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.6f}", "-i", plate_rel,
    ]
    if has_badge:
        cmd.extend(["-i", host_badge, "-filter_complex", f"[0:v]{vf_body}[base];[base][1:v]overlay=x=40:y=30[outv]", "-map", "[outv]"])
    else:
        cmd.extend(["-vf", vf_body])

    cmd.extend([
        "-frames:v", str(n_frames),
        "-threads", "2", "-c:v", "libx264", "-preset", "fast", "-crf", "20",
        "-pix_fmt", "yuv420p", "-r", str(FPS),
        out_seg_rel,
    ])
    subprocess.run(cmd, cwd=proj, check=True)
    return out_seg


def make_thumbnail(proj: str, cfg: dict, out_path: str):
    tpl = int(cfg.get("template_id", 0)) % 4
    thumb_img = cfg.get("thumbnail_img", cfg["segments"][0]["img"])
    kicker = esc_dt(cfg.get("thumb_kicker", "SCIENCE EXPLAINED"))
    line1 = esc_dt(cfg.get("thumb_line1", "7 HABITS"))
    line2 = esc_dt(cfg.get("thumb_line2", "SLOWLY HARMING YOU"))
    accent = {0: "0x22d3ee", 1: "0x38bdf8", 2: "0xf59e0b", 3: "0xef4444"}[tpl]

    if tpl == 1:
        vf_list = [
            "scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,setsar=1",
            "eq=contrast=1.15:saturation=1.20:brightness=-0.04",
            "drawbox=x=0:y=0:w=560:h=720:color=0x040812@0.84:t=fill",
            f"drawbox=x=556:y=0:w=8:h=720:color={accent}@0.95:t=fill",
            f"drawbox=x=40:y=56:w=460:h=52:color={accent}@0.95:t=fill",
            f"drawtext=fontfile=assets/fonts/FreeSansBold.ttf:expansion=none:text='{kicker}':x=60:y=70:fontsize=24:fontcolor=0x040812",
            f"drawtext=fontfile=assets/fonts/FreeSansBold.ttf:expansion=none:text='{line1}':x=40:y=220:fontsize=54:fontcolor=0xF5B700:shadowcolor=0x000000:shadowx=3:shadowy=3",
            f"drawtext=fontfile=assets/fonts/FreeSansBold.ttf:expansion=none:text='{line2}':x=40:y=310:fontsize=46:fontcolor=0xFFFFFF:shadowcolor=0x000000:shadowx=3:shadowy=3",
        ]
    elif tpl == 2:
        vf_list = [
            "scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,setsar=1",
            "eq=contrast=1.14:saturation=1.18:brightness=-0.05",
            "vignette=PI/3",
            "drawbox=x=40:y=460:w=1200:h=220:color=0x070b14@0.88:t=fill",
            f"drawbox=x=40:y=460:w=1200:h=6:color={accent}@0.95:t=fill",
            f"drawtext=fontfile=assets/fonts/FreeSansBold.ttf:expansion=none:text='{kicker}':x=72:y=486:fontsize=26:fontcolor=0xFDE68A",
            f"drawtext=fontfile=assets/fonts/FreeSansBold.ttf:expansion=none:text='{line1}':x=72:y=530:fontsize=66:fontcolor=0xFFFFFF:shadowcolor=0x000000:shadowx=3:shadowy=3",
            f"drawtext=fontfile=assets/fonts/FreeSansBold.ttf:expansion=none:text='{line2}':x=72:y=612:fontsize=50:fontcolor=0xF5B700:shadowcolor=0x000000:shadowx=3:shadowy=3",
        ]
    elif tpl == 3:
        vf_list = [
            "scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,setsar=1",
            "eq=contrast=1.16:saturation=1.18:brightness=-0.06",
            "drawbox=x=0:y=0:w=1280:h=130:color=0x04070f@0.82:t=fill",
            "drawbox=x=0:y=515:w=1280:h=205:color=0x04070f@0.86:t=fill",
            f"drawbox=x=0:y=126:w=1280:h=6:color={accent}@0.95:t=fill",
            f"drawtext=fontfile=assets/fonts/FreeSansBold.ttf:expansion=none:text='{kicker}':x=52:y=48:fontsize=28:fontcolor=0xFDE68A",
            f"drawtext=fontfile=assets/fonts/FreeSansBold.ttf:expansion=none:text='{line1}':x=52:y=535:fontsize=70:fontcolor=0xF5B700:shadowcolor=0x000000:shadowx=3:shadowy=3",
            f"drawtext=fontfile=assets/fonts/FreeSansBold.ttf:expansion=none:text='{line2}':x=52:y=620:fontsize=54:fontcolor=0xFFFFFF:shadowcolor=0x000000:shadowx=3:shadowy=3",
        ]
    else:
        vf_list = [
            "scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,setsar=1",
            "eq=contrast=1.12:saturation=1.16:brightness=-0.04",
            "vignette=PI/4",
            "drawbox=x=0:y=505:w=1280:h=215:color=0x04070f@0.82:t=fill",
            f"drawbox=x=0:y=505:w=1280:h=4:color={accent}@0.88:t=fill",
            "drawbox=x=52:y=48:w=420:h=48:color=0xdc2626@0.95:t=fill",
            f"drawtext=fontfile=assets/fonts/FreeSansBold.ttf:expansion=none:text='{kicker}':x=74:y=60:fontsize=26:fontcolor=0xFFFFFF",
            f"drawtext=fontfile=assets/fonts/FreeSansBold.ttf:expansion=none:text='{line1}':x=52:y=520:fontsize=74:fontcolor=0x22D3EE:shadowcolor=0x000000:shadowx=3:shadowy=3",
            f"drawtext=fontfile=assets/fonts/FreeSansBold.ttf:expansion=none:text='{line2}':x=52:y=612:fontsize=62:fontcolor=0xFFFFFF:shadowcolor=0x000000:shadowx=3:shadowy=3",
        ]
    vf = ",".join(vf_list)
    logo_rel = f"assets/scenes/{cfg.get('logo_img', 'channel_logo.jpg')}"
    has_logo = os.path.exists(os.path.join(proj, logo_rel))
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", f"assets/scenes/{thumb_img}"]
    if has_logo:
        cmd.extend([
            "-i", logo_rel,
            "-filter_complex",
            f"[0:v]{vf}[base];[1:v]scale=132:132:force_original_aspect_ratio=increase,crop=132:132,pad=140:140:4:4:color={accent}[logo];[base][logo]overlay=x=1096:y=36[outv]",
            "-map", "[outv]",
        ])
    else:
        cmd.extend(["-vf", vf])
    cmd.extend(["-frames:v", "1", "-q:v", "2", out_path])
    subprocess.run(cmd, cwd=proj, check=True)


async def run_pipeline(cfg_path: str, out_dir: str, tts_only: bool = False, render_only: bool = False):
    with open(cfg_path, encoding="utf-8") as f:
        cfg = SE.enhance_long_config(json.load(f))

    out_dir = os.path.abspath(out_dir)
    os.makedirs(out_dir, exist_ok=True)
    proj = os.path.join(out_dir, "doc_build")
    os.makedirs(os.path.join(proj, "assets/scenes"), exist_ok=True)
    os.makedirs(os.path.join(proj, "assets/fonts"), exist_ok=True)
    os.makedirs(os.path.join(proj, "assets/segs"), exist_ok=True)

    custom_scenes = os.path.join(ROOT, "shared_assets", cfg.get("scenes_dir", "science_scenes"))
    for src_dir in (FALLBACK_SCENES, custom_scenes):
        if os.path.isdir(src_dir):
            for fn in os.listdir(src_dir):
                shutil.copy2(os.path.join(src_dir, fn), os.path.join(proj, "assets/scenes", fn))
    if os.path.isdir(SHARED_FONTS):
        for fn in os.listdir(SHARED_FONTS):
            shutil.copy2(os.path.join(SHARED_FONTS, fn), os.path.join(proj, "assets/fonts", fn))

    if not render_only:
        try:
            _uv_map = UV.fetch_unique_images(
                cfg,
                [s.get("text", "") for s in cfg.get("segments", [])],
                os.path.join(proj, "assets/scenes"),
                os.path.join(ROOT, "used_visuals.json"),
                orient="landscape",
                niche="science",
            )
            for _si, _fname in _uv_map.items():
                if 0 <= _si < len(cfg["segments"]):
                    cfg["segments"][_si]["img"] = _fname
        except Exception as _exc:
            print(f"[WARN] unique_visuals (long) skipped: {type(_exc).__name__}: {_exc}")

        timeline_json = os.path.join(proj, "assets/timeline.json")
    master_wav = os.path.join(proj, "assets/master_audio.wav")
    if render_only:
        with open(timeline_json, encoding="utf-8") as f:
            timeline = json.load(f)
        total = ff_dur(master_wav)
        print(f"1/4 Loaded pre-synthesized audio: {total:.2f}s ({total/60.0:.2f} min) across {len(timeline)} segments")
    else:
        print("1/4 Synthesizing English documentary voiceover & mastering -14 LUFS audio...")
        total, timeline, master_wav = await build_audio_and_timeline(proj, cfg)
        print(f"    Audio mastered: {total:.2f}s ({total/60.0:.2f} min) across {len(timeline)} segments")
        if tts_only:
            print(f"TTS_ONLY_DONE={master_wav}")
            return

    danger = {w.lower() for w in cfg.get("danger_words", [])}
    clue = {w.lower() for w in cfg.get("clue_words", [])}
    cta = {"comment", "subscribe", "watch", "below", "number"}
    cta.update(w.lower() for w in cfg.get("cta_words", []))

    print("2/4 Baking 2240x1260 plates & rendering 1080p documentary segments...")
    logo_name = cfg.get("logo_img", "channel_logo.jpg")
    host_src = os.path.join(proj, "assets/scenes", logo_name)
    if not os.path.exists(host_src):
        host_src = os.path.join(proj, "assets/scenes", cfg.get("host_img", "host_suraj.jpg"))
    host_badge_abs = os.path.join(proj, "assets/host_badge.jpg")
    if os.path.exists(host_src):
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error", "-i", host_src,
                "-vf", "scale=56:56:force_original_aspect_ratio=increase,crop=56:56:(iw-56)/2:(ih-56)/2,drawbox=x=0:y=0:w=56:h=56:color=0x22d3ee@0.92:t=2",
                "-frames:v", "1", "-q:v", "2", host_badge_abs,
            ],
            check=True,
        )
    unique_plates = {(seg["cfg"]["img"], seg["cfg"].get("grade", "cyan")) for seg in timeline}
    for img, grade in sorted(unique_plates):
        bake_plate(proj, img, grade)

    workers = min(3, max(1, os.cpu_count() or 2))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = [pool.submit(render_segment, proj, seg, len(timeline), danger, clue, cta) for seg in timeline]
        seg_paths = []
        for idx, fut in enumerate(futs):
            seg_paths.append(fut.result())
            if (idx + 1) % 6 == 0 or idx + 1 == len(timeline):
                print(f"    Rendered segment {idx + 1}/{len(timeline)}")

    print("3/4 Concatenating video streams & muxing -14 LUFS master audio...")
    vid_list = os.path.join(proj, "assets/segs/concat_vid.txt")
    with open(vid_list, "w", encoding="utf-8") as f:
        for p in seg_paths:
            f.write(f"file '{os.path.abspath(p)}'\n")

    merged_vid = os.path.join(proj, "assets/merged_video.mp4")
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", vid_list, "-c", "copy", merged_vid],
        check=True,
    )

    out_mp4 = os.path.abspath(os.path.join(out_dir, "long_video.mp4"))
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-i", merged_vid, "-i", master_wav,
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-movflags", "+faststart", "-shortest", out_mp4,
        ],
        check=True,
    )

    thumb_path = os.path.abspath(os.path.join(out_dir, "thumbnail.jpg"))
    make_thumbnail(proj, cfg, thumb_path)

    print("4/4 Writing YouTube metadata & chapters pack...")
    chapters = ["00:00 Intro — The Hidden Pattern"]
    seen_ch = set()
    for seg in timeline:
        b = seg["cfg"]
        if b.get("chapter_open") and b.get("chapter_headline"):
            t_sec = int(round(seg["start"]))
            mm, ss = divmod(t_sec, 60)
            label = f"{mm:02d}:{ss:02d} {b['chapter_headline']}"
            if label not in seen_ch:
                seen_ch.add(label)
                chapters.append(label)

    final_dur = ff_dur(out_mp4)
    chapters_str = "\n".join(chapters)
    resolved_desc = cfg["yt_description"].replace("{CHAPTERS}", chapters_str)
    if "{CHAPTERS}" not in cfg["yt_description"]:
        resolved_desc = cfg["yt_description"].rstrip() + "\n\nTIMESTAMPS / CHAPTERS:\n" + chapters_str

    meta_json = os.path.abspath(os.path.join(out_dir, "resolved_metadata.json"))
    with open(meta_json, "w", encoding="utf-8") as f:
        json.dump(
            {
                "title": cfg["yt_title"],
                "description": resolved_desc,
                "tags": cfg.get("yt_tags", []),
                "category_id": str(cfg.get("category_id", "28")),
                "lang": cfg.get("lang", "en"),
                "duration_sec": round(final_dur, 2),
                "chapters": chapters,
                "thumbnail_path": thumb_path,
                "video_path": out_mp4,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    meta_md = os.path.abspath(os.path.join(out_dir, "youtube_upload_pack.md"))
    with open(meta_md, "w", encoding="utf-8") as f:
        f.write(
            f"# YouTube Long-Form Upload Pack\n\n"
            f"- **Video File:** `{out_mp4}` ({final_dur:.1f}s / {final_dur/60.0:.2f} min, 1920x1080, 30 fps)\n"
            f"- **Thumbnail File:** `{thumb_path}` (1280x720)\n"
            f"- **Category:** {'Education' if str(cfg.get('category_id', '28')) == '27' else 'Science & Technology'} (`{cfg.get('category_id', '28')}`)\n"
            f"- **Language:** `{cfg.get('lang', 'en')}`\n"
            f"- **Title:** {cfg['yt_title']}\n"
            f"- **Tags:** {', '.join(cfg.get('yt_tags', []))}\n\n"
            f"## Chapters\n{chapters_str}\n\n"
            f"## Description\n{resolved_desc}\n\n"
            f"- **Feb 2027 YouTube Studio Disclosure:** Set **Altered or synthetic content** -> **Yes** (AI-rendered scientific illustrations).\n"
        )
    print(f"RENDER_LONG_DONE={out_mp4}")
    print(f"THUMBNAIL_DONE={thumb_path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--tts-only", action="store_true")
    ap.add_argument("--render-only", action="store_true")
    args = ap.parse_args()
    asyncio.run(run_pipeline(args.config, args.out_dir, tts_only=args.tts_only, render_only=args.render_only))
