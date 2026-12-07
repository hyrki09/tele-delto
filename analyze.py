"""
2단계: 기록한 CSV를 분석해요. 백테스팅 결과 분석과 같은 흐름입니다.
  - 원본(raw) vs EMA 그래프
  - 떨림(jitter) 지표: 프레임 간 변화량의 표준편차
  - EMA 때문에 생긴 지연(lag): 교차상관으로 추정

실행 예:
    python analyze.py data/run1.csv --joint index_2
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def jitter(series: pd.Series) -> float:
    """프레임 간 변화량의 표준편차(rad). 작을수록 신호가 매끄러워요."""
    return float(series.diff().dropna().std())


def estimate_lag_ms(raw: pd.Series, smooth: pd.Series, t_ms: pd.Series, max_shift: int = 30) -> float:
    """smooth가 raw보다 몇 ms 늦게 따라오는지 교차상관으로 추정."""
    r = (raw - raw.mean()).to_numpy()
    s = (smooth - smooth.mean()).to_numpy()
    shifts = range(0, min(max_shift, len(r) - 1))
    # 겹치는 길이로 나눠 평균을 내야 shift가 작을수록 유리해지는 편향이 없어요
    best = max(shifts, key=lambda k: np.dot(r[: len(r) - k], s[k:]) / (len(r) - k))
    frame_ms = float(np.median(np.diff(t_ms.to_numpy())))
    return best * frame_ms


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("csv", type=Path)
    parser.add_argument("--joint", default="index_2", help="예: index_2 (검지 가운데 마디)")
    parser.add_argument("--out", type=Path, default=None, help="그래프 저장 경로 (기본: CSV 옆에 .png)")
    args = parser.parse_args()

    df = pd.read_csv(args.csv)
    raw, smooth, t = df[f"raw_{args.joint}"], df[f"ema_{args.joint}"], df["t_ms"]

    j_raw, j_ema = jitter(raw), jitter(smooth)
    lag = estimate_lag_ms(raw, smooth, t)
    print(f"샘플 수: {len(df)}  |  평균 프레임 간격: {np.median(np.diff(t)):.1f} ms")
    print(f"[{args.joint}] 떨림 raw={j_raw:.4f} rad, ema={j_ema:.4f} rad  ->  {100 * (1 - j_ema / j_raw):.0f}% 감소")
    print(f"[{args.joint}] EMA로 인한 추정 지연: {lag:.0f} ms")

    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot((t - t.iloc[0]) / 1000, np.degrees(raw), label="raw", alpha=0.5)
    ax.plot((t - t.iloc[0]) / 1000, np.degrees(smooth), label="EMA", linewidth=2)
    ax.set_xlabel("time (s)")
    ax.set_ylabel("angle (deg)")
    ax.set_title(f"{args.joint}: jitter -{100 * (1 - j_ema / j_raw):.0f}%, lag ~{lag:.0f} ms")
    ax.legend()
    fig.tight_layout()
    out = args.out or args.csv.with_suffix(".png")
    fig.savefig(out, dpi=150)
    print(f"그래프 저장: {out}")


if __name__ == "__main__":
    main()
