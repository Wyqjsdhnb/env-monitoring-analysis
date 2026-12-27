"""生成可复现的环境监测模拟数据。

数据包含三个站点、2024 年全年逐日记录，并故意注入缺失值、异常值、
重复记录、站点名称空格和少量格式不一致的数据，用来演示数据清洗流程。
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .config import DATA_RAW, STATIONS

SEED = 2025008732

# 站点相对污染水平：工业区最高，郊区最低
STATION_FACTORS = {"城区站": 1.00, "郊区站": 0.78, "工业区站": 1.18}
# 工业区额外抬升 SO2、NO2、CO
INDUSTRIAL_BOOST = {"城区站": 0.0, "郊区站": 0.0, "工业区站": 1.0}

POLLUTANT_COLUMNS = ["pm25", "pm10", "so2", "no2", "co", "o3"]
ENV_COLUMNS = ["temperature", "humidity", "wind_speed"]


def _station_frame(station: str, dates: pd.DatetimeIndex, rng: np.random.Generator) -> pd.DataFrame:
    """按站点生成一年的逐日监测数据。"""
    n = len(dates)
    doy = dates.dayofyear.to_numpy()
    # 冬季因子：1 月附近接近 1，7 月附近接近 0
    winter = (np.cos(2 * np.pi * (doy - 15) / 365.0) + 1.0) / 2.0
    summer = 1.0 - winter
    factor = STATION_FACTORS[station]
    industrial = INDUSTRIAL_BOOST[station]

    # PM2.5 / PM10：冬季高、夏季低，并叠加若干污染过程
    pm25 = (28.0 + 48.0 * winter) * factor * (0.85 + 0.30 * rng.random(n)) + rng.normal(0, 4.0, n)
    episodes = rng.choice(n, size=14, replace=False)
    pm25[episodes] += (40.0 + 70.0 * winter[episodes]) * factor
    pm25 = np.clip(pm25, 5.0, None)
    pm10 = pm25 * 1.55 + 18.0 + 10.0 * factor + rng.normal(0, 6.0, n)

    # 气态污染物：SO2/NO2/CO 冬季略高，工业区更高
    so2 = (6.0 + 8.0 * winter + 10.0 * industrial) * (0.9 + 0.2 * rng.random(n)) + rng.normal(0, 1.5, n)
    no2 = (18.0 + 14.0 * winter + 8.0 * factor) * (0.9 + 0.2 * rng.random(n)) + rng.normal(0, 3.0, n)
    co = (0.45 + 0.35 * winter + 0.25 * industrial) * (0.9 + 0.2 * rng.random(n)) + rng.normal(0, 0.05, n)

    # 臭氧：夏季高、冬季低，并与 PM2.5 呈一定负相关
    o3 = 55.0 + 70.0 * summer - 0.25 * pm25 + rng.normal(0, 8.0, n)

    # 夏季偶发清洁过程（如降雨、大风），让数据中出现少量“优”级天
    clean_days = rng.choice(np.where(summer > 0.55)[0], size=20, replace=False)
    for values in (pm25, pm10, so2, no2, co, o3):
        values[clean_days] *= 0.65

    temperature = 15.0 + 13.0 * np.sin(2 * np.pi * (doy - 80.0) / 365.0) + rng.normal(0, 2.0, n)
    humidity = 62.0 - 12.0 * np.sin(2 * np.pi * (doy - 80.0) / 365.0) + rng.normal(0, 8.0, n)
    wind_speed = 2.5 + 0.8 * np.cos(2 * np.pi * (doy - 30.0) / 365.0) + rng.normal(0, 0.7, n)

    data = {
        "date": dates.strftime("%Y-%m-%d"),
        "station": station,
        "pm25": pm25,
        "pm10": pm10,
        "so2": so2,
        "no2": no2,
        "co": co,
        "o3": o3,
        "temperature": temperature,
        "humidity": humidity,
        "wind_speed": wind_speed,
    }
    frame = pd.DataFrame(data)
    frame[POLLUTANT_COLUMNS + ENV_COLUMNS] = frame[POLLUTANT_COLUMNS + ENV_COLUMNS].round(1)
    return frame


def generate_dataframe(seed: int = SEED) -> pd.DataFrame:
    """生成带有人为“脏数据”的原始数据框。"""
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2024-01-01", "2024-12-31", freq="D")

    parts = [_station_frame(station, dates, rng) for station in STATIONS]
    df = pd.concat(parts, ignore_index=True)
    df = df.sort_values(["date", "station"]).reset_index(drop=True)

    n = len(df)

    # 1) 缺失值
    missing_rates = {
        "pm25": 0.020,
        "pm10": 0.015,
        "so2": 0.010,
        "no2": 0.010,
        "co": 0.010,
        "o3": 0.020,
        "temperature": 0.005,
        "humidity": 0.020,
        "wind_speed": 0.010,
    }
    for column, rate in missing_rates.items():
        idx = rng.choice(n, size=int(n * rate), replace=False)
        df.loc[idx, column] = np.nan

    # 2) 少量非数值文本，考察类型转换
    for column, count in [("pm25", 8), ("humidity", 5), ("o3", 4)]:
        df[column] = df[column].astype(object)  # pandas 3.0 不允许直接向 float 列写字符串
        idx = rng.choice(n, size=count, replace=False)
        df.loc[idx, column] = rng.choice(["N/A", "—", "null"], size=count)

    # 3) 少量日期格式不一致
    bad_date_idx = rng.choice(n, size=4, replace=False)
    df.loc[bad_date_idx, "date"] = df.loc[bad_date_idx, "date"].str.replace("-", "/", regex=False)

    # 4) 站点名称前后带空格
    space_idx = rng.choice(n, size=int(n * 0.05), replace=False)
    df.loc[space_idx, "station"] = df.loc[space_idx, "station"] + " "

    # 5) 明显超出物理范围的异常值
    outliers = [
        ("pm25", -120.0),
        ("pm10", 9999.0),
        ("so2", -50.0),
        ("no2", 5000.0),
        ("o3", 3000.0),
        ("temperature", -999.0),
        ("humidity", 150.0),
        ("wind_speed", 99.0),
        ("co", 80.0),
        ("pm25", 1500.0),
    ]
    for column, value in outliers:
        idx = int(rng.integers(0, n))
        df.loc[idx, column] = value

    # 6) 重复记录（整行重复）
    duplicate_rows = df.sample(5, random_state=seed).copy()
    df = pd.concat([df, duplicate_rows], ignore_index=True)

    return df


def save_raw(df: pd.DataFrame, path=DATA_RAW) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, encoding="utf-8-sig")


def run(seed: int = SEED, path=DATA_RAW) -> pd.DataFrame:
    df = generate_dataframe(seed=seed)
    save_raw(df, path)
    return df


if __name__ == "__main__":
    data = run()
    print(f"已生成原始数据：{DATA_RAW}")
    print(f"行数：{len(data)}，列数：{len(data.columns)}")
