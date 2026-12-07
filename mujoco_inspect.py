"""
3단계: 테솔로 로봇 손 모델을 MuJoCo로 열어서 관절 목록을 확인하고, 손가락을 천천히 움직여 봐요.

MuJoCo는 자체 형식(MJCF, .xml)과 URDF(.urdf)를 둘 다 읽을 수 있어요.
tesollo_model 저장소에서 DG-5F 모델 파일 경로를 찾아 넣어주세요.

실행 예 (macOS에서 3D 창을 띄우려면 python 대신 mjpython 으로 실행해야 해요):
    python   mujoco_inspect.py path/to/dg5f_right.xml --list   # 관절 목록만 출력 (창 없음)
    mjpython mujoco_inspect.py path/to/dg5f_right.xml          # 3D 창에서 손가락 움직이기
"""
from __future__ import annotations

import argparse
import time

import mujoco
import numpy as np


def list_joints(model: mujoco.MjModel) -> None:
    """관절 이름과 가동 범위 출력 -> 이 값으로 retarget.map_to_joint 의 lower/upper 를 채워요."""
    print(f"관절 {model.njnt}개, 액추에이터 {model.nu}개")
    for i in range(model.njnt):
        j = model.joint(i)
        lo, hi = model.jnt_range[i] if model.jnt_limited[i] else (-np.inf, np.inf)
        print(f"  [{i:2d}] {j.name:<28s} range = [{lo:+.3f}, {hi:+.3f}] rad")


def wave(model: mujoco.MjModel, data: mujoco.MjData) -> None:
    """모든 관절을 각자 가동 범위 안에서 사인파로 천천히 움직여요 (물리 계산 없이 자세만 보기)."""
    import mujoco.viewer  # 창이 필요할 때만 import

    lo = np.where(model.jnt_limited, model.jnt_range[:, 0], -0.5)
    hi = np.where(model.jnt_limited, model.jnt_range[:, 1], 0.5)
    qadr = model.jnt_qposadr  # 관절 i 의 값이 qpos 배열 어디에 있는지

    with mujoco.viewer.launch_passive(model, data) as viewer:
        t0 = time.time()
        while viewer.is_running():
            s = 0.5 * (1 + np.sin(time.time() - t0))  # 0~1 사이를 오가는 값
            data.qpos[qadr] = lo + s * (hi - lo)
            mujoco.mj_forward(model, data)  # 자세(qpos)로부터 위치를 계산 (시뮬레이션 진행 X)
            viewer.sync()
            time.sleep(1 / 60)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("model_path", help="DG-5F 모델 파일(.xml 또는 .urdf) 경로")
    parser.add_argument("--list", action="store_true", help="관절 목록만 출력하고 종료")
    args = parser.parse_args()

    model = mujoco.MjModel.from_xml_path(args.model_path)
    data = mujoco.MjData(model)
    list_joints(model)
    if not args.list:
        wave(model, data)


if __name__ == "__main__":
    main()
