"""
사람 손가락 각도(index_1 등) -> 로봇 관절 이름과 값으로 바꾸는 매핑.

매핑 규칙은 코드에 박지 않고 JSON 설정 파일(config/joint_map.dg5f_right.json)로 분리했어요.
  - 로봇 모델이 바뀌어도(DG-5F -> DG-4F 등) 코드 수정 없이 설정만 바꾸면 되고
  - 면접에서 "설정과 로직을 분리했다"고 설명하기 좋아요.
이 모듈도 MuJoCo/ROS에 의존하지 않아요. 관절 범위는 dict로 받습니다.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .core import ANGLE_NAMES, map_to_joint


@dataclass(frozen=True)
class JointRule:
    robot_joint: str     # 로봇 모델의 관절 이름
    human: str | None    # 사람 쪽 각도 이름 (예: "index_2"). None이면 고정값 사용
    gain: float = 1.0
    offset: float = 0.0


def load_rules(path: str | Path) -> list[JointRule]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    rules = []
    for item in data["joints"]:
        human = item.get("human")
        if human is not None and human not in ANGLE_NAMES:
            raise ValueError(f"알 수 없는 사람 각도 이름: {human!r}. 가능한 값: {ANGLE_NAMES}")
        rules.append(JointRule(item["robot_joint"], human, float(item.get("gain", 1.0)), float(item.get("offset", 0.0))))
    return rules


class JointMapper:
    def __init__(self, rules: list[JointRule], joint_ranges: dict[str, tuple[float, float]]) -> None:
        unknown = [r.robot_joint for r in rules if r.robot_joint not in joint_ranges]
        if unknown:
            raise ValueError(
                f"모델에 없는 관절 이름: {unknown}\n"
                f"모델의 관절 목록: {sorted(joint_ranges)}\n"
                "-> mujoco_inspect.py --list 결과를 보고 config/joint_map.dg5f_right.json 을 고쳐주세요."
            )
        self.rules = rules
        self.ranges = joint_ranges

    def apply(self, human_angles: dict[str, float]) -> dict[str, float]:
        """사람 각도 dict -> {로봇 관절 이름: 목표 각도(rad)}. 받은 값에 없는 각도는 건너뜀."""
        out: dict[str, float] = {}
        for r in self.rules:
            lo, hi = self.ranges[r.robot_joint]
            if r.human is None:                       # 고정 관절 (예: 아직 매핑 안 한 벌림 관절)
                out[r.robot_joint] = map_to_joint(0.0, lo, hi, offset=r.offset)
            elif r.human in human_angles:
                out[r.robot_joint] = map_to_joint(human_angles[r.human], lo, hi, r.gain, r.offset)
        return out
