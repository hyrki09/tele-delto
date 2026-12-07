"""
1단계 데모: 웹캠으로 손을 추적하고 손가락 관절 각도를 실시간으로 보여주고 CSV로 기록해요.

실행 예:
    python webcam_demo.py                         # 화면에 표시만
    python webcam_demo.py --log data/run1.csv     # 원본 각도 + EMA 각도를 CSV로 기록
    python webcam_demo.py --udp 127.0.0.1:9870    # 각도를 teleop_mujoco.py 로 전송 (4단계)

키:  q = 종료,  s = 스크린샷 저장
"""
from __future__ import annotations

import argparse
import csv
import time
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np

from retarget import ANGLE_NAMES, EMA, AngleSender, finger_angles, flatten

BaseOptions = mp.tasks.BaseOptions
HandLandmarker = mp.tasks.vision.HandLandmarker
HandLandmarkerOptions = mp.tasks.vision.HandLandmarkerOptions
RunningMode = mp.tasks.vision.RunningMode
HAND_CONNECTIONS = mp.tasks.vision.HandLandmarksConnections.HAND_CONNECTIONS


def draw_hand(frame: np.ndarray, landmarks) -> None:
    """정규화 좌표(0~1) 랜드마크를 화면 픽셀 좌표로 바꿔 뼈대를 그린다."""
    h, w = frame.shape[:2]
    pts = [(int(p.x * w), int(p.y * h)) for p in landmarks]
    for c in HAND_CONNECTIONS:
        cv2.line(frame, pts[c.start], pts[c.end], (0, 200, 0), 2)
    for x, y in pts:
        cv2.circle(frame, (x, y), 4, (0, 0, 255), -1)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="models/hand_landmarker.task", help="MediaPipe 손 모델 파일 경로")
    parser.add_argument("--camera", type=int, default=0, help="카메라 번호 (내장 카메라는 보통 0)")
    parser.add_argument("--alpha", type=float, default=0.3, help="EMA 계수 (작을수록 부드럽고 느림)")
    parser.add_argument("--log", type=Path, default=None, help="CSV 기록 경로 (예: data/run1.csv)")
    parser.add_argument("--udp", default=None, help="각도를 보낼 주소 (예: 127.0.0.1:9870)")
    args = parser.parse_args()
    sender = AngleSender(args.udp) if args.udp else None

    if not Path(args.model).exists():
        raise SystemExit(f"모델 파일이 없어요: {args.model}\nREADME의 '모델 다운로드' 단계를 먼저 해주세요.")

    options = HandLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=args.model),
        running_mode=RunningMode.VIDEO,  # 연속 프레임 모드: 이전 프레임 추적 결과를 재사용해서 빠름
        num_hands=1,
    )

    cap = cv2.VideoCapture(args.camera)
    if not cap.isOpened():
        raise SystemExit("카메라를 열 수 없어요. macOS '시스템 설정 > 개인정보 보호 및 보안 > 카메라'에서 "
                         "터미널(또는 VS Code) 권한을 켜주세요.")

    ema = EMA(alpha=args.alpha)
    writer = log_file = None
    if args.log:
        args.log.parent.mkdir(parents=True, exist_ok=True)
        log_file = open(args.log, "w", newline="")
        writer = csv.writer(log_file)
        # 백테스팅 로그처럼: 시간, 원본 신호, 필터링된 신호
        writer.writerow(["t_ms"] + [f"raw_{n}" for n in ANGLE_NAMES] + [f"ema_{n}" for n in ANGLE_NAMES])

    t0 = time.monotonic()
    last_ts = -1
    fps = 0.0
    prev = time.monotonic()

    with HandLandmarker.create_from_options(options) as landmarker:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            frame = cv2.flip(frame, 1)  # 거울 모드 (내 손과 같은 방향으로 보이게)

            # VIDEO 모드는 타임스탬프(ms)가 반드시 계속 증가해야 해요
            ts = int((time.monotonic() - t0) * 1000)
            if ts <= last_ts:
                ts = last_ts + 1
            last_ts = ts

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)  # OpenCV는 BGR, MediaPipe는 RGB
            image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
            result = landmarker.detect_for_video(image, ts)

            if result.hand_landmarks:
                draw_hand(frame, result.hand_landmarks[0])

                # 각도 계산은 '월드 좌표'(미터 단위, 손 중심 3D)를 써요.
                # 화면 좌표(x, y는 0~1, z는 스케일이 다름)보다 실제 손 모양에 가까워서 각도가 정확해요.
                world = np.array([[p.x, p.y, p.z] for p in result.hand_world_landmarks[0]])
                raw = flatten(finger_angles(world))
                smooth = ema.update(raw)

                if writer:
                    writer.writerow([ts] + [f"{v:.5f}" for v in raw] + [f"{v:.5f}" for v in smooth])
                if sender:
                    sender.send(dict(zip(ANGLE_NAMES, map(float, smooth))))

                # 검지 3관절 각도를 도(degree)로 표시
                idx = np.degrees(smooth[3:6])
                cv2.putText(frame, f"index MCP/PIP/DIP: {idx[0]:5.1f} {idx[1]:5.1f} {idx[2]:5.1f} deg",
                            (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
            else:
                ema.reset()  # 손을 놓치면 필터 상태 초기화 (다시 잡았을 때 튀지 않게)

            now = time.monotonic()
            fps = 0.9 * fps + 0.1 * (1.0 / max(now - prev, 1e-6))  # FPS도 EMA로 부드럽게
            prev = now
            cv2.putText(frame, f"FPS {fps:4.1f}" + ("  REC" if writer else ""), (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)

            cv2.imshow("tele_delto - hand tracking", frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break
            if key == ord("s"):
                Path("screenshots").mkdir(exist_ok=True)
                cv2.imwrite(f"screenshots/{ts}.png", frame)

    cap.release()
    cv2.destroyAllWindows()
    if sender:
        sender.close()
    if log_file:
        log_file.close()
        print(f"기록 완료: {args.log}")


if __name__ == "__main__":
    main()
