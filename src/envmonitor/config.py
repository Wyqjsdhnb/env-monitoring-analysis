"""项目路径与公共常量。"""

from __future__ import annotations

from pathlib import Path

# src/envmonitor/config.py -> 仓库根目录
PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_RAW = PROJECT_ROOT / "data" / "raw" / "air_quality_raw.csv"
DATA_CLEAN = PROJECT_ROOT / "data" / "processed" / "air_quality_cleaned.csv"
OUTPUT_DIR = PROJECT_ROOT / "output"
FIGURES_DIR = OUTPUT_DIR / "figures"
TABLES_DIR = OUTPUT_DIR / "tables"
SUMMARY_JSON = OUTPUT_DIR / "summary.json"

# 三个监测站点
STATIONS = ["城区站", "郊区站", "工业区站"]

# 六项常规污染物（列名使用英文，便于代码处理）
POLLUTANTS = ["pm25", "pm10", "so2", "no2", "co", "o3"]

# 气象类数值列
ENV_COLUMNS = ["temperature", "humidity", "wind_speed"]

# 中文显示名
POLLUTANT_LABELS = {
    "pm25": "PM2.5",
    "pm10": "PM10",
    "so2": "SO2",
    "no2": "NO2",
    "co": "CO",
    "o3": "O3",
}

POLLUTANT_UNITS = {
    "pm25": "μg/m³",
    "pm10": "μg/m³",
    "so2": "μg/m³",
    "no2": "μg/m³",
    "co": "mg/m³",
    "o3": "μg/m³",
}

# 物理合理范围，用于清洗异常值
PHYSICAL_RANGES = {
    "pm25": (0, 1000),
    "pm10": (0, 2000),
    "so2": (0, 2000),
    "no2": (0, 2000),
    "co": (0, 100),
    "o3": (0, 1500),
    "temperature": (-50, 60),
    "humidity": (0, 100),
    "wind_speed": (0, 40),
}
