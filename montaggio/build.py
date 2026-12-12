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


def render_scene(i, start, end, lines, tmp):
    dur = end - start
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
    # prima battuta: dall'inizio, seconda: da metà scena
    half = dur * 0.45
    y = VID_Y + VID_H + 60
    for k, (chi, testo) in enumerate(lines):
        label = "LEI: " if chi == "LEI" else "CANE: "
        box = "white@0.92" if chi == "LEI" else "0xFFD84D@0.95"
        enable = None if k == 0 else f"gte(t,{half:.2f})"
        for r, riga in enumerate(textwrap.wrap(label + testo, 24)):
            p = os.path.join(tmp, f"s{i}_{k}_{r}.txt")
            with open(p, "w") as f:
                f.write(riga)
            chain.append(drawtext(p, 54, "black", box, y, enable))
            y += 92
        y += 40
    vf = ";".join(filters) + "," + ",".join(chain) + ",fps=30,format=yuv420p[v]"
    afade = f"volume=0.6,afade=t=in:d=0.15,afade=t=out:st={dur-0.2:.2f}:d=0.2[a]"
    out = os.path.join(tmp, f"scene{i:02d}.mp4")
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-ss", str(start), "-t", str(dur), "-i", SRC,
        "-filter_complex", vf + ";[0:a]" + afade, "-map", "[v]", "-map", "[a]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-c:a", "aac", "-b:a", "160k", "-ar", "48000", out,
    ], check=True)
    return out


def main():
    with tempfile.TemporaryDirectory() as tmp:
        parts = [render_scene(i, s, e, l, tmp) for i, (s, e, l) in enumerate(SCENE)]
        lst = os.path.join(tmp, "list.txt")
        with open(lst, "w") as f:
            f.writelines(f"file '{p}'\n" for p in parts)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
                        "-c", "copy", "-movflags", "+faststart", OUT], check=True)
    print("Creato:", OUT)


if __name__ == "__main__":
    main()
