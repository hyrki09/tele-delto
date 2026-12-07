"""
4단계: 웹캠에서 보낸 손가락 각도를 받아서 MuJoCo 속 로봇 손을 움직여요.

터미널 2개로 실행:
    # 터미널 1: 웹캠 -> 각도 계산 -> UDP 전송
    python webcam_demo.py --udp 127.0.0.1:9870

    # 터미널 2: UDP 수신 -> 관절 매핑 -> MuJoCo 화면 (macOS는 mjpython 필수)
    mjpython teleop_mujoco.py ../tesollo_model/dg5f/dg5f_right.xml --map config/joint_map.dg5f_right.json

화면 없이 테스트할 때:
    python teleop_mujoco.py ../tesollo_model/dg5f/dg5f_right.xml --map config/joint_map.dg5f_right.json --headless 5
"""
from __future__ import annotations

import argparse
import statistics
import time

import mujoco
import mujoco.viewer  # 3D 창 (macOS에서는 mjpython으로 실행해야 열림)

from retarget import AngleReceiver, JointMapper, load_rules


def joint_ranges(model: mujoco.MjModel) -> dict[str, tuple[float, float]]:
    """MuJoCo 모델에서 {관절 이름: (최소, 최대)} 추출. 범위가 없으면 ±pi로 둠."""
    out = {}
    for i in range(model.njnt):
        lo, hi = model.jnt_range[i] if model.jnt_limited[i] else (-3.1416, 3.1416)
        out[model.joint(i).name] = (float(lo), float(hi))
    return out


class Teleop:
    def __init__(self, model: mujoco.MjModel, mapper: JointMapper, receiver: AngleReceiver) -> None:
        self.model, self.data = model, mujoco.MjData(model)
        self.mapper, self.receiver = mapper, receiver
        # 관절 이름 -> qpos 배열 위치 (매 프레임 이름으로 찾지 않도록 미리 계산)
        self.qadr = {model.joint(i).name: int(model.jnt_qposadr[i]) for i in range(model.njnt)}
        self.latencies: list[float] = []
        self.frames = 0

    def step(self) -> bool:
        """새 패킷이 있으면 자세를 갱신하고 True를 돌려줘요."""
        pkt = self.receiver.latest()
        if pkt is None:
            return False
        for name, value in self.mapper.apply(pkt.angles).items():
            self.data.qpos[self.qadr[name]] = value
        mujoco.mj_forward(self.model, self.data)  # 자세만 반영 (물리 시뮬레이션은 다음 단계)
        self.latencies.append(pkt.latency_ms)
        self.frames += 1
        return True

    def report(self) -> str:
        if not self.latencies:
            return "받은 패킷이 없어요. webcam_demo.py --udp 가 실행 중인지 확인하세요."
        lat = sorted(self.latencies)
        p95 = lat[int(0.95 * (len(lat) - 1))]
        return (f"프레임 {self.frames}개 | 전송 지연 중앙값 {statistics.median(lat):.1f} ms, "
                f"p95 {p95:.1f} ms | 건너뛴 패킷 {self.receiver.dropped}개")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("model_path")
    parser.add_argument("--map", default="config/joint_map.dg5f_right.json", help="관절 매핑 설정 파일")
    parser.add_argument("--udp", default="127.0.0.1:9870", help="수신 주소")
    parser.add_argument("--headless", type=float, default=0.0, help="화면 없이 N초 실행 후 통계 출력")
    args = parser.parse_args()

    model = mujoco.MjModel.from_xml_path(args.model_path)
    mapper = JointMapper(load_rules(args.map), joint_ranges(model))
    receiver = AngleReceiver(args.udp)
    teleop = Teleop(model, mapper, receiver)
    print(f"수신 대기 중: {args.udp}  (관절 {len(mapper.rules)}개 매핑)")

    try:
        if args.headless > 0:
            end = time.time() + args.headless
            while time.time() < end:
                teleop.step()
                time.sleep(0.005)
        else:
            with mujoco.viewer.launch_passive(teleop.model, teleop.data) as viewer:
                while viewer.is_running():
                    if teleop.step():
                        viewer.sync()
                    time.sleep(0.002)
    except KeyboardInterrupt:
        print('\n종료합니다.')
    finally:
        print(teleop.report())
        receiver.close()


if __name__ == "__main__":
    main()
