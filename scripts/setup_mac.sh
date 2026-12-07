#!/usr/bin/env bash
# Mac 개발 환경 한 번에 준비하기: 가상환경 -> 패키지 -> 손 모델 다운로드 -> 테스트
set -euo pipefail
cd "$(dirname "$0")/.."

# 1) Python 버전 확인 (MediaPipe 호환을 위해 3.10 이상)
PYBIN="${PYBIN:-python3}"
if ! "$PYBIN" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)'; then
  echo "Python 3.10 이상이 필요해요. 현재: $("$PYBIN" --version)"
  echo "-> brew install python@3.12  후  PYBIN=python3.12 make setup"
  exit 1
fi
echo "Python: $("$PYBIN" --version)"

# 2) 가상환경 + 패키지
[ -d .venv ] || "$PYBIN" -m venv .venv
.venv/bin/pip install --upgrade pip -q
.venv/bin/pip install -r requirements.txt -q
echo "패키지 설치 완료"

# 3) MediaPipe 손 모델 (약 7.5MB, git에는 올리지 않음)
MODEL=models/hand_landmarker.task
if [ ! -f "$MODEL" ]; then
  curl -fL -o "$MODEL" \
    https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/latest/hand_landmarker.task
fi
echo "손 모델: $MODEL"

# 4) 매핑 설정 파일 준비
[ -f config/joint_map.json ] || cp config/joint_map.example.json config/joint_map.json

# 5) 테스트
.venv/bin/python -m pytest -q
echo ""
echo "준비 완료! 다음:  source .venv/bin/activate  &&  make demo"
