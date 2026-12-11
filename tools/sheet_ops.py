#!/usr/bin/env python3
"""Operações mecânicas em spritesheets no padrão do projeto (colunas N,E,S,W; linhas = fases).

  python3 tools/sheet_ops.py to-alpha  IN.png OUT.png [--key ff00ff]
      cor-chave -> PNG RGBA com alpha real (0 ou 255).
  python3 tools/sheet_ops.py to-key    IN.png OUT.png [--key ff00ff]
      PNG RGBA -> RGB com fundo cor-chave (para ferramentas que exigem magenta).
  python3 tools/sheet_ops.py mirror    IN.png OUT.png --cell 96 [--src E --dst W] [--dirs NESW]
          [--shift N]
      espelha a coluna src na dst e reposiciona (ver CLAUDE.md §5). Validado nas referências:
        padrão     o espelho ocupa o mesmo intervalo horizontal da origem
                   (reproduz o W do Tropius nas fases 2 e 3 com 0 px de diferença)
        --shift N  espelho da célula inteira deslocado N px
                   (--shift 2 reproduz o W do Steelix nas 3 fases com 0 px de diferença)
      Depois do espelho, revise assimetrias e rode qa_sheet.py (checagem de âncora).
"""
import argparse

import numpy as np
from PIL import Image


def hexrgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)])


def to_alpha(a, key):
    rgba = np.array(Image.open(a.inp).convert("RGBA")).astype(int)
    m = np.abs(rgba[..., :3] - hexrgb(key)).sum(2) <= 60
    rgba[..., 3] = np.where(m | (rgba[..., 3] < 128), 0, 255)
    rgba[m] = 0
    Image.fromarray(rgba.astype(np.uint8), "RGBA").save(a.out)


def to_key(a, key):
    rgba = np.array(Image.open(a.inp).convert("RGBA")).astype(int)
    out = np.where((rgba[..., 3] >= 128)[..., None], rgba[..., :3], hexrgb(key))
    Image.fromarray(out.astype(np.uint8), "RGB").save(a.out)


def ground_x(alpha_cell):
    ys, xs = np.nonzero(alpha_cell)
    y1 = ys.max()
    return np.nonzero(alpha_cell[max(0, y1 - 5):y1 + 1])[1].mean()


def mirror(a):
    rgba = np.array(Image.open(a.inp).convert("RGBA"))
    C = a.cell
    s, d = a.dirs.index(a.src), a.dirs.index(a.dst)
    rows = rgba.shape[0] // C
    for r in range(rows):
        src = rgba[r * C:(r + 1) * C, s * C:(s + 1) * C]
        flip = src[:, ::-1].copy()
        xs_src = np.nonzero((src[..., 3] > 0).any(0))[0]
        xs_flip = np.nonzero((flip[..., 3] > 0).any(0))[0]
        if a.shift is not None:
            shift = a.shift
        else:
            shift = int(xs_src.min()) - int(xs_flip.min())
        out = np.zeros_like(flip)
        if shift >= 0:
            out[:, shift:] = flip[:, :C - shift]
        else:
            out[:, :C + shift] = flip[:, -shift:]
        lost = int((flip[..., 3] > 0).sum() - (out[..., 3] > 0).sum())
        if lost:
            print(f"AVISO linha {r}: {lost} px saíram da célula ao reancorar; aumente a célula ou ajuste")
        rgba[r * C:(r + 1) * C, d * C:(d + 1) * C] = out
        print(f"linha {r}: {a.src}->{a.dst} espelhado, deslocamento {shift}px")
    Image.fromarray(rgba, "RGBA").save(a.out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("op", choices=["to-alpha", "to-key", "mirror"])
    ap.add_argument("inp")
    ap.add_argument("out")
    ap.add_argument("--key", default="ff00ff")
    ap.add_argument("--cell", type=int)
    ap.add_argument("--src", default="E")
    ap.add_argument("--dst", default="W")
    ap.add_argument("--dirs", default="NESW")
    ap.add_argument("--shift", type=int, default=None)
    a = ap.parse_args()
    if a.op == "to-alpha":
        to_alpha(a, a.key)
    elif a.op == "to-key":
        to_key(a, a.key)
    else:
        if not a.cell:
            ap.error("mirror precisa de --cell")
        mirror(a)


if __name__ == "__main__":
    main()
