"""
사람 손 랜드마크 -> 손가락 관절 각도 -> 로봇 관절 명령으로 바꾸는 핵심 로직.

이 모듈은 일부러 MediaPipe, MuJoCo, ROS 2 어디에도 의존하지 않아요(numpy만 사용).
그래서
  - 웹캠 없이 단위 테스트를 돌릴 수 있고
  - 나중에 ROS 2 노드로 옮길 때 이 파일은 그대로 import 하면 됩니다.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

# MediaPipe 손 랜드마크 21개 중 손가락별 인덱스 [MCP, PIP, DIP, TIP]
# (0번은 손목. 엄지는 [CMC, MCP, IP, TIP] 구조라 로봇 매핑 때 보정이 필요해요)
FINGERS: dict[str, list[int]] = {
    "thumb": [1, 2, 3, 4],
    "index": [5, 6, 7, 8],
    "middle": [9, 10, 11, 12],
    "ring": [13, 14, 15, 16],
    "pinky": [17, 18, 19, 20],
}
WRIST = 0


def bend_angle(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> float:
    """세 점 a-b-c 에서 가운데 관절 b가 '굽은' 각도(rad).

    뼈 두 마디를 벡터 v1=b-a, v2=c-b 로 보고, 두 벡터 사이 각을 내적으로 구해요.
      cos(theta) = (v1 . v2) / (|v1| |v2|)
    손가락을 쭉 펴면 두 벡터 방향이 같아서 0 rad, 굽힐수록 커집니다.
    """
    v1 = np.asarray(b, dtype=float) - np.asarray(a, dtype=float)
    v2 = np.asarray(c, dtype=float) - np.asarray(b, dtype=float)
    denom = np.linalg.norm(v1) * np.linalg.norm(v2)
    if denom < 1e-9:  # 점이 겹치면(인식 실패 등) 0으로 처리
        return 0.0
    cos = np.dot(v1, v2) / denom
    # 부동소수점 오차로 1.0000001 같은 값이 나오면 arccos가 NaN이 되므로 clip
    return float(np.arccos(np.clip(cos, -1.0, 1.0)))


def finger_angles(landmarks: np.ndarray) -> dict[str, list[float]]:
    """(21, 3) 랜드마크 -> 손가락별 [MCP, PIP, DIP] 굽힘 각도(rad)."""
    lm = np.asarray(landmarks, dtype=float)
    if lm.shape != (21, 3):
        raise ValueError(f"landmarks shape must be (21, 3), got {lm.shape}")

    out: dict[str, list[float]] = {}
    for name, (j1, j2, j3, tip) in FINGERS.items():
        out[name] = [
            bend_angle(lm[WRIST], lm[j1], lm[j2]),  # 손가락 뿌리 관절
            bend_angle(lm[j1], lm[j2], lm[j3]),     # 가운데 마디
            bend_angle(lm[j2], lm[j3], lm[tip]),    # 끝 마디
        ]
    return out


def flatten(angles: dict[str, list[float]]) -> np.ndarray:
    """dict 형태를 15개짜리 벡터로 (thumb_1, thumb_2, ..., pinky_3 순서)."""
    return np.array([v for name in FINGERS for v in angles[name]], dtype=float)


ANGLE_NAMES: list[str] = [f"{name}_{i}" for name in FINGERS for i in (1, 2, 3)]


@dataclass
class EMA:
    """지수이동평균(Exponential Moving Average) 필터.

    트레이딩에서 가격 노이즈를 줄일 때 쓰는 그 EMA와 똑같아요.
      y_t = alpha * x_t + (1 - alpha) * y_{t-1}
    alpha가 작을수록 부드럽지만 반응이 늦어집니다(지연 vs 떨림 트레이드오프).
    """

    alpha: float = 0.3
    value: np.ndarray | None = field(default=None, init=False)

    def __post_init__(self) -> None:
        if not 0.0 < self.alpha <= 1.0:
            raise ValueError("alpha must be in (0, 1]")

    def update(self, x: np.ndarray) -> np.ndarray:
        x = np.asarray(x, dtype=float)
        self.value = x.copy() if self.value is None else self.alpha * x + (1 - self.alpha) * self.value
        return self.value

    def reset(self) -> None:
        self.value = None


def map_to_joint(angle: float, lower: float, upper: float, gain: float = 1.0, offset: float = 0.0) -> float:
    """사람 관절 각도를 로봇 관절 범위 [lower, upper] 안으로 변환.

    lower/upper 는 로봇 모델(URDF의 <limit>, MuJoCo의 joint range)에서 읽어 옵니다.
    gain/offset 은 사람과 로봇의 관절 가동 범위가 달라서 넣는 보정값이에요.
    """
    return float(np.clip(angle * gain + offset, lower, upper))
