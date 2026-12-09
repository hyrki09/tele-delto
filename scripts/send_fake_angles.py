"""
웹캠 없이 UDP 연결을 시험하는 가짜 송신기.

검지~새끼가 4초 주기로 쥐었다 펴지는 각도를 30Hz로 보내요 (테솔로 fake_target 과 비슷한 움직임).
numpy 와 이 저장소의 retarget/ 만 있으면 돼서, Mac 에서도 VM 에서도 실행할 수 있어요.

    python3 scripts/send_fake_angles.py                       # 같은 컴퓨터(127.0.0.1:9870)로 보내기
    python3 scripts/send_fake_angles.py --udp 192.168.64.5:9870   # Mac → VM 으로 보내기
"""
import argparse
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from retarget import ANGLE_NAMES, AngleSender  # noqa: E402

parser = argparse.ArgumentParser()
parser.add_argument("--udp", default="127.0.0.1:9870", help="받는 쪽 주소 host:port")
parser.add_argument("--seconds", type=float, default=0, help="0이면 Ctrl+C 할 때까지")
args = parser.parse_args()

sender = AngleSender(args.udp)
t0 = time.time()
print(f"{args.udp} 로 가짜 손 각도 전송 중 (Ctrl+C 로 종료)")
try:
    while args.seconds == 0 or time.time() - t0 < args.seconds:
        t = time.time() - t0
        q = 0.45 * (1 - math.cos(2 * math.pi * 0.25 * t))        # 0 ~ 0.9 rad, 4초 주기
        angles = {n: (q if not n.startswith("thumb") else 0.0) for n in ANGLE_NAMES}
        sender.send(angles)
        time.sleep(1 / 30)
except KeyboardInterrupt:
    pass
finally:
    sender.close()
    print(f"보낸 패킷: {sender.seq}개")
