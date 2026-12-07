"""매핑과 UDP 통신 단위 테스트 (MuJoCo/웹캠 불필요)."""
import json
import time

import pytest

from retarget import AngleReceiver, AngleSender, JointMapper, JointRule, load_rules
from retarget.transport import parse_addr

RANGES = {"j_mcp": (0.0, 1.5), "j_pip": (0.0, 1.2), "j_spread": (-0.3, 0.3)}


def test_mapper_applies_gain_and_clips():
    rules = [JointRule("j_mcp", "index_1", gain=2.0), JointRule("j_pip", "index_2")]
    out = JointMapper(rules, RANGES).apply({"index_1": 0.5, "index_2": 5.0})
    assert out["j_mcp"] == pytest.approx(1.0)
    assert out["j_pip"] == pytest.approx(1.2)  # 범위 최댓값으로 잘림


def test_fixed_joint_uses_offset():
    out = JointMapper([JointRule("j_spread", None, offset=0.1)], RANGES).apply({})
    assert out["j_spread"] == pytest.approx(0.1)


def test_unknown_robot_joint_lists_available():
    with pytest.raises(ValueError, match="모델의 관절 목록"):
        JointMapper([JointRule("nope", "index_1")], RANGES)


def test_load_rules_rejects_bad_human_name(tmp_path):
    p = tmp_path / "map.json"
    p.write_text(json.dumps({"joints": [{"robot_joint": "j_mcp", "human": "index_9"}]}))
    with pytest.raises(ValueError):
        load_rules(p)


def test_parse_addr():
    assert parse_addr("127.0.0.1:9870") == ("127.0.0.1", 9870)
    with pytest.raises(ValueError):
        parse_addr("localhost")


def test_udp_roundtrip_returns_latest_only():
    addr = "127.0.0.1:19871"
    rx, tx = AngleReceiver(addr), AngleSender(addr)
    try:
        for v in (0.1, 0.2, 0.3):
            tx.send({"index_1": v})
        time.sleep(0.05)
        pkt = rx.latest()
        assert pkt is not None and pkt.angles["index_1"] == pytest.approx(0.3)
        assert rx.dropped == 2          # 앞의 두 개는 건너뜀
        assert pkt.latency_ms >= 0
        assert rx.latest() is None      # 더 받을 게 없음
    finally:
        rx.close()
        tx.close()
