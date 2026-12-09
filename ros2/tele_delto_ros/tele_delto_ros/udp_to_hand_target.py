"""
udp_to_hand_target 노드

Mac 의 webcam_demo.py 가 UDP로 보낸 손가락 각도를 받아서,
테솔로 튜토리얼의 hand_command_bridge 가 듣는 /hand_target 토픽(sensor_msgs/JointState)으로 발행해요.
테솔로 튜토리얼에서 fake_target 이 하던 자리를 실제 사람 손 입력으로 대체하는 노드예요.

    [Mac] webcam_demo.py --udp <VM IP>:9870
            │ UDP (JSON: {"angles": {"index_1": 0.42, ...}})
            ▼
    [VM]  udp_to_hand_target ──/hand_target──▶ hand_command_bridge ──▶ dg5f_right_controller

실행:  ros2 run tele_delto_ros udp_to_hand_target
"""
from __future__ import annotations

import sys
from pathlib import Path

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from sensor_msgs.msg import JointState

from .convert import DG5F_ROS_JOINTS, WIDE_RANGE, find_repo_root, to_joint_lists


class UdpToHandTarget(Node):
    def __init__(self) -> None:
        super().__init__("udp_to_hand_target")

        # ── 파라미터 (application.yml 설정값 같은 것. 실행할 때 -p 이름:=값 으로 바꿀 수 있어요) ──
        self.declare_parameter("udp_addr", "0.0.0.0:9870")  # 0.0.0.0 = 이 VM의 모든 네트워크에서 받기
        self.declare_parameter("rate_hz", 60.0)              # 발행 확인 주기 (웹캠은 보통 30fps)
        self.declare_parameter("repo_root", "")              # 비우면 자동으로 찾음
        self.declare_parameter("map_file", "")               # 비우면 config/joint_map.dg5f_right.ros.json

        udp_addr = self.get_parameter("udp_addr").value
        rate_hz = float(self.get_parameter("rate_hz").value)

        # ── tele-delto 저장소의 retarget/ 코드를 그대로 재사용 ──
        repo_param = self.get_parameter("repo_root").value
        repo = Path(repo_param) if repo_param else find_repo_root(__file__)
        if repo is None or not (repo / "retarget").is_dir():
            raise RuntimeError(
                "tele-delto 저장소를 찾지 못했어요. --symlink-install 로 빌드했는지 확인하거나 "
                "-p repo_root:=/home/<사용자>/tele-delto 로 직접 지정하세요."
            )
        sys.path.insert(0, str(repo))
        from retarget import AngleReceiver, JointMapper, load_rules  # noqa: E402 (경로를 넣은 뒤 import)

        map_file = self.get_parameter("map_file").value or str(repo / "config" / "joint_map.dg5f_right.ros.json")
        ranges = {name: WIDE_RANGE for name in DG5F_ROS_JOINTS}
        self.mapper = JointMapper(load_rules(map_file), ranges)
        self.receiver = AngleReceiver(udp_addr)

        # 'hand_target' (앞에 / 없음) = 네임스페이스가 없으면 /hand_target. 브리지가 듣는 토픽이에요.
        self.pub = self.create_publisher(JointState, "hand_target", 10)
        self.create_timer(1.0 / rate_hz, self.on_timer)
        self.create_timer(5.0, self.report)

        self.n_published = 0
        self.dropped_seen = 0
        self.get_logger().info(f"UDP {udp_addr} 수신 대기 → /hand_target 발행 (매핑: {Path(map_file).name})")

    def on_timer(self) -> None:
        """쌓인 UDP 패킷 중 가장 최신 것만 꺼내서 JointState 로 발행"""
        pkt = self.receiver.latest()
        if pkt is None:
            return
        names, positions = to_joint_lists(pkt.angles, self.mapper)
        msg = JointState()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.name = names
        msg.position = positions
        self.pub.publish(msg)
        self.n_published += 1

    def report(self) -> None:
        """5초마다 상태를 알려줘요 (입력이 오는지, 몇 Hz로 발행하는지)"""
        if self.n_published == 0:
            self.get_logger().warn("아직 UDP 입력이 없어요. Mac에서: webcam_demo.py --udp <이 VM의 IP>:9870")
        else:
            dropped = self.receiver.dropped - self.dropped_seen
            self.get_logger().info(f"최근 5초: {self.n_published / 5:.1f} Hz 발행, 건너뛴 패킷 {dropped}개")
        self.dropped_seen = self.receiver.dropped
        self.n_published = 0


def main() -> None:
    rclpy.init()
    node = UdpToHandTarget()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):  # Ctrl+C 를 정상 종료로 처리
        pass
    finally:
        node.receiver.close()
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
