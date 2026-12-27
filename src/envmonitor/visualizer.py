"""数据可视化：使用 Matplotlib 生成 6 张分析图。"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # 无界面后端，便于在脚本中直接导出图片

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

from .analyzer import SEASON_ORDER, add_season  # noqa: E402
from .aqi import AQI_LEVEL_COLORS, AQI_LEVELS  # noqa: E402
from .config import POLLUTANT_LABELS, POLLUTANT_UNITS, STATIONS  # noqa: E402

STATION_COLORS = {
    "城区站": "#2E86AB",
    "郊区站": "#3BB273",
    "工业区站": "#D1495B",
}


def configure_style() -> str | None:
    """优先使用系统里的微软雅黑/黑体，解决中文乱码。"""
    font_paths = [
        Path("C:/Windows/Fonts/msyh.ttc"),
        Path("C:/Windows/Fonts/simhei.ttf"),
        Path("C:/Windows/Fonts/simsun.ttc"),
        Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
        Path("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"),
    ]
    chosen = None
    for path in font_paths:
        if path.exists():
            try:
                font_manager.fontManager.addfont(str(path))
                chosen = font_manager.FontProperties(fname=str(path)).get_name()
                plt.rcParams["font.sans-serif"] = [chosen, "DejaVu Sans"]
                break
            except Exception:  # 字体损坏时继续尝试下一个
                continue

    plt.rcParams.update(
        {
            "axes.unicode_minus": False,
            "figure.dpi": 110,
            "savefig.dpi": 170,
            "savefig.bbox": "tight",
            "axes.grid": True,
            "grid.alpha": 0.25,
            "grid.linestyle": "--",
            "axes.spines.top": False,
            "axes.spines.right": False,
            "font.size": 11,
            "axes.titlesize": 14,
        }
    )
    return chosen


configure_style()


def _save(fig, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)
    return path


def plot_monthly_aqi(monthly, path: Path) -> Path:
    fig, ax = plt.subplots(figsize=(10, 5.4))
    markers = ["o", "s", "^"]
    for index, station in enumerate(monthly.columns):
        ax.plot(
            monthly.index,
            monthly[station],
            marker=markers[index % len(markers)],
            markersize=5,
            linewidth=2,
            label=station,
            color=STATION_COLORS.get(station),
        )
    ax.axhline(100, color="#ff7e00", linestyle="--", linewidth=1.1, alpha=0.9)
    ax.text(5.5, 102, "轻度污染阈值 AQI=100", color="#ff7e00", fontsize=9)
    ax.set_title("2024 年各站点月均 AQI 变化趋势")
    ax.set_xlabel("月份")
    ax.set_ylabel("平均 AQI")
    ax.legend(ncol=3, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.16))
    ax.set_ylim(bottom=0)
    return _save(fig, path)


def plot_pollutant_bars(df, path: Path) -> Path:
    columns = ["pm25", "pm10", "so2", "no2"]
    fig, axes = plt.subplots(2, 2, figsize=(11, 8))
    for ax, column in zip(axes.flat, columns):
        means = df.groupby("station")[column].mean().reindex(STATIONS)
        colors = [STATION_COLORS[station] for station in means.index]
        bars = ax.bar(means.index, means.values, color=colors, width=0.55)
        for bar, value in zip(bars, means.values):
            ax.text(bar.get_x() + bar.get_width() / 2, value, f"{value:.1f}", ha="center", va="bottom", fontsize=9)
        ax.set_title(f"{POLLUTANT_LABELS[column]} 年均浓度")
        ax.set_ylabel(f"浓度（{POLLUTANT_UNITS[column]}）")
        ax.set_ylim(0, max(means.values) * 1.18)
        ax.grid(axis="x", visible=False)
    fig.suptitle("各站点主要污染物年均浓度对比", fontsize=16, fontweight="bold")
    fig.tight_layout()
    return _save(fig, path)


def plot_pm25_trend(df, path: Path) -> Path:
    fig, ax = plt.subplots(figsize=(12, 5.4))
    for station in STATIONS:
        part = df[df["station"] == station].sort_values("date")
        rolling = part["pm25"].rolling(7, min_periods=1).mean()
        ax.plot(part["date"], rolling, linewidth=1.8, label=station, color=STATION_COLORS[station])
    ax.axhline(75, color="#ff7e00", linestyle="--", linewidth=1.1)
    ax.text(df["date"].min(), 78, "日均二级标准 75 μg/m³", color="#ff7e00", fontsize=9)
    ax.set_title("各站点 PM2.5 浓度变化（7 日滑动平均）")
    ax.set_xlabel("日期")
    ax.set_ylabel("PM2.5 浓度（μg/m³）")
    ax.legend(ncol=3, frameon=False, loc="upper right")
    ax.set_ylim(bottom=0)
    fig.autofmt_xdate()
    return _save(fig, path)


def plot_correlation(corr, path: Path) -> Path:
    labels = [POLLUTANT_LABELS[column] for column in corr.columns]
    fig, ax = plt.subplots(figsize=(7.6, 6.2))
    image = ax.imshow(corr.to_numpy(), cmap="RdBu_r", vmin=-1, vmax=1)
    ax.set_xticks(range(len(labels)))
    ax.set_yticks(range(len(labels)))
    ax.set_xticklabels(labels)
    ax.set_yticklabels(labels)
    ax.grid(False)
    for row in range(len(labels)):
        for column in range(len(labels)):
            value = corr.to_numpy()[row, column]
            ax.text(column, row, f"{value:.2f}", ha="center", va="center", fontsize=9, color="black")
    ax.set_title("六项污染物相关系数热力图")
    fig.colorbar(image, ax=ax, label="皮尔逊相关系数", fraction=0.046, pad=0.04)
    return _save(fig, path)


def plot_level_distribution(percentage, path: Path) -> Path:
    fig, ax = plt.subplots(figsize=(10.5, 4.8))
    left = np.zeros(len(percentage))
    stations = list(percentage.index)
    for level in AQI_LEVELS:
        values = percentage[level].to_numpy(dtype=float)
        bars = ax.barh(
            stations,
            values,
            left=left,
            color=AQI_LEVEL_COLORS[level],
            label=level,
            edgecolor="white",
            linewidth=0.6,
        )
        for bar, value, start in zip(bars, values, left):
            if value >= 9:
                ax.text(start + value / 2, bar.get_y() + bar.get_height() / 2, f"{value:.0f}%", ha="center", va="center", fontsize=8, color="black")
        left = left + values
    ax.set_xlim(0, 100)
    ax.set_xlabel("天数占比（%）")
    ax.set_title("各站点 AQI 等级分布")
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    ax.legend(ncol=6, loc="upper center", bbox_to_anchor=(0.5, -0.18), frameon=False)
    return _save(fig, path)


def plot_seasonal_boxplot(df, path: Path) -> Path:
    data = add_season(df)
    fig, ax = plt.subplots(figsize=(11, 5.6))
    width = 0.22
    positions = np.arange(len(SEASON_ORDER))
    for index, station in enumerate(STATIONS):
        offset = (index - 1) * width
        for j, season in enumerate(SEASON_ORDER):
            values = data.loc[(data["station"] == station) & (data["season"] == season), "aqi"]
            ax.boxplot(
                values,
                positions=[positions[j] + offset],
                widths=width * 0.8,
                patch_artist=True,
                showfliers=True,
                boxprops={"facecolor": STATION_COLORS[station], "alpha": 0.75},
                medianprops={"color": "black"},
                flierprops={"marker": "o", "markersize": 3, "markerfacecolor": STATION_COLORS[station], "markeredgecolor": "none", "alpha": 0.6},
            )
    ax.set_xticks(positions)
    ax.set_xticklabels(SEASON_ORDER)
    ax.set_ylabel("AQI")
    ax.set_title("各站点不同季节 AQI 分布")
    ax.axhline(100, color="#ff7e00", linestyle="--", linewidth=1.1)
    ax.legend(handles=[Patch(facecolor=STATION_COLORS[s], label=s) for s in STATIONS], ncol=3, frameon=False, loc="upper left")
    return _save(fig, path)


def plot_all(df, result: dict, directory: Path) -> dict:
    """生成全部图表，返回文件名到路径的映射。"""
    directory.mkdir(parents=True, exist_ok=True)
    paths = {
        "monthly_aqi": plot_monthly_aqi(result["monthly_aqi"], directory / "fig1_monthly_aqi.png"),
        "pollutant_bars": plot_pollutant_bars(df, directory / "fig2_pollutant_bars.png"),
        "pm25_trend": plot_pm25_trend(df, directory / "fig3_pm25_trend.png"),
        "correlation": plot_correlation(result["correlation"], directory / "fig4_correlation_heatmap.png"),
        "level_distribution": plot_level_distribution(result["level_percentage"], directory / "fig5_aqi_level_distribution.png"),
        "seasonal": plot_seasonal_boxplot(df, directory / "fig6_seasonal_boxplot.png"),
    }
    return paths
