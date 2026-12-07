# 자주 쓰는 명령 모음.  사용법: make <이름>   (예: make demo)
PY      ?= .venv/bin/python
MJPY    ?= .venv/bin/mjpython
MODEL   ?= ../tesollo_model/dg5f/dg5f_right.xml
MAP     ?= config/joint_map.dg5f_right.json
UDP     ?= 127.0.0.1:9870

.PHONY: setup model test demo record analyze inspect view teleop send

setup:            ## 가상환경 + 패키지 + 손 모델 다운로드 + 테스트
	bash scripts/setup_mac.sh

model:            ## 테솔로 로봇 손 모델 받기 (프로젝트 폴더 옆에 tesollo_model 생성)
	@[ -d ../tesollo_model ] && git -C ../tesollo_model pull --ff-only \
	  || git clone --depth 1 https://github.com/tesollodelto/tesollo_model.git ../tesollo_model

test:             ## 단위 테스트
	$(PY) -m pytest -q

demo:             ## 1단계: 웹캠 손 추적
	$(PY) webcam_demo.py

record:           ## 2단계: data/run.csv 로 기록
	$(PY) webcam_demo.py --log data/run.csv

analyze:          ## 2단계: 기록 분석
	$(PY) analyze.py data/run.csv --joint index_2

inspect:          ## 3단계: 로봇 손 관절 목록
	$(PY) mujoco_inspect.py $(MODEL) --list

view:             ## 3단계: 로봇 손 3D 창 (macOS는 mjpython 필요)
	$(MJPY) mujoco_inspect.py $(MODEL)

teleop:           ## 4단계: 로봇 손 구동 (다른 터미널에서 make send)
	$(MJPY) teleop_mujoco.py $(MODEL) --map $(MAP) --udp $(UDP)

send:             ## 4단계: 웹캠 각도 전송
	$(PY) webcam_demo.py --udp $(UDP)
