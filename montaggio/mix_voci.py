#!/usr/bin/env python3
"""Aggiunge le voci registrate al montaggio.

Uso:  python3 montaggio/mix_voci.py   (dopo build.py; richiede ffmpeg)
Input:  montaggio/cane_tapis_roulant.mp4, montaggio/voci/originali/*.m4a
Output: montaggio/cane_tapis_roulant_voce.mp4
"""
import importlib.util
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
VID = os.path.join(HERE, "cane_tapis_roulant.mp4")
OUT = os.path.join(HERE, "cane_tapis_roulant_voce.mp4")
ORIG = os.path.join(HERE, "voci", "originali")

spec = importlib.util.spec_from_file_location("build", os.path.join(HERE, "build.py"))
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)

# Battute di lei: un file per battuta. (file, inizio parlato, fine parlato) in secondi
LEI = [("lei_1.m4a", 0.90, 2.65), ("lei_2.m4a", 0.80, 2.58), ("lei_3.m4a", 0.93, 2.84)]

# Battute del cane: tutte in cane_tutte.m4a, ricavate dalle pause.
# Una voce per battuta, nell'ordine di VOCE_CANE.md
CANE = [
    (1.65, 3.40), (4.12, 5.82), (6.17, 8.22), (8.40, 10.62), (11.16, 12.82),
    (12.98, 14.84), (15.83, 16.75), (17.52, 18.88), (20.05, 22.47),
    (23.17, 26.08),  # "Questo invece è un biscotto..." (con pausa interna)
    (26.79, 27.86), (28.26, 29.77), (30.10, 31.13), (31.66, 32.62),
    (33.01, 34.50), (34.84, 36.44), (36.92, 38.44), (39.18, 40.46), (41.02, 42.46),
]


def timeline():
    """Istante in cui compare ogni battuta nel video, per persona, in ordine."""
    t, out = 0.0, {"LEI": [], "IO": []}
    for s, e, lines in build.SCENE:
        d = e - s
        for k, (chi, _) in enumerate(lines):
            out[chi].append(t + (0 if k == 0 else d * 0.45))
        t += d
    return out


def main():
    tl = timeline()
    assert len(tl["LEI"]) == len(LEI) and len(tl["IO"]) == len(CANE)
    clips = [(os.path.join(ORIG, f), a, b, at) for (f, a, b), at in zip(LEI, tl["LEI"])]
    clips += [(os.path.join(ORIG, "cane_tutte.m4a"), a, b, at) for (a, b), at in zip(CANE, tl["IO"])]
    clips.sort(key=lambda c: c[3])

    # evita sovrapposizioni: ogni voce parte dopo la fine della precedente
    placed, end_prev = [], 0.0
    for f, a, b, at in clips:
        at = max(at + 0.15, end_prev + 0.12)
        placed.append((f, a, b, at))
        end_prev = at + (b - a)

    inputs = ["-i", VID]
    filt = []
    for i, (f, a, b, at) in enumerate(placed, start=1):
        inputs += ["-i", f]
        ms = int(at * 1000)
        filt.append(
            f"[{i}:a]atrim={a}:{b},asetpts=PTS-STARTPTS,aresample=48000,"
            f"aformat=channel_layouts=stereo,highpass=f=80,"
            f"afade=t=in:d=0.04,afade=t=out:st={b - a - 0.06:.2f}:d=0.06,"
            f"adelay={ms}|{ms}[v{i}]")
    n = len(placed)
    filt.append("".join(f"[v{i}]" for i in range(1, n + 1)) +
                f"amix=inputs={n}:normalize=0,dynaudnorm=f=150:g=7,volume=1.6,asplit[voce][sc]")
    # abbassa l'audio originale quando si parla (ducking)
    filt.append("[0:a]volume=0.7[bg]")
    filt.append("[bg][sc]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[duck]")
    filt.append("[duck][voce]amix=inputs=2:normalize=0,alimiter=limit=0.95[a]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(filt),
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", "-movflags", "+faststart", OUT], check=True)
    for f, a, b, at in placed:
        print(f"{at:6.2f}s  {os.path.basename(f)} [{a}-{b}]")
    print("Creato:", OUT)


if __name__ == "__main__":
    main()
