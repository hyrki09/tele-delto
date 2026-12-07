"""
웹캠 프로세스 -> 시뮬레이터 프로세스로 손가락 각도를 보내는 UDP 통신.

왜 프로세스를 나눴나요?
  - macOS에서는 OpenCV 화면 창과 MuJoCo 3D 창(mjpython)을 한 프로세스에서 같이 띄우면
    둘 다 메인 스레드를 원해서 충돌하기 쉬워요.
  - 나누면 구조가 ROS 2의 publisher/subscriber와 똑같아져서,
    나중에 이 부분만 ROS 2 토픽으로 바꾸면 됩니다.

메시지 형식(JSON):
    {"seq": 12, "sent_ms": 1733560000123.4, "angles": {"index_1": 0.42, ...}}
"""
from __future__ import annotations

import json
import socket
import time
from dataclasses import dataclass


def parse_addr(addr: str) -> tuple[str, int]:
    """'127.0.0.1:9870' -> ('127.0.0.1', 9870)"""
    host, _, port = addr.rpartition(":")
    if not host or not port.isdigit():
        raise ValueError(f"주소 형식은 host:port 여야 해요. 받은 값: {addr!r}")
    return host, int(port)


class AngleSender:
    """각도 dict를 UDP로 보내요. UDP라서 받는 쪽이 꺼져 있어도 에러 없이 그냥 버려집니다."""

    def __init__(self, addr: str = "127.0.0.1:9870") -> None:
        self.addr = parse_addr(addr)
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.seq = 0

    def send(self, angles: dict[str, float]) -> None:
        self.seq += 1
        msg = {"seq": self.seq, "sent_ms": time.time() * 1000, "angles": angles}
        self.sock.sendto(json.dumps(msg).encode(), self.addr)

    def close(self) -> None:
        self.sock.close()


@dataclass
class Packet:
    seq: int
    sent_ms: float
    recv_ms: float
    angles: dict[str, float]

    @property
    def latency_ms(self) -> float:
        """보낸 시각 -> 받은 시각 (같은 컴퓨터 안에서만 의미 있음)"""
        return self.recv_ms - self.sent_ms


class AngleReceiver:
    """논블로킹 수신기. 쌓인 패킷 중 '가장 최신 것'만 돌려줘요 (오래된 자세는 버림)."""

    def __init__(self, addr: str = "127.0.0.1:9870") -> None:
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(parse_addr(addr))
        self.sock.setblocking(False)
        self.dropped = 0  # 최신 것만 쓰느라 건너뛴 패킷 수 (부하 지표)

    def latest(self) -> Packet | None:
        newest: Packet | None = None
        while True:
            try:
                raw, _ = self.sock.recvfrom(65535)
            except BlockingIOError:  # 더 읽을 게 없음
                return newest
            msg = json.loads(raw)
            if newest is not None:
                self.dropped += 1
            newest = Packet(msg["seq"], msg["sent_ms"], time.time() * 1000, msg["angles"])

    def close(self) -> None:
        self.sock.close()
