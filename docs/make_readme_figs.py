"""README figure: Jev vs the plain baselines in Studies 1, 2 and 4, read from committed outputs.

    python docs/make_readme_figs.py

Reads results/analyze_output.txt (Study 1), study2-projection/results/analyze_output.txt (Study 2)
and study4-foreign/results/analyze4.out (Study 4) and writes docs/images/jev_vs_baselines.png.
No number is typed here; every value comes from those files. Study 3 is not drawn because its
scoring output was not committed (its numbers are only in README).
No Jev call, no network.
"""
import json
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "images" / "jev_vs_baselines.png"
JEV = "#d9622b"
OTHER = "#8a8f98"
BEST = "#2f6fb0"

plt.rcParams["font.family"] = "WenQuanYi Zen Hei"
plt.rcParams["axes.unicode_minus"] = False


def study1():
    text = (ROOT / "results/analyze_output.txt").read_text()
    full = text.split("[full sample]")[1]
    vals = {m.group(1): float(m.group(2)) for m in re.finditer(r"^(BASE|JEV-DIST)\s+([0-9.]+)", full, re.M)}
    return [("単純なモデル\n(ゾーンからの距離だけ)", vals["BASE"], BEST), ("Jev", vals["JEV-DIST"], JEV)]


def study2():
    text = (ROOT / "study2-projection/results/analyze_output.txt").read_text()
    vals = {m.group(1): float(m.group(2)) for m in re.finditer(r"^(JEV|CLIM|MARCEL-LITE)\s+([0-9.]+)", text, re.M)}
    return [("当てずっぽう\n(5 段階に 20% ずつ)", vals["CLIM"], OTHER), ("Jev", vals["JEV"], JEV),
            ("教科書的な予測\n(Marcel 簡易版)", vals["MARCEL-LITE"], BEST)]


def study4():
    rows = [json.loads(line) for line in (ROOT / "study4-foreign/results/analyze4.out").read_text().splitlines()
            if line.startswith("{")]
    by = {r["kind"]: r for r in rows}
    return {k: [("MLB の数字だけ", by[k]["mae_num"], BEST), ("数字 + Jev が\n記事から読んだ特徴", by[k]["mae_text"], JEV)]
            for k in ("bat", "pit")}


def panel(ax, title, metric, bars, fmt):
    labels = [b[0] for b in bars][::-1]
    vals = [b[1] for b in bars][::-1]
    cols = [b[2] for b in bars][::-1]
    ax.barh(labels, vals, color=cols, height=0.62)
    top = max(vals)
    for y, v in enumerate(vals):
        ax.text(v + top * 0.02, y, fmt.format(v), va="center", fontsize=12)
    ax.set_xlim(0, top * 1.3)
    ax.set_title(title, loc="left", fontsize=13.5, fontweight="bold")
    ax.set_xlabel(metric, fontsize=10.5, color="#444")
    ax.tick_params(axis="y", labelsize=11)
    ax.tick_params(axis="x", labelsize=9, colors="#666")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def main():
    s4 = study4()
    fig, axes = plt.subplots(4, 1, figsize=(7.2, 11.2))
    panel(axes[0], "研究 1 チャレンジで判定が覆るか", "予測の誤差 (Brier スコア、小さいほど良い)", study1(), "{:.3f}")
    panel(axes[1], "研究 2 来季の打撃成績 (wOBA) は上がるか下がるか", "予測の誤差 (RPS、小さいほど良い)", study2(), "{:.4f}")
    panel(axes[2], "研究 4 来日 1 年目の外国人打者 (OPS)", "予測の誤差 (平均絶対誤差、小さいほど良い)", s4["bat"], "{:.4f}")
    panel(axes[3], "研究 4 来日 1 年目の外国人投手 (K-BB%)", "予測の誤差 (平均絶対誤差、小さいほど良い)", s4["pit"], "{:.4f}")
    fig.suptitle("Jev は、単純な統計の予測をどの研究でも上回れなかった", fontsize=15.5, fontweight="bold",
                 x=0.02, ha="left", y=0.995)
    fig.text(0.02, 0.962, "オレンジ = Jev を使った予測、青 = 比べた統計の予測、灰 = 何も考えない予測。\n棒が短いほど当たっている。",
             fontsize=11, color="#444", va="top")
    fig.text(0.02, 0.005, "数値は results/ の出力ファイルから読み込み (docs/make_readme_figs.py)。\n"
             "研究 3 は採点結果のファイルが残っていないため図にしていない (結果は NO GAIN)。", fontsize=8.5, color="#666")
    fig.tight_layout(rect=(0, 0.035, 1, 0.928), h_pad=2.2)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=150, facecolor="white")
    print(OUT, OUT.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
