#!/usr/bin/env bash
# Mac 개발 환경 한 번에 준비하기: 가상환경 -> 패키지 -> 손 모델 다운로드 -> 테스트
set -euo pipefail
cd "$(dirname "$0")/.."

# 1) Python 찾기 (MediaPipe 호환을 위해 3.10 이상)
#    macOS 기본 python3 는 3.9인 경우가 많아서, Homebrew로 설치한 버전을 먼저 찾아요.
if [ -z "${PYBIN:-}" ]; then
  for cand in python3.12 python3.13 python3.11 python3; do
    if command -v "$cand" >/dev/null 2>&1 && \
       "$cand" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)'; then
      PYBIN="$cand"; break
    fi
  done
fi
if [ -z "${PYBIN:-}" ]; then
  echo "Python 3.10 이상을 찾지 못했어요. 현재 python3: $(python3 --version 2>&1)"
  echo "-> brew install python@3.12  후 다시 make setup"
  exit 1
fi
echo "Python: $("$PYBIN" --version)"

# 2) 가상환경 + 패키지
#    예전에 낮은 버전 Python으로 만든 .venv 가 있으면 지우고 다시 만들어요.
if [ -x .venv/bin/python ] && ! .venv/bin/python -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)'; then
  echo "기존 .venv 의 Python 버전이 낮아서 다시 만들어요."
  rm -rf .venv
fi
[ -d .venv ] || "$PYBIN" -m venv .venv

# --prefer-binary : 미리 빌드된 파일(wheel)이 있는 버전을 우선 설치.
#                   최신 버전에 Mac용 wheel이 아직 없을 때 소스 빌드(아주 느리고 실패하기 쉬움)를 피해요.
# --retries/--timeout : 와이파이가 잠깐 끊겨도 바로 실패하지 않고 다시 시도
PIP_OPTS=(--prefer-binary --retries 10 --timeout 60)
echo "패키지 설치 중... (처음에는 3~10분 걸려요)"
.venv/bin/pip install --upgrade pip "${PIP_OPTS[@]}" -q
.venv/bin/pip uninstall -y -q opencv-python >/dev/null 2>&1 || true   # 예전 버전 requirements 의 잔여물 정리
# MediaPipe는 설치 정보에는 "macOS 11 이상"이라고 적혀 있지만, 버전에 따라 실제로는
# 더 높은 macOS가 필요해요 (예: 1.3.0은 macOS 15 이상). 그래서 macOS 버전에 맞춰 골라요.
# (각 wheel 안의 라이브러리를 직접 열어서 확인한 최소 macOS 버전 기준)
MACOS_MAJOR=$(sw_vers -productVersion 2>/dev/null | cut -d. -f1 || echo 0)
if   [ "$MACOS_MAJOR" -ge 15 ]; then MP_SPEC="mediapipe"          # 최신 버전
elif [ "$MACOS_MAJOR" -eq 14 ]; then MP_SPEC="mediapipe==1.2.3"   # macOS 14.0 이상에서 동작
elif [ "$MACOS_MAJOR" -eq 13 ]; then MP_SPEC="mediapipe==0.10.15" # macOS 13.0 이상에서 동작
elif [ "$MACOS_MAJOR" -eq 0 ];  then MP_SPEC="mediapipe"          # macOS가 아님 (Linux 등)
else
  echo "macOS $MACOS_MAJOR 에서 Python 3.12용으로 동작하는 MediaPipe를 찾지 못했어요. macOS 13 이상이 필요해요."
  exit 1
fi
echo "macOS $(sw_vers -productVersion 2>/dev/null || echo '-') -> $MP_SPEC"
.venv/bin/pip install -r requirements.txt "$MP_SPEC" "${PIP_OPTS[@]}" --progress-bar on
echo "패키지 설치 완료"

# 3) MediaPipe 손 모델 (약 7.5MB, git에는 올리지 않음)
MODEL=models/hand_landmarker.task
if [ ! -f "$MODEL" ]; then
  curl -fL --retry 5 -o "$MODEL" \
    https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/latest/hand_landmarker.task
fi
echo "손 모델: $MODEL"

# 4) 테스트
.venv/bin/python -m pytest -q
echo ""
echo "준비 완료! 다음:  source .venv/bin/activate  &&  make demo"
