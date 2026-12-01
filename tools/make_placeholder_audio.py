# -*- coding: utf-8 -*-
"""PoC用プレースホルダ音声を作る。

本物の声ではない。台本JSONの lines_timed に合わせて、
「母音らしい響きのトーン」を文の区間にだけ鳴らす WAV を合成し、mp3 にする。

ねらい: Keshin2D の口パク解析（LPCでフォルマントF1/F2→母音あいうえお推定）が
実際に反応する音にすること。母音ごとに F1/F2 を変えた倍音の束を、
0.16秒ごとに あ→い→う→え→お と切り替えて並べる。
文と文の間は無音（口が閉じる）。

使い方: python3 tools/make_placeholder_audio.py
出力:   audio/2026-12-01-ja.mp3（長さは台本の seconds と一致）
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
EP = ROOT / "episodes" / "2026-12-01-ja.json"
OUT_WAV = ROOT / "audio" / "_placeholder.wav"
OUT_MP3 = ROOT / "audio" / "2026-12-01-ja.mp3"

SR = 22050
F0 = 190.0  # 基本周波数（やや高めの声のつもり）
# 母音のフォルマント F1/F2（lipsync.js の BASE × scale 1.15 に合わせた値）
VOWELS = {
    "a": (897, 1437), "i": (334, 2645), "u": (380, 1552),
    "e": (552, 2185), "o": (552, 978),
}
ORDER = ["a", "i", "u", "e", "o"]
MORA = 0.16  # 母音を切り替える間隔（秒）


def vowel_tone(vowel: str, dur: float, phase0: float) -> tuple[np.ndarray, float]:
    f1, f2 = VOWELS[vowel]
    t = np.arange(int(SR * dur)) / SR
    harm = np.arange(1, 30)
    freqs = harm * F0
    amp = np.exp(-((freqs - f1) / 260.0) ** 2) + 0.75 * np.exp(-((freqs - f2) / 420.0) ** 2)
    amp *= 1.0 / harm ** 0.7
    # 位相は連続させる（クリック音防止）
    ph = phase0 + 2 * np.pi * np.outer(t, freqs)
    y = np.sin(ph) @ amp
    y /= (np.max(np.abs(y)) + 1e-9)
    env = np.ones_like(y)
    a = int(SR * 0.02)
    env[:a] = np.linspace(0, 1, a)
    env[-a:] = np.linspace(1, 0, a)
    return y * env * 0.5, phase0 + 2 * np.pi * F0 * dur


def main() -> None:
    ep = json.loads(EP.read_text(encoding="utf-8"))
    total = float(ep["seconds"])
    buf = np.zeros(int(SR * total), dtype=np.float64)
    phase = 0.0
    for li, line in enumerate(ep["lines_timed"]):
        t = float(line["start"])
        vi = li % len(ORDER)
        while t < float(line["end"]) - 0.02:
            seg, phase = vowel_tone(ORDER[vi % len(ORDER)], MORA, phase)
            s0 = int(t * SR)
            s1 = min(s0 + len(seg), len(buf))
            buf[s0:s1] += seg[: s1 - s0]
            t += MORA
            vi += 1
    pcm = (np.clip(buf, -1, 1) * 32767).astype(np.int16)
    import wave
    with wave.open(str(OUT_WAV), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(OUT_WAV),
                    "-codec:a", "libmp3lame", "-q:a", "4", str(OUT_MP3)], check=True)
    OUT_WAV.unlink()
    print(f"wrote {OUT_MP3} ({total:.2f}s, placeholder vowel tones)")


if __name__ == "__main__":
    sys.exit(main())
