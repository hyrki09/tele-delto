"""config/ 의 매핑 파일이 DG-5F 관절 이름과 맞는지 검사 (MuJoCo 없이 실행)."""
from pathlib import Path

import pytest

from retarget import JointMapper, load_rules

ROOT = Path(__file__).resolve().parents[1]

# tesollo_model/dg5f/dg5f_right.xml 의 관절 이름 (mujoco_inspect.py --list 결과)
DG5F_MUJOCO = [f"joint_{f}_{j}" for f in range(1, 6) for j in range(1, 5)]
# ROS 2 드라이버(dg5f_driver)의 관절 이름 (테솔로 튜토리얼 hand_command_bridge.py 기준)
DG5F_ROS = [f"rj_dg_{f}_{j}" for f in range(1, 6) for j in range(1, 5)]


@pytest.mark.parametrize("filename, names", [
    ("joint_map.dg5f_right.json", DG5F_MUJOCO),
    ("joint_map.dg5f_right.ros.json", DG5F_ROS),
])
def test_dg5f_config_matches_model(filename, names):
    rules = load_rules(ROOT / "config" / filename)
    ranges = {n: (-3.2, 3.2) for n in names}
    mapper = JointMapper(rules, ranges)                      # 이름이 틀리면 여기서 ValueError
    assert sorted(r.robot_joint for r in rules) == sorted(names)  # 20개 관절을 빠짐없이 한 번씩
    out = mapper.apply({"index_1": 0.5})
    assert set(out) >= {names[5]}                             # 검지 뿌리 관절(_2_2)이 움직임
