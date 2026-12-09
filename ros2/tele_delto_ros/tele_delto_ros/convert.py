"""
ROS 2에 의존하지 않는 변환 로직.

UDP로 받은 사람 손가락 각도(index_1 등)를 테솔로 ROS 2 드라이버의 관절 이름(rj_dg_*)과 값으로 바꿔요.
이 파일은 rclpy를 import 하지 않아서 Mac이나 CI에서도 테스트할 수 있어요 (tests/test_ros_convert.py).
"""
from __future__ import annotations

import os
from pathlib import Path

# 테솔로 hand_command_bridge.py 가 기대하는 DG-5F 관절 이름 20개 (손가락 1~5 × 관절 1~4)
DG5F_ROS_JOINTS: list[str] = [f"rj_dg_{f}_{j}" for f in range(1, 6) for j in range(1, 5)]

# 노드에서는 범위를 넓게 둬요. 실제 관절 범위(URDF limit)로 자르는 일은 테솔로 브리지가 해줘요.
WIDE_RANGE: tuple[float, float] = (-3.2, 3.2)


def find_repo_root(start: str | os.PathLike) -> Path | None:
    """이 파일에서 위로 올라가며 tele-delto 저장소 루트(retarget/ 과 config/ 가 있는 곳)를 찾아요.

    colcon build --symlink-install 로 빌드하면 설치된 파일이 원본을 가리키는 링크라서,
    os.path.realpath 로 링크를 따라가면 저장소 안의 원래 위치가 나와요.
    """
    p = Path(os.path.realpath(start))
    for parent in [p, *p.parents]:
        if (parent / "retarget" / "mapping.py").is_file() and (parent / "config").is_dir():
            return parent
    return None


def to_joint_lists(human_angles: dict[str, float], mapper) -> tuple[list[str], list[float]]:
    """사람 각도 dict → JointState 에 넣을 (관절 이름 목록, 값 목록).

    mapper 는 retarget.JointMapper. 이름 순서는 항상 rj_dg_1_1 → rj_dg_5_4 로 고정해서
    ros2 topic echo 로 볼 때 읽기 쉽게 했어요.
    """
    targets = mapper.apply(human_angles)
    names = [n for n in DG5F_ROS_JOINTS if n in targets]
    return names, [float(targets[n]) for n in names]
