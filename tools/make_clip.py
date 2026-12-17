"""元動画から区間を切り出し、短いクリップ（無音の mp4）を作る。

使い方:
    python make_clip.py <入力.mp4> <出力.mp4> --seg 0.5:2.6 --seg 86.5:2.6 ... --loop \
        [--width 1280] [--fps 30] [--crf 27] [--fade 0.5] [--preset slow] [--prefilter FILTER]

--seg は「開始秒:長さ秒」。複数指定するとクロスフェードでつなぐ。
音声は付けない（サイトではミュート再生のため）。
--loop を付けると、つないだ結果の末尾を先頭へクロスフェードさせて
つなぎ目の見えないループ（GIF のように繰り返す短いクリップ）にする。
--prefilter は縮小の前にかけるフィルタ（例: 360 度映像を平面にする v360=...）。
"""

import argparse
import subprocess


def main() -> None:
    # ------------------------------------------------------------
    # 引数の読み取り
    # ------------------------------------------------------------
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--seg", action="append", required=True)
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--crf", type=int, default=27)
    ap.add_argument("--fade", type=float, default=0.5)
    ap.add_argument("--preset", default="slow")
    ap.add_argument("--maxrate", default=None, help="例: 6M（指定時は VBV で上限を付ける）")
    ap.add_argument("--loop", action="store_true", help="末尾を先頭へつなぎ、継ぎ目のないループにする")
    ap.add_argument("--prefilter", default="", help="縮小の前にかけるフィルタ")
    args = ap.parse_args()

    segs = [tuple(float(v) for v in s.split(":")) for s in args.seg]

    # ------------------------------------------------------------
    # 区間ごとに入力を開き（-ss で高速シーク）、解像度と fps をそろえる
    # ------------------------------------------------------------
    cmd = ["ffmpeg", "-v", "error", "-stats", "-y"]
    for start, dur in segs:
        cmd += ["-ss", f"{start}", "-t", f"{dur}", "-i", args.src]

    pre = f"{args.prefilter}," if args.prefilter else ""
    filters = []
    for i in range(len(segs)):
        filters.append(
            f"[{i}:v]fps={args.fps},{pre}scale={args.width}:-2:flags=lanczos,"
            f"setsar=1,format=yuv420p,settb=AVTB[v{i}]"
        )

    # ------------------------------------------------------------
    # xfade を順につなぐ。offset は「それまでの出力の長さ - フェード長」
    # ------------------------------------------------------------
    last = "v0"
    length = segs[0][1]
    for i in range(1, len(segs)):
        out = f"x{i}"
        offset = length - args.fade
        filters.append(
            f"[{last}][v{i}]xfade=transition=fade:duration={args.fade}:offset={offset:.3f}[{out}]"
        )
        last = out
        length = offset + segs[i][1]

    # ------------------------------------------------------------
    # ループ用: 長さ L の結果 S について、[f, L) の末尾 f 秒に [0, f) を重ねる。
    # 出力は S[f] で始まり S[f] で終わるので、繰り返してもつなぎ目が出ない。
    # ------------------------------------------------------------
    if args.loop:
        f = args.fade
        filters.append(
            f"[{last}]split[la][lb];"
            f"[la]trim=start={f},setpts=PTS-STARTPTS[body];"
            f"[lb]trim=end={f},setpts=PTS-STARTPTS[head];"
            f"[body][head]xfade=transition=fade:duration={f}:offset={length - 2 * f:.3f}[lp]"
        )
        last = "lp"
        length -= f

    cmd += ["-filter_complex", ";".join(filters), "-map", f"[{last}]", "-an"]

    # ------------------------------------------------------------
    # H.264 で書き出す（どのブラウザでも再生でき、先頭から再生開始できる形）
    # ------------------------------------------------------------
    cmd += [
        "-c:v", "libx264", "-preset", args.preset, "-crf", str(args.crf),
        "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", "-tag:v", "avc1",
    ]
    if args.maxrate:
        cmd += ["-maxrate", args.maxrate, "-bufsize", args.maxrate]
    cmd.append(args.dst)

    print(f"segments={len(segs)} length={length:.1f}s -> {args.dst}")
    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()
