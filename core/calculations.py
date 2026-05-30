# -*- coding: utf-8 -*-
"""
导线测量核心计算逻辑（与界面无关）。

包含：2C、平均方向、水平距离、角度闭合、坐标推算与平差。
"""

import math

from core.angle_utils import AngleUtils


class TwoCResult(object):
    """2C 检验与平均方向结果。"""

    def __init__(
        self,
        left_deg,
        right_deg,
        two_c_deg,
        formula_note,
        avg_direction_deg,
    ):
        self.left_deg = left_deg
        self.right_deg = right_deg
        self.two_c_deg = two_c_deg          # 十进制度，用于 DMS 显示
        self.two_c_sec = AngleUtils.deg_to_sec(two_c_deg)
        self.formula_note = formula_note
        self.avg_direction_deg = avg_direction_deg


class HorizontalDistResult(object):
    """水平距离计算结果。"""

    def __init__(self, slope_dist, vertical_angle_deg, horizontal_dist):
        self.slope_dist = slope_dist
        self.vertical_angle_deg = vertical_angle_deg
        self.horizontal_dist = horizontal_dist


class AngleClosureResult(object):
    """角度闭合与平差结果。"""

    def __init__(
        self,
        angles_deg,
        n,
        sum_beta_deg,
        theoretical_sum_deg,
        f_beta_deg,
        f_beta_sec,
        allowed_sec,
        is_exceeded,
        v_beta_deg_each,
        v_beta_sec_each,
        adjusted_angles_deg,
    ):
        self.angles_deg = angles_deg
        self.n = n
        self.sum_beta_deg = sum_beta_deg
        self.theoretical_sum_deg = theoretical_sum_deg
        self.f_beta_deg = f_beta_deg
        self.f_beta_sec = f_beta_sec
        self.allowed_sec = allowed_sec
        self.is_exceeded = is_exceeded
        self.v_beta_deg_each = v_beta_deg_each
        self.v_beta_sec_each = v_beta_sec_each
        self.v_beta_sec = [v_beta_sec_each] * n
        self.adjusted_angles_deg = adjusted_angles_deg


class TraverseLeg(object):
    """导线单边成果。"""

    def __init__(
        self,
        station,
        interior_angle_deg,
        distance,
        azimuth_deg=0.0,
        delta_x=0.0,
        delta_y=0.0,
        v_delta_x=0.0,
        v_delta_y=0.0,
        adj_delta_x=0.0,
        adj_delta_y=0.0,
    ):
        self.station = station
        self.interior_angle_deg = interior_angle_deg
        self.distance = distance
        self.azimuth_deg = azimuth_deg
        self.delta_x = delta_x
        self.delta_y = delta_y
        self.v_delta_x = v_delta_x
        self.v_delta_y = v_delta_y
        self.adj_delta_x = adj_delta_x
        self.adj_delta_y = adj_delta_y


class CoordinateResult(object):
    """坐标推算与长度闭合差成果。"""

    def __init__(self, legs, fx, fy, f, sum_d, k, is_length_closure_ok):
        self.legs = legs
        self.fx = fx
        self.fy = fy
        self.f = f
        self.sum_d = sum_d
        self.k = k
        self.is_length_closure_ok = is_length_closure_ok


def compute_2c(left_deg, right_deg):
    """
    2C = 盘左 - 盘右 ± 180°（自动选取 |2C| 最小的组合）。
    平均方向 = 盘左 - 2C/2。
    """
    diff1 = left_deg - right_deg
    diff2 = left_deg - (right_deg + 180.0)
    diff3 = left_deg - (right_deg - 180.0)
    candidates = [
        (diff1, u"\u76d8\u5de6 - \u76d8\u53f3"),
        (diff2, u"\u76d8\u5de6 - (\u76d8\u53f3 + 180\xb0)"),
        (diff3, u"\u76d8\u5de6 - (\u76d8\u53f3 - 180\xb0)"),
    ]
    best = min(candidates, key=lambda x: abs(x[0]))
    two_c_deg = best[0]
    avg_direction = AngleUtils.normalize_azimuth(left_deg - two_c_deg / 2.0)

    return TwoCResult(
        left_deg=left_deg,
        right_deg=right_deg,
        two_c_deg=two_c_deg,
        formula_note=best[1],
        avg_direction_deg=avg_direction,
    )


def compute_horizontal_distance(slope_dist, vertical_angle_deg):
    """水平距离 D = S * cos(竖直角)。"""
    rad = math.radians(vertical_angle_deg)
    d = slope_dist * math.cos(rad)
    return HorizontalDistResult(
        slope_dist=slope_dist,
        vertical_angle_deg=vertical_angle_deg,
        horizontal_dist=d,
    )


def compute_angle_closure(angles_deg, tolerance_coef=40.0):
    """
    fβ = Σβ - (n-2)*180°；允许 ±40√n 秒；Vβ = -fβ/n。
    """
    n = len(angles_deg)
    if n < 3:
        raise ValueError(u"\u5185\u89d2\u4e2a\u6570\u81f3\u5c11\u4e3a 3")

    sum_beta = sum(angles_deg)
    theoretical = (n - 2) * 180.0
    f_beta_deg = sum_beta - theoretical
    f_beta_sec = AngleUtils.deg_to_sec(f_beta_deg)
    allowed_sec = tolerance_coef * math.sqrt(n)
    is_exceeded = abs(f_beta_sec) > allowed_sec

    v_beta_sec_each = -f_beta_sec / n
    v_beta_deg_each = AngleUtils.sec_to_decimal(v_beta_sec_each)
    adjusted = [a + v_beta_deg_each for a in angles_deg]

    return AngleClosureResult(
        angles_deg=list(angles_deg),
        n=n,
        sum_beta_deg=sum_beta,
        theoretical_sum_deg=theoretical,
        f_beta_deg=f_beta_deg,
        f_beta_sec=f_beta_sec,
        allowed_sec=allowed_sec,
        is_exceeded=is_exceeded,
        v_beta_deg_each=v_beta_deg_each,
        v_beta_sec_each=v_beta_sec_each,
        adjusted_angles_deg=adjusted,
    )


def compute_azimuths_from_angles(start_azimuth_deg, interior_angles_deg):
    """坐标方位角推算：α_i = α_{i-1} + β_i - 180°。"""
    azimuths = []
    current = AngleUtils.normalize_azimuth(start_azimuth_deg)
    azimuths.append(current)
    for i in range(1, len(interior_angles_deg)):
        beta = interior_angles_deg[i]
        current = AngleUtils.normalize_azimuth(current + beta - 180.0)
        azimuths.append(current)
    return azimuths


def compute_coordinate_traverse(
    start_azimuth_deg,
    interior_angles_deg,
    distances,
    length_tolerance_k=None,
):
    """
    坐标推算、fx/fy/f/K，按边长比例分配 VΔX、VΔY。
    """
    if len(interior_angles_deg) != len(distances):
        raise ValueError(u"\u5185\u89d2\u4e2a\u6570\u4e0e\u8fb9\u957f\u4e2a\u6570\u987b\u4e00\u81f4")

    n = len(distances)
    azimuths = compute_azimuths_from_angles(start_azimuth_deg, interior_angles_deg)
    legs = []
    sum_dx = 0.0
    sum_dy = 0.0

    for i in range(n):
        alpha = azimuths[i]
        dist = distances[i]
        rad = math.radians(alpha)
        dx = dist * math.cos(rad)
        dy = dist * math.sin(rad)
        legs.append(
            TraverseLeg(
                station=str(i + 1),
                interior_angle_deg=interior_angles_deg[i],
                distance=dist,
                azimuth_deg=alpha,
                delta_x=dx,
                delta_y=dy,
            )
        )
        sum_dx += dx
        sum_dy += dy

    fx = sum_dx
    fy = sum_dy
    f = math.hypot(fx, fy)
    sum_d = sum(distances)
    k = f / sum_d if sum_d > 1e-12 else 0.0

    if sum_d > 1e-12:
        for leg in legs:
            leg.v_delta_x = -fx * leg.distance / sum_d
            leg.v_delta_y = -fy * leg.distance / sum_d
            leg.adj_delta_x = leg.delta_x + leg.v_delta_x
            leg.adj_delta_y = leg.delta_y + leg.v_delta_y

    is_ok = True
    if length_tolerance_k is not None and sum_d > 0:
        is_ok = k <= length_tolerance_k

    return CoordinateResult(
        legs=legs,
        fx=fx,
        fy=fy,
        f=f,
        sum_d=sum_d,
        k=k,
        is_length_closure_ok=is_ok,
    )
