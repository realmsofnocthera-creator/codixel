#!/usr/bin/env python3
"""QA técnico de spritesheets no padrão Pokémon-Tibia (ver CLAUDE.md / SKILLS.md).

Uso:
  python3 tools/qa_sheet.py SHEET.png --cell 64 [--dirs NESW] [--key ff00ff]
                            [--max-colors 48] [--preview out.png] [--scale 4]

Layout esperado (medido nas referências oficiais): colunas = direções na ordem
N, E, S, W; linhas = fases de animação; células quadradas múltiplas de 32 px.

Saída: lista de checagens com OK / AVISO / ERRO e código de saída 1 se houver ERRO.
Não altera o arquivo. Só depende de Pillow e numpy.
"""
import argparse
import sys
from collections import Counter

import numpy as np
from PIL import Image


def load(path, key):
    im = Image.open(path)
    rgba = np.array(im.convert("RGBA")).astype(int)
    rgb, alpha = rgba[..., :3], rgba[..., 3]
    keyed = False
    if key is not None:
        k = np.array([int(key[i:i + 2], 16) for i in (0, 2, 4)])
        # tolerância para JPG/compressão; PNG indexado bate exato
        mask = np.abs(rgb - k).sum(2) <= 60
        alpha = np.where(mask, 0, alpha)
        keyed = bool(mask.any())
    return rgb, alpha, keyed


def lum(rgb):
    return 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sheet")
    ap.add_argument("--cell", type=int, required=True, help="lado da célula em px (32, 64, 96, 128)")
    ap.add_argument("--dirs", default="NESW", help="ordem das colunas (padrão NESW)")
    ap.add_argument("--key", default=None, help="cor-chave tratada como transparente, ex. ff00ff")
    ap.add_argument("--max-colors", type=int, default=48)
    ap.add_argument("--preview", default=None, help="salva prévia ampliada com grade")
    ap.add_argument("--scale", type=int, default=4)
    a = ap.parse_args()

    rgb, alpha, keyed = load(a.sheet, a.key)
    H, W = alpha.shape
    C = a.cell
    res = []  # (nível, mensagem)

    def ok(m): res.append(("OK", m))
    def warn(m): res.append(("AVISO", m))
    def err(m): res.append(("ERRO", m))

    # 1. grade
    if C % 32:
        warn(f"célula {C}px não é múltipla do tile de 32px")
    if W % C or H % C:
        err(f"folha {W}x{H} não é múltipla da célula {C}")
    cols, rows = W // C, H // C
    ok(f"folha {W}x{H} = {cols} colunas x {rows} linhas de {C}x{C}")
    if cols != len(a.dirs):
        warn(f"{cols} colunas, mas --dirs '{a.dirs}' tem {len(a.dirs)}")

    # 2. transparência
    semi = int(((alpha > 0) & (alpha < 255)).sum())
    if semi:
        err(f"{semi} pixels semitransparentes (alpha parcial é proibido em sprite)")
    else:
        ok("sem alpha parcial")
    if keyed:
        warn("fundo é cor-chave; o arquivo final deve ser PNG RGBA com alpha real")
    op = alpha == 255

    # 3. paleta
    cols_all = Counter(map(tuple, rgb[op]))
    n = len(cols_all)
    (ok if n <= a.max_colors else warn)(f"{n} cores opacas na folha (limite {a.max_colors})")
    pal = np.array(list(cols_all.keys()))
    if len(pal) > 1:
        d = np.abs(pal[:, None, :] - pal[None, :, :]).sum(2)
        near = int(((d > 0) & (d < 9)).sum() // 2)
        (ok if near == 0 else warn)(f"{near} pares de cores quase duplicadas (dif. RGB < 9)")

    # 4. pixels órfãos (opaco sem vizinho opaco em 8 direções)
    p = np.pad(op, 1)
    neigh = sum(np.roll(np.roll(p, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1)
                if dy or dx)[1:-1, 1:-1]
    orphans = np.argwhere(op & (neigh == 0))
    (ok if len(orphans) == 0 else warn)(
        f"{len(orphans)} pixels órfãos" + (f", ex. (x,y) {[ [int(v) for v in o[::-1]] for o in orphans[:6]]}" if len(orphans) else ""))

    # 5. contorno: borda externa escura
    p2 = np.pad(op, 1)
    edge = op & ~(p2[:-2, 1:-1] & p2[2:, 1:-1] & p2[1:-1, :-2] & p2[1:-1, 2:])
    if edge.any():
        dark = (lum(rgb[edge]) < 60).mean()
        (ok if dark >= 0.6 else warn)(f"contorno externo: {dark:.0%} dos pixels de borda são escuros (ref. >= 60%)")

    # 6. por célula
    info = {}
    for r in range(rows):
        for c in range(cols):
            m = op[r * C:(r + 1) * C, c * C:(c + 1) * C]
            if not m.any():
                warn(f"célula linha {r} coluna {c} vazia")
                continue
            ys, xs = np.nonzero(m)
            y1 = ys.max()
            low = np.nonzero(m[max(0, y1 - 5):y1 + 1])[1]
            info[(r, c)] = dict(area=int(m.sum()), x0=int(xs.min()), x1=int(xs.max()), y0=int(ys.min()), y1=int(y1),
                                gx=float(low.mean()),
                                n=len(set(map(tuple, rgb[r * C:(r + 1) * C, c * C:(c + 1) * C][m]))))
            if ys.min() == 0 or xs.min() == 0:
                warn(f"célula L{r} {a.dirs[c] if c < len(a.dirs) else c}: arte encosta na borda superior/esquerda (risco de corte)")

    for c in range(cols):
        d = a.dirs[c] if c < len(a.dirs) else str(c)
        cells = [info[(r, c)] for r in range(rows) if (r, c) in info]
        if not cells:
            continue
        bases = [x["y1"] for x in cells]
        areas = [x["area"] for x in cells]
        drift = (max(areas) - min(areas)) / max(1, np.mean(areas))
        (ok if max(bases) - min(bases) <= 1 else warn)(
            f"{d}: linha de base por frame {bases} (variação <= 1px)")
        (ok if drift <= 0.08 else warn)(
            f"{d}: massa opaca por frame {areas} (variação {drift:.1%}, ref. <= 8%)")
        ok(f"{d}: cores por frame {[x['n'] for x in cells]}; contato com o chão x médio {[round(x['gx'],1) for x in cells]}")

    # 7. âncora: centro de contato da vista S em x = C - 32 (medido nas referências)
    if "S" in a.dirs and (0, a.dirs.index("S")) in info:
        gx = info[(0, a.dirs.index("S"))]["gx"]
        target = C - 32 if C > 32 else C / 2
        (ok if abs(gx - target) <= 4 else warn)(
            f"âncora S: contato com o chão em x={gx:.1f}, padrão x={target} (±4)")
    base_all = {info[k]["y1"] for k in info}
    (ok if max(base_all) - min(base_all) <= 3 else warn)(
        f"linha de base entre direções: {sorted(base_all)} (padrão: última ou penúltima linha da célula)")

    # 8. espelhamento E/W (informativo)
    if "E" in a.dirs and "W" in a.dirs:
        ce, cw = a.dirs.index("E"), a.dirs.index("W")
        for r in range(rows):
            E = np.concatenate([rgb, op[..., None]], 2)[r * C:(r + 1) * C, ce * C:(ce + 1) * C]
            Wc = np.concatenate([rgb, op[..., None]], 2)[r * C:(r + 1) * C, cw * C:(cw + 1) * C]
            best = min(
                (int((((np.roll(E[:, ::-1], s, 1) != Wc).any(2)) & (np.roll(E[:, ::-1], s, 1)[..., 3].astype(bool) | Wc[..., 3].astype(bool))).sum()), s)
                for s in range(-24, 25))
            res.append(("INFO", f"L{r}: W vs espelho de E -> {best[0]} px diferentes (desloc. {best[1]}px)"
                                + (" = espelho exato" if best[0] == 0 else "")))

    for lvl, m in res:
        print(f"[{lvl:5}] {m}")

    if a.preview:
        s = a.scale
        chk = ((np.indices((H, W)).sum(0) // 1) % 2)
        bg = np.where(chk[..., None] == 0, 200, 230) * np.ones(3)
        out = np.where(op[..., None], rgb, bg).astype(np.uint8)
        big = np.repeat(np.repeat(out, s, 0), s, 1)
        big[::C * s, :] = [255, 0, 0]
        big[:, ::C * s] = [255, 0, 0]
        for t in range(32 * s, H * s, 32 * s):
            big[t, ::2] = [120, 120, 255]
        Image.fromarray(big).save(a.preview)
        print(f"prévia: {a.preview}")

    sys.exit(1 if any(l == "ERRO" for l, _ in res) else 0)


if __name__ == "__main__":
    main()
