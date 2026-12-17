"""human/ の pptx（ロゴ・ヘッダー）から、サイト用の画像を書き出す。

使い方:
    python make_images.py <human ディレクトリ> <bahnschrift.ttf> <出力ディレクトリ>

必要なもの: pillow, pillow-heif, cairosvg（wordmark.svg / favicon.svg は make_wordmark.py で先に作る）

会場・制作風景の写真は、人物が特定できないよう全体に厚めのぼかしをかけてから書き出す。
（EXIF の位置情報なども書き出し時に落ちる）
"""

import io
import sys
import zipfile
from pathlib import Path

import cairosvg
import pillow_heif
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

pillow_heif.register_heif_opener()


# ------------------------------------------------------------
# pptx の中の画像を取り出す
# ------------------------------------------------------------
def pptx_image(pptx: Path, name: str) -> Image.Image:
    with zipfile.ZipFile(pptx) as z:
        return Image.open(io.BytesIO(z.read(f"ppt/media/{name}"))).convert("RGB")


def fit_width(img: Image.Image, width: int) -> Image.Image:
    h = round(img.height * width / img.width)
    return img.resize((width, h), Image.LANCZOS)


# ------------------------------------------------------------
# SVG（currentColor）を指定色・指定幅の RGBA 画像にする
# ------------------------------------------------------------
def svg_rgba(svg_path: Path, width: int, color: str = "#ffffff") -> Image.Image:
    s = svg_path.read_text().replace("currentColor", color)
    png = cairosvg.svg2png(bytestring=s.encode(), output_width=width)
    return Image.open(io.BytesIO(png)).convert("RGBA")


# ------------------------------------------------------------
# 写真を縮小し、全体に強いぼかしをかけて保存する
# blur は出力幅に対する割合（0.016 なら 1600px で半径 約 26px）
# ------------------------------------------------------------
def blurred_photo(src: Path, dst: Path, width: int, blur: float = 0.016) -> None:
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    im = fit_width(im, width)
    im = im.filter(ImageFilter.GaussianBlur(radius=width * blur))
    im.save(dst, quality=78, method=6)


def main() -> None:
    human, font_path, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
    header = human / "surreal2025_2026_header.pptx"
    icon = human / "surreal2025_2026_icon.pptx"

    # ------------------------------------------------------------
    # 写真系の素材（WebP）
    # ------------------------------------------------------------
    ride = pptx_image(header, "image2.png")        # キャンパス上空を走るコースター
    neon = pptx_image(header, "image1.jpeg")       # ネオンの部屋（横長キービジュアル）
    square = pptx_image(icon, "image1.png")        # VR ゴーグルの人物（正方形）

    fit_width(ride, 2400).save(out / "ride-campus.webp", quality=82, method=6)
    fit_width(neon, 2400).save(out / "keyvisual-wide.webp", quality=80, method=6)
    # 正方形の素材は pptx 内で左右反転して使われているので、それに合わせる
    square.transpose(Image.FLIP_LEFT_RIGHT).resize((1000, 1000), Image.LANCZOS).save(
        out / "keyvisual-square.webp", quality=82, method=6
    )

    # ------------------------------------------------------------
    # OGP 画像（1200x630）: コースター写真 + 下側を暗く + ワードマーク
    # ------------------------------------------------------------
    W, H = 1200, 630
    bg = ride.copy()
    scale = max(W / bg.width, H / bg.height)
    bg = bg.resize((round(bg.width * scale), round(bg.height * scale)), Image.LANCZOS)
    left = (bg.width - W) // 2
    og = bg.crop((left, 0, left + W, H)).convert("RGBA")

    # 下から上へのグラデーションで文字を読みやすくする
    shade = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(shade)
    for y in range(H):
        a = int(max(0, (y - H * 0.25) / (H * 0.75)) ** 1.4 * 215)
        d.line([(0, y), (W, y)], fill=(6, 8, 28, a))
    og = Image.alpha_composite(og, shade)

    # ワードマーク（影付き）
    wm = svg_rgba(out / "wordmark.svg", 640)
    shadow = Image.new("RGBA", wm.size, (0, 0, 0, 0))
    shadow.putalpha(wm.getchannel("A").point(lambda v: v * 0.55))
    shadow = shadow.filter(ImageFilter.GaussianBlur(10))
    x, y = 64, H - wm.height - 120
    og.alpha_composite(shadow, (x + 4, y + 6))
    og.alpha_composite(wm, (x, y))

    # サブコピー（Bahnschrift SemiBold SemiCondensed で描く）
    font = ImageFont.truetype(font_path, 40)
    font.set_variation_by_axes([600, 87.5])
    d = ImageDraw.Draw(og)
    d.text((x + 6, H - 96), "VR ROLLER COASTER  /  BY BASHI.COM", font=font, fill=(255, 255, 255, 235))
    og.convert("RGB").save(out / "og.jpg", quality=86)

    # ------------------------------------------------------------
    # apple-touch-icon（180x180, 透過なし）
    # ------------------------------------------------------------
    png = cairosvg.svg2png(url=str(out / "favicon.svg"), output_width=180)
    icon_img = Image.open(io.BytesIO(png)).convert("RGBA")
    base = Image.new("RGBA", icon_img.size, (7, 10, 31, 255))
    Image.alpha_composite(base, icon_img).convert("RGB").save(out / "apple-touch-icon.png")

    # ------------------------------------------------------------
    # 会場風景・制作風景（厚めのぼかし）
    # ------------------------------------------------------------
    blurred_photo(human / "2026_会場風景.jpg", out / "photo-venue.webp", 1600)
    blurred_photo(human / "制作風景_1.HEIC", out / "photo-making-1.webp", 900, blur=0.024)
    blurred_photo(human / "制作風景_2.HEIC", out / "photo-making-2.webp", 900, blur=0.024)

    print("done")


if __name__ == "__main__":
    main()
