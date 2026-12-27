"""数据清洗：类型转换、去重、异常值处理与缺失值填补。"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from .config import DATA_RAW, ENV_COLUMNS, PHYSICAL_RANGES, POLLUTANTS

NUMERIC_COLUMNS = POLLUTANTS + ENV_COLUMNS


def load_raw(path: Path = DATA_RAW) -> pd.DataFrame:
    """读取原始 CSV（utf-8-sig 兼容 Excel）。"""
    return pd.read_csv(path, encoding="utf-8-sig")


def clean_data(df_raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """清洗数据并返回 (清洗后的数据框, 清洗统计)。"""
    report: dict = {"raw_rows": int(len(df_raw))}
    df = df_raw.copy()

    # 1) 站点名称去除首尾空格
    df["station"] = df["station"].astype(str).str.strip()

    # 2) 日期解析，兼容 “2024-01-01” 与 “2024/01/01” 两种写法
    df["date"] = pd.to_datetime(df["date"], format="mixed", errors="coerce")
    report["bad_dates_removed"] = int(df["date"].isna().sum())
    df = df.dropna(subset=["date"])

    # 3) 数值列转换，“N/A”“—”“null” 等转为缺失值
    for column in NUMERIC_COLUMNS:
        df[column] = pd.to_numeric(df[column], errors="coerce")
    report["missing_before"] = int(df[NUMERIC_COLUMNS].isna().sum().sum())

    # 4) 整行去重
    before = len(df)
    df = df.drop_duplicates()
    report["exact_duplicates_removed"] = int(before - len(df))

    # 5) 同一站点同一天若仍有多条记录，取平均值合并
    before = len(df)
    df = df.groupby(["station", "date"], as_index=False)[NUMERIC_COLUMNS].mean()
    report["duplicate_station_date_merged"] = int(before - len(df))

    # 6) 物理范围校验：负数、9999、-999 等置为缺失
    physical_outliers = 0
    for column, (low, high) in PHYSICAL_RANGES.items():
        mask = (df[column] < low) | (df[column] > high)
        physical_outliers += int(mask.sum())
        df.loc[mask, column] = np.nan
    report["physical_outliers_set_nan"] = physical_outliers

    # 7) 分站点 IQR 统计异常：超出 Q1-3IQR / Q3+3IQR 的极端值置为缺失
    iqr_outliers = 0
    for column in POLLUTANTS:
        for _, group in df.groupby("station"):
            series = df.loc[group.index, column]
            q1, q3 = series.quantile(0.25), series.quantile(0.75)
            iqr = q3 - q1
            if pd.isna(iqr) or iqr == 0:
                continue
            mask = (series < q1 - 3 * iqr) | (series > q3 + 3 * iqr)
            iqr_outliers += int(mask.sum())
            df.loc[group.index[mask], column] = np.nan
    report["iqr_outliers_set_nan"] = iqr_outliers
    report["missing_after_outlier_removal"] = int(df[NUMERIC_COLUMNS].isna().sum().sum())

    # 8) 按站点做时间插值，前后向填充，剩余用站点中位数兜底
    parts = []
    for _, group in df.groupby("station", sort=False):
        group = group.sort_values("date").set_index("date")
        for column in NUMERIC_COLUMNS:
            group[column] = group[column].interpolate(method="time").ffill().bfill()
        parts.append(group.reset_index())
    df = pd.concat(parts, ignore_index=True).sort_values(["station", "date"]).reset_index(drop=True)

    for column in NUMERIC_COLUMNS:
        if df[column].isna().any():
            df[column] = df[column].fillna(df.groupby("station")[column].transform("median"))

    df = df.dropna(subset=NUMERIC_COLUMNS).reset_index(drop=True)
    report["missing_after_fill"] = int(df[NUMERIC_COLUMNS].isna().sum().sum())

    # 9) 统一保留 1 位小数
    df[NUMERIC_COLUMNS] = df[NUMERIC_COLUMNS].round(1)

    report["clean_rows"] = int(len(df))
    report["stations"] = sorted(df["station"].unique().tolist())
    report["start_date"] = df["date"].min().strftime("%Y-%m-%d")
    report["end_date"] = df["date"].max().strftime("%Y-%m-%d")
    return df, report


def save_cleaned(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, encoding="utf-8-sig")


def format_report(report: dict) -> str:
    """把清洗统计格式化为便于写入报告的文字。"""
    lines = [
        "数据清洗统计",
        "=" * 40,
        f"原始记录数：{report['raw_rows']}",
        f"非法日期删除：{report['bad_dates_removed']} 条",
        f"整行重复删除：{report['exact_duplicates_removed']} 条",
        f"同站点同日合并：{report['duplicate_station_date_merged']} 条",
        f"物理范围异常值置空：{report['physical_outliers_set_nan']} 个单元格",
        f"IQR 统计异常值置空：{report['iqr_outliers_set_nan']} 个单元格",
        f"清洗前缺失值：{report['missing_before']} 个单元格",
        f"异常值处理后缺失：{report['missing_after_outlier_removal']} 个单元格",
        f"填补后缺失值：{report['missing_after_fill']} 个单元格",
        f"清洗后记录数：{report['clean_rows']}",
        f"站点：{'、'.join(report['stations'])}",
        f"日期范围：{report['start_date']} 至 {report['end_date']}",
    ]
    return "\n".join(lines)
