"""ROS 2 노드의 변환 로직 테스트 (rclpy 없이 실행됨 → Mac, CI 에서도 동작)."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ros2" / "tele_delto_ros"))

from tele_delto_ros.convert import DG5F_ROS_JOINTS, WIDE_RANGE, find_repo_root, to_joint_lists  # noqa: E402

from retarget import JointMapper, load_rules  # noqa: E402


@pytest.fixture
def mapper():
    rules = load_rules(ROOT / "config" / "joint_map.dg5f_right.ros.json")
    return JointMapper(rules, {n: WIDE_RANGE for n in DG5F_ROS_JOINTS})


def test_find_repo_root_from_package_file():
    convert_py = ROOT / "ros2" / "tele_delto_ros" / "tele_delto_ros" / "convert.py"
    assert find_repo_root(convert_py) == ROOT


def test_find_repo_root_returns_none_outside_repo(tmp_path):
    assert find_repo_root(tmp_path) is None


def test_joint_names_are_dg5f_ros_names_in_fixed_order(mapper):
    names, positions = to_joint_lists({"index_1": 0.5, "index_2": 0.3}, mapper)
    assert all(n.startswith("rj_dg_") for n in names)
    assert names == [n for n in DG5F_ROS_JOINTS if n in names]   # rj_dg_1_1 → rj_dg_5_4 순서
    assert len(names) == len(positions)


def test_index_finger_maps_to_rj_dg_2_x(mapper):
    names, positions = to_joint_lists({"index_1": 0.5, "index_2": 0.3, "index_3": 0.2}, mapper)
    got = dict(zip(names, positions))
    assert got["rj_dg_2_2"] == pytest.approx(0.5)
    assert got["rj_dg_2_3"] == pytest.approx(0.3)
    assert got["rj_dg_2_4"] == pytest.approx(0.2)


def test_fixed_joints_are_always_sent(mapper):
    # 사람 각도가 하나도 없어도, human=null 인 고정 관절(벌림 등)은 offset 값으로 발행됨
    names, _ = to_joint_lists({}, mapper)
    assert "rj_dg_2_1" in names and "rj_dg_5_1" in names
