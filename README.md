# surreal-web

一橋大学の学園祭で出展してきた VR ジェットコースター企画「SURREAL」の Web サイト。
Bashi.com（一橋コンピュータ研究会）のプロジェクトとして、`https://surreal.bashicom.org/` で公開する。

ビルド不要の静的サイト（HTML / CSS / JS のみ）。GitHub Pages でそのまま配信する。

## 構成

```
index.html        1 ページ構成（Hero / About / Rides / Gallery / Behind the Ride / Team）
styles.css        スタイル
app.js            ヘッダー、フェードイン、ループ動画の自動再生、ギャラリーの拡大表示
assets/img/       画像（ワードマーク、キービジュアル、ギャラリー（gallery/）、ぼかし済みの写真、OGP、アイコン）
assets/video/     年度ごとの短いループ動画（見どころを 2〜3 秒ずつつないだもの / H.264 / 音声なし）
tools/            素材から画像・動画を作り直すスクリプト
CNAME             カスタムドメイン（surreal.bashicom.org）
human/            元素材（pptx・本編動画）。大容量のため git 管理外
```

## ローカルで確認

```sh
python3 -m http.server 8000
# http://localhost:8000/ を開く
```

## 素材から作り直す

元素材は `human/` に置く（`2024_projection.mp4` / `2025_full_vr.mp4` / `2026_full_2d.mp4` / `surreal2025_2026_*.pptx` / 会場・制作風景の写真）。

```sh
# ループ動画・ポスター画像（ffmpeg が必要）
tools/make_media.sh

# ギャラリーの静止画（ffmpeg が必要。2025 は 360° 映像を平面に変換して切り出す）
tools/make_gallery.sh

# ワードマーク・ファビコン・OGP・ぼかし済みの写真（fonttools, uharfbuzz, pillow, pillow-heif, cairosvg が必要）
python tools/make_wordmark.py /mnt/c/Windows/Fonts/bahnschrift.ttf assets/img
python tools/make_images.py human /mnt/c/Windows/Fonts/bahnschrift.ttf assets/img
```

- ワードマークは Bahnschrift SemiBold SemiCondensed をアウトライン化したもの。フォントファイル自体はリポジトリに置かない（Windows 付属フォントで再配布不可のため）。
- `wordmark.svg` を作り直したら、`index.html` 冒頭の `<symbol id="wordmark">` の `viewBox` と `d` も差し替える。
- 切り出す区間は `tools/make_media.sh` の `--seg 開始秒:長さ秒`、ギャラリーの場面は `tools/make_gallery.sh` の `shot` の行で指定する。
- ギャラリーの枚数や説明文を変えたら、`index.html` の Gallery セクションも合わせて直す。

## 公開（GitHub Pages）

1. GitHub にリポジトリを作って push する。
2. Settings → Pages で「Deploy from a branch」、ブランチ `main` の `/ (root)` を選ぶ。
3. DNS（bashicom.org を管理しているところ）に CNAME レコードを追加する。
   `surreal` → `<GitHub の組織名>.github.io`
4. Pages の Custom domain に `surreal.bashicom.org` が入っていることを確認し、反映後に「Enforce HTTPS」をオンにする。

## 掲載方針

- ライドの本編は学園祭で有料展示したものなので、Web には載せない。載せるのは年度ごとに見どころを 2〜3 秒ずつつないだ無音ループ（GIF 代わり）と、ギャラリーの静止画だけ。
- プロジェクションマッピングは実施していないので、サイトでは触れない。
- 会場・制作風景の写真は、人物が特定できないよう全体に厚めのぼかしをかけて書き出す（`tools/make_images.py`）。元の写真はリポジトリに入れない。
