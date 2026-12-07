"""웹캠 없이 돌아가는 핵심 로직 단위 테스트.  실행: python -m pytest -q"""
import numpy as np
import pytest

from retarget import EMA, bend_angle, finger_angles, flatten, map_to_joint


def test_straight_finger_is_zero():
    # 일직선 위의 세 점 -> 굽힘 0
    assert bend_angle(np.array([0, 0, 0]), np.array([0, 1, 0]), np.array([0, 2, 0])) == pytest.approx(0.0)


def test_right_angle_is_half_pi():
    # 90도로 꺾인 세 점 -> pi/2
    assert bend_angle(np.array([0, 0, 0]), np.array([0, 1, 0]), np.array([1, 1, 0])) == pytest.approx(np.pi / 2)


def test_overlapping_points_do_not_crash():
    p = np.array([1.0, 1.0, 1.0])
    assert bend_angle(p, p, p) == 0.0


def test_open_hand_all_angles_near_zero():
    # 손목(0)과 손가락 관절들을 모두 y축 위에 일직선으로 둔 '쫙 편 손'
    lm = np.zeros((21, 3))
    for k, start in enumerate([1, 5, 9, 13, 17]):
        for j in range(4):
            lm[start + j] = [k * 0.02, 0.05 + 0.03 * j, 0.0]
        lm[start] = [k * 0.02, 0.05, 0.0]
    # 손목은 각 손가락 MCP의 바로 아래쪽이 아니므로 뿌리 관절은 약간 각도가 생길 수 있어요.
    angles = flatten(finger_angles(lm))
    pip_dip = angles.reshape(5, 3)[:, 1:]
    assert np.allclose(pip_dip, 0.0, atol=1e-9)


def test_wrong_shape_raises():
    with pytest.raises(ValueError):
        finger_angles(np.zeros((20, 3)))


def test_ema_smooths_step():
    f = EMA(alpha=0.5)
    assert f.update([0.0])[0] == 0.0
    assert f.update([1.0])[0] == pytest.approx(0.5)
    assert f.update([1.0])[0] == pytest.approx(0.75)


def test_ema_rejects_bad_alpha():
    with pytest.raises(ValueError):
        EMA(alpha=0.0)


def test_map_to_joint_clips():
    assert map_to_joint(3.0, -0.5, 1.5) == 1.5
    assert map_to_joint(-3.0, -0.5, 1.5) == -0.5
    assert map_to_joint(0.5, -0.5, 1.5, gain=2.0) == pytest.approx(1.0)
