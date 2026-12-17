"""SURREAL のワードマーク（文字のアウトライン化 SVG）を生成する。

文化祭企画のロゴと同じ Bahnschrift SemiBold SemiCondensed を使い、
文字をパスに変換して SVG にする（フォントファイル自体はサイトに置かない）。

使い方:
    python make_wordmark.py <bahnschrift.ttf> <出力ディレクトリ>

必要なもの: fonttools, uharfbuzz
"""

import sys
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont


# ------------------------------------------------------------
# 可変フォントから SemiBold SemiCondensed の静的インスタンスを作る
# ------------------------------------------------------------
def load_instance(path: str, wght: float, wdth: float) -> tuple[TTFont, bytes]:
    font = TTFont(path)
    inst = instantiateVariableFont(font, {"wght": wght, "wdth": wdth})

    # harfbuzz に渡すため、インスタンスをバイト列として書き出す
    from io import BytesIO
    buf = BytesIO()
    inst.save(buf)
    return TTFont(BytesIO(buf.getvalue())), buf.getvalue()


# ------------------------------------------------------------
# 文字列をカーニング込みで整形し、1 本の SVG パスにまとめる
# ------------------------------------------------------------
def text_to_path(font: TTFont, data: bytes, text: str, tracking: float = 0.0):
    face = hb.Face(data)
    hbfont = hb.Font(face)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(hbfont, buf, {"kern": True, "liga": False})

    glyph_set = font.getGlyphSet()
    glyph_order = font.getGlyphOrder()

    pen = SVGPathPen(glyph_set)
    bounds = BoundsPen(glyph_set)
    x = 0.0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        name = glyph_order[info.codepoint]
        # フォント座標は y 上向きなので、SVG 用に y を反転する
        t = (1, 0, 0, -1, x + pos.x_offset, -pos.y_offset)
        glyph_set[name].draw(TransformPen(pen, t))
        glyph_set[name].draw(TransformPen(bounds, t))
        x += pos.x_advance + tracking

    return pen.getCommands(), bounds.bounds


def main() -> None:
    font_path, out_dir = sys.argv[1], Path(sys.argv[2])
    out_dir.mkdir(parents=True, exist_ok=True)

    font, data = load_instance(font_path, wght=600, wdth=87.5)
    d, (x0, y0, x1, y1) = text_to_path(font, data, "SURREAL")

    # 余白を少しだけ付けて viewBox を決める
    pad = 8
    vb = f"{x0 - pad:.0f} {y0 - pad:.0f} {x1 - x0 + pad * 2:.0f} {y1 - y0 + pad * 2:.0f}"

    # currentColor にしておくと CSS の color で色を変えられる
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" role="img" aria-label="SURREAL">'
        f'<path fill="currentColor" d="{d}"/></svg>\n'
    )
    (out_dir / "wordmark.svg").write_text(svg)

    # ファビコン用の「S」1 文字（正方形・暗い背景）
    d_s, (sx0, sy0, sx1, sy1) = text_to_path(font, data, "S")
    w, h = sx1 - sx0, sy1 - sy0
    size = max(w, h) * 1.55
    cx, cy = (sx0 + sx1) / 2, (sy0 + sy1) / 2
    fav = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{cx - size / 2:.0f} {cy - size / 2:.0f} {size:.0f} {size:.0f}">'
        f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0" stop-color="#3d7bff"/><stop offset="1" stop-color="#e040c8"/></linearGradient></defs>'
        f'<rect x="{cx - size / 2:.0f}" y="{cy - size / 2:.0f}" width="{size:.0f}" height="{size:.0f}" rx="{size * 0.22:.0f}" fill="#070a1f"/>'
        f'<path fill="url(#g)" d="{d_s}"/></svg>\n'
    )
    (out_dir / "favicon.svg").write_text(fav)
    print("wrote", out_dir / "wordmark.svg", out_dir / "favicon.svg")


if __name__ == "__main__":
    main()
