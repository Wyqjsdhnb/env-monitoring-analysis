"""统计分析：站点汇总、月度趋势、等级分布、季节对比与相关性。"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .aqi import AQI_LEVELS
from .config import POLLUTANTS, STATIONS

SEASON_ORDER = ["春季", "夏季", "秋季", "冬季"]


def add_season(df: pd.DataFrame) -> pd.DataFrame:
    """增加 season 列（3-5 月春、6-8 月夏、9-11 月秋、12/1/2 月冬）。"""
    result = df.copy()
    month = result["date"].dt.month

    def to_season(value: int) -> str:
        if value in (3, 4, 5):
            return "春季"
        if value in (6, 7, 8):
            return "夏季"
        if value in (9, 10, 11):
            return "秋季"
        return "冬季"

    result["season"] = month.map(to_season)
    return result


def station_summary(df: pd.DataFrame) -> pd.DataFrame:
    """按站点汇总年均浓度、AQI 与超标天数。"""
    grouped = df.groupby("station")
    summary = grouped.agg(
        samples=("aqi", "size"),
        mean_aqi=("aqi", "mean"),
        max_aqi=("aqi", "max"),
        min_aqi=("aqi", "min"),
        pm25_mean=("pm25", "mean"),
        pm10_mean=("pm10", "mean"),
        so2_mean=("so2", "mean"),
        no2_mean=("no2", "mean"),
        co_mean=("co", "mean"),
        o3_mean=("o3", "mean"),
    )
    summary["exceed_days"] = grouped["aqi"].apply(lambda s: int((s > 100).sum()))
    summary["severe_days"] = grouped["aqi"].apply(lambda s: int((s > 200).sum()))
    summary["good_rate"] = grouped["aqi"].apply(lambda s: round(float((s <= 100).mean()) * 100, 1))
    summary = summary.round(2).reset_index()
    order = {station: index for index, station in enumerate(STATIONS)}
    summary["_order"] = summary["station"].map(order)
    summary = summary.sort_values("_order").drop(columns="_order").reset_index(drop=True)
    return summary


def monthly_aqi(df: pd.DataFrame) -> pd.DataFrame:
    """各站点逐月平均 AQI。"""
    temp = df.assign(month=df["date"].dt.month)
    table = temp.pivot_table(index="month", columns="station", values="aqi", aggfunc="mean")
    table = table.reindex(columns=STATIONS)
    table = table.round(1)
    table.index = [f"{month}月" for month in table.index]
    table.index.name = "月份"
    return table


def level_distribution(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """各站点 AQI 等级的天数与占比（%）。"""
    counts = df.groupby(["station", "aqi_level"]).size().unstack(fill_value=0)
    counts = counts.reindex(index=STATIONS, columns=AQI_LEVELS, fill_value=0)
    counts = counts.fillna(0).astype(int)
    percentage = counts.div(counts.sum(axis=1), axis=0) * 100
    percentage = percentage.round(1)
    return counts, percentage


def correlation_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """六项污染物之间的皮尔逊相关系数。"""
    return df[POLLUTANTS].corr().round(3)


def top_polluted_days(df: pd.DataFrame, count: int = 10) -> pd.DataFrame:
    """AQI 最高的若干天。"""
    columns = ["date", "station", "aqi", "aqi_level", "primary_pollutant", "pm25", "pm10", "o3"]
    result = df.nlargest(count, "aqi")[columns].copy()
    result["date"] = result["date"].dt.strftime("%Y-%m-%d")
    return result.reset_index(drop=True)


def seasonal_aqi(df: pd.DataFrame) -> pd.DataFrame:
    """各站点四季平均 AQI。"""
    temp = add_season(df)
    table = temp.pivot_table(index="season", columns="station", values="aqi", aggfunc="mean")
    table = table.reindex(index=SEASON_ORDER, columns=STATIONS).round(1)
    table.index.name = "季节"
    return table


def analyze(df: pd.DataFrame) -> dict:
    """执行全部分析，返回结果为数据框/字典的字典。"""
    counts, percentage = level_distribution(df)
    result = {
        "station_summary": station_summary(df),
        "monthly_aqi": monthly_aqi(df),
        "level_counts": counts,
        "level_percentage": percentage,
        "correlation": correlation_matrix(df),
        "top_days": top_polluted_days(df),
        "seasonal_aqi": seasonal_aqi(df),
    }
    result["overall"] = {
        "records": int(len(df)),
        "stations": sorted(df["station"].unique().tolist()),
        "start_date": df["date"].min().strftime("%Y-%m-%d"),
        "end_date": df["date"].max().strftime("%Y-%m-%d"),
        "mean_aqi": round(float(df["aqi"].mean()), 1),
        "max_aqi": int(df["aqi"].max()),
        "good_days": int((df["aqi"] <= 100).sum()),
        "good_rate": round(float((df["aqi"] <= 100).mean()) * 100, 1),
        "exceed_days": int((df["aqi"] > 100).sum()),
        "mean_aqi_by_station": {
            station: round(float(df.loc[df["station"] == station, "aqi"].mean()), 1) for station in STATIONS
        },
    }
    return result


def save_tables(result: dict, directory: Path) -> None:
    """把分析表保存为 CSV。"""
    directory.mkdir(parents=True, exist_ok=True)
    for name in ["station_summary", "monthly_aqi", "level_counts", "level_percentage", "correlation", "top_days", "seasonal_aqi"]:
        result[name].to_csv(directory / f"{name}.csv", encoding="utf-8-sig")
