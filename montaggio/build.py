#!/usr/bin/env python3
"""Monta IMG_0122.mp4 in un reel verticale 9:16 con dialogo comico in sovrimpressione.

Uso:  python3 montaggio/build.py   (dalla cartella del repository; richiede ffmpeg)
Output: montaggio/cane_tapis_roulant.mp4
"""
import os
import subprocess
import tempfile
import textwrap

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "IMG_0122.mp4")
OUT = os.path.join(ROOT, "montaggio", "cane_tapis_roulant.mp4")
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

TITOLO = "Il giorno in cui mi hanno\nmesso a dieta"

# (inizio, fine, [(chi, battuta), ...])  chi: "LEI" o "IO" (il cane)
SCENE = [
    (0.0, 5.0,   [("LEI", "Amore, oggi si fa cardio!"), ("IO", "Cardio? Si mangia?")]),
    (8.5, 13.5,  [("LEI", "Guarda, è facilissimo!"), ("IO", "Anche dormire è facilissimo.")]),
    (24.0, 31.0, [("IO", "AIUTO! Mi stanno rapendo!"), ("IO", "...per farmi fare SPORT.")]),
    (33.0, 40.0, [("IO", "Ok, l'ho provato."), ("IO", "Recensione: zero stelle.")]),
    (44.0, 49.0, [("IO", "Vi guardo da qui."), ("IO", "Distanza di sicurezza.")]),
    (76.0, 81.5, [("LEI", "Guarda l'osso! Vieni!"), ("IO", "È di gomma, signora. Mi offende.")]),
    (121.0, 127.0, [("IO", "Questo invece è un biscotto..."), ("IO", "Ok. Trattiamo.")]),
    (159.0, 165.0, [("IO", "Brava! Tu corri,"), ("IO", "io faccio il tifo.")]),
    (189.0, 195.0, [("IO", "Il mio cardio:"), ("IO", "salti per il biscotto.")]),
    (202.0, 209.0, [("IO", "Va bene, quattro passi..."), ("IO", "ma solo perché c'è l'osso.")]),
    (212.0, 218.5, [("IO", "Allenamento finito."), ("IO", "Ci vediamo l'anno prossimo.")]),
]

# Voci registrate (montaggio/voci/originali): (file, inizio parlato, fine parlato) in secondi.
VOCI_DIR = os.path.join(ROOT, "montaggio", "voci", "originali")
# (le registrazioni di lei sono state fatte in ordine inverso rispetto al copione)
VOCI_LEI = [("lei_3.m4a", 0.93, 2.84), ("lei_2.m4a", 0.80, 2.58), ("lei_1.m4a", 0.90, 2.65)]
# Il cane: tutte le battute in cane_tutte.m4a, nell'ordine di VOCE_CANE.md
VOCI_CANE = [("cane_tutte.m4a", a, b) for a, b in [
    (1.65, 3.40), (4.12, 5.82), (6.17, 8.22), (8.40, 10.62), (11.16, 12.82),
    (12.98, 14.84), (15.83, 16.75), (17.52, 18.88), (20.05, 22.47),
    (23.17, 26.08),  # "Questo invece è un biscotto..." (con pausa interna)
    (26.79, 27.86), (28.26, 29.77), (30.10, 31.13), (31.66, 32.62),
    (33.01, 34.50), (34.84, 36.44), (36.92, 38.44), (39.18, 40.46), (41.02, 42.46),
]]
PITCH_CANE = 1.35    # voce del cane più acuta (~+5 semitoni), stessa velocità
OUT_VOCE = os.path.join(ROOT, "montaggio", "cane_tapis_roulant_voce.mp4")

SCRITTE_IN_BASSO = False   # True per mostrare le battute scritte sotto il video
AUDIO_ORIGINALE = 0.0      # volume dell'audio del video originale nella versione con le voci

W, H = 1080, 1920
VID_H = 810          # riquadro centrale 4:3 (1080x810)
VID_Y = (H - VID_H) // 2


def esc(path):
    return path.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")


def drawtext(textfile, size, color, box, y, enable=None):
    s = (f"drawtext=fontfile={FONT}:textfile='{esc(textfile)}':fontsize={size}:"
         f"fontcolor={color}:box=1:boxcolor={box}:boxborderw=18:line_spacing=10:"
         f"x=(w-text_w)/2:y={y}")
    if enable:
        s += f":enable='{enable}'"
    return s


def render_scene(i, start, dur, lines, times, tmp):
    filters = [
        f"[0:v]split[a][b]",
        f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:3,eq=brightness=-0.12[bg]",
        f"[b]crop=ih*4/3:ih,scale={W}:{VID_H}[fg]",
        f"[bg][fg]overlay=0:{VID_Y}",
    ]
    chain = []
    for j, riga in enumerate(TITOLO.split("\n")):
        tf = os.path.join(tmp, f"title{j}.txt")
        with open(tf, "w") as f:
            f.write(riga)
        chain.append(drawtext(tf, 64, "white", "black@0.0", 250 + j * 90)
                     .replace("box=1", "box=0") + ":borderw=4:bordercolor=black")
    # ogni scritta compare quando parte la sua voce
    y = VID_Y + VID_H + 60
    for k, (chi, testo) in enumerate(lines if SCRITTE_IN_BASSO else []):
        label = "LEI: " if chi == "LEI" else "CANE: "
        box = "white@0.92" if chi == "LEI" else "0xFFD84D@0.95"
        enable = f"gte(t,{times[k]:.2f})"
        for r, riga in enumerate(textwrap.wrap(label + testo, 24)):
            p = os.path.join(tmp, f"s{i}_{k}_{r}.txt")
            with open(p, "w") as f:
                f.write(riga)
            chain.append(drawtext(p, 54, "black", box, y, enable))
            y += 92
        y += 40
    vf = ";".join(filters) + "," + ",".join(chain) + ",fps=30,format=yuv420p[v]"
    afade = f"volume=0.7,afade=t=in:d=0.15,afade=t=out:st={dur-0.2:.2f}:d=0.2[a]"
    out = os.path.join(tmp, f"scene{i:02d}.mp4")
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-ss", str(start), "-t", str(dur), "-i", SRC,
        "-filter_complex", vf + ";[0:a]" + afade, "-map", "[v]", "-map", "[a]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-c:a", "aac", "-b:a", "160k", "-ar", "48000", out,
    ], check=True)
    return out


def piano():
    """Assegna a ogni battuta la sua voce e calcola i tempi: la scritta parte con la voce,
    la seconda battuta parte dopo la fine della prima, e la scena si allunga se serve."""
    lei, cane = iter(VOCI_LEI), iter(VOCI_CANE)
    scene, t_abs = [], 0.0
    for s0, e0, lines in SCENE:
        voci = [next(lei) if chi == "LEI" else next(cane) for chi, _ in lines]
        times, t = [], 0.35
        for k, (f, a, b) in enumerate(voci):
            if k > 0:
                t = max(t, (e0 - s0) * 0.4)
            times.append(t)
            t += (b - a) + 0.35
        dur = max(e0 - s0, t + 0.3)
        clips = [(chi, f, a, b, t_abs + tk) for (chi, _), (f, a, b), tk in zip(lines, voci, times)]
        scene.append((s0, dur, lines, times, clips))
        t_abs += dur
    return scene


def mix_voci(video, clips, out):
    inputs, filt = ["-i", video], []
    for i, (chi, f, a, b, at) in enumerate(clips, start=1):
        inputs += ["-i", os.path.join(VOCI_DIR, f)]
        ms = int(at * 1000)
        pitch = f"rubberband=pitch={PITCH_CANE}:formant=shifted," if chi == "IO" else ""
        filt.append(
            f"[{i}:a]atrim={a}:{b},asetpts=PTS-STARTPTS,aresample=48000,{pitch}"
            f"aformat=channel_layouts=stereo,highpass=f=90,"
            f"afade=t=in:d=0.04,afade=t=out:st={b - a - 0.06:.2f}:d=0.06,adelay={ms}|{ms}[v{i}]")
    n = len(clips)
    filt.append("".join(f"[v{i}]" for i in range(1, n + 1)) +
                f"amix=inputs={n}:normalize=0,dynaudnorm=f=150:g=7,volume=1.6,asplit[voce][sc]")
    if AUDIO_ORIGINALE > 0:
        filt.append(f"[0:a]volume={AUDIO_ORIGINALE}[bg]")
        filt.append("[bg][sc]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[duck]")
        filt.append("[duck][voce]amix=inputs=2:normalize=0,alimiter=limit=0.95[a]")
    else:
        filt.append("[sc]anullsink")
        filt.append("[voce]alimiter=limit=0.95,apad[a]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(filt),
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", "-movflags", "+faststart", out], check=True)


def main():
    scene = piano()
    with tempfile.TemporaryDirectory() as tmp:
        parts = [render_scene(i, s0, dur, l, tm, tmp) for i, (s0, dur, l, tm, _) in enumerate(scene)]
        lst = os.path.join(tmp, "list.txt")
        with open(lst, "w") as f:
            f.writelines(f"file '{p}'\n" for p in parts)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
                        "-c", "copy", "-movflags", "+faststart", OUT], check=True)
    print("Creato:", OUT)
    clips = [c for *_, cl in scene for c in cl]
    if all(os.path.exists(os.path.join(VOCI_DIR, c[1])) for c in clips):
        mix_voci(OUT, clips, OUT_VOCE)
        for chi, f, a, b, at in clips:
            print(f"{at:6.2f}s  {chi:3} {f} [{a}-{b}]")
        print("Creato:", OUT_VOCE)


if __name__ == "__main__":
    main()
