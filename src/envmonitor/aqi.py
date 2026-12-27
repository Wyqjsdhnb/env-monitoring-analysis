"""空气质量指数（AQI）计算。

参考《环境空气质量指数（AQI）技术规定（试行）》HJ 633-2012 的分段线性插值方法。
本项目使用日均浓度进行教学演示，其中 O3 采用 8 小时滑动平均的限值。
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .config import POLLUTANTS, POLLUTANT_LABELS

# (浓度下限, 浓度上限, IAQI 下限, IAQI 上限)
BREAKPOINTS = {
    "pm25": [
        (0, 35, 0, 50),
        (35, 75, 50, 100),
        (75, 115, 100, 150),
        (115, 150, 150, 200),
        (150, 250, 200, 300),
        (250, 350, 300, 400),
        (350, 500, 400, 500),
    ],
    "pm10": [
        (0, 50, 0, 50),
        (50, 150, 50, 100),
        (150, 250, 100, 150),
        (250, 350, 150, 200),
        (350, 420, 200, 300),
        (420, 500, 300, 400),
        (500, 600, 400, 500),
    ],
    "so2": [
        (0, 50, 0, 50),
        (50, 150, 50, 100),
        (150, 475, 100, 150),
        (475, 800, 150, 200),
        (800, 1600, 200, 300),
        (1600, 2100, 300, 400),
        (2100, 2620, 400, 500),
    ],
    "no2": [
        (0, 40, 0, 50),
        (40, 80, 50, 100),
        (80, 180, 100, 150),
        (180, 280, 150, 200),
        (280, 565, 200, 300),
        (565, 750, 300, 400),
        (750, 940, 400, 500),
    ],
    "co": [
        (0, 2, 0, 50),
        (2, 4, 50, 100),
        (4, 14, 100, 150),
        (14, 24, 150, 200),
        (24, 36, 200, 300),
        (36, 48, 300, 400),
        (48, 60, 400, 500),
    ],
    "o3": [
        (0, 100, 0, 50),
        (100, 160, 50, 100),
        (160, 215, 100, 150),
        (215, 265, 150, 200),
        (265, 800, 200, 300),
    ],
}

AQI_LEVELS = ["优", "良", "轻度污染", "中度污染", "重度污染", "严重污染"]
AQI_LEVEL_COLORS = {
    "优": "#00e400",
    "良": "#ffff00",
    "轻度污染": "#ff7e00",
    "中度污染": "#ff0000",
    "重度污染": "#99004c",
    "严重污染": "#7e0023",
}


def iaqi_series(values, pollutant: str) -> np.ndarray:
    """把某一污染物的浓度序列换算为 IAQI（Air Quality Sub-Index）。"""
    arr = np.asarray(values, dtype="float64")
    result = np.full(arr.shape, np.nan, dtype="float64")
    points = BREAKPOINTS[pollutant]

    for index, (c_low, c_high, i_low, i_high) in enumerate(points):
        if index < len(points) - 1:
            mask = (arr >= c_low) & (arr < c_high)
        else:
            mask = (arr >= c_low) & (arr <= c_high)
        result[mask] = (i_high - i_low) / (c_high - c_low) * (arr[mask] - c_low) + i_low

    # 超出最高限值按标准上限计；负数视为无效
    top_concentration, top_iaqi = points[-1][1], points[-1][3]
    result[arr > top_concentration] = top_iaqi
    result[arr < 0] = np.nan

    # HJ 633-2012 要求 IAQI 结果进位取整
    return np.ceil(result)


def aqi_level(aqi: float) -> str:
    """根据 AQI 数值返回空气质量等级。"""
    if pd.isna(aqi):
        return "未知"
    if aqi <= 50:
        return "优"
    if aqi <= 100:
        return "良"
    if aqi <= 150:
        return "轻度污染"
    if aqi <= 200:
        return "中度污染"
    if aqi <= 300:
        return "重度污染"
    return "严重污染"


def add_aqi(df: pd.DataFrame) -> pd.DataFrame:
    """给逐日数据增加 aqi、primary_pollutant、aqi_level 三列。"""
    result = df.copy()
    iaqi_frame = pd.DataFrame(
        {pollutant: iaqi_series(result[pollutant].to_numpy(), pollutant) for pollutant in POLLUTANTS},
        index=result.index,
    )

    result["aqi"] = iaqi_frame.max(axis=1)
    labels = np.array([POLLUTANT_LABELS[p] for p in POLLUTANTS])
    primary = labels[iaqi_frame.to_numpy().argmax(axis=1)]
    # AQI 不超过 50 时按标准不判定首要污染物
    result["primary_pollutant"] = np.where(result["aqi"] > 50, primary, "无")
    result["aqi_level"] = result["aqi"].map(aqi_level)
    return result
