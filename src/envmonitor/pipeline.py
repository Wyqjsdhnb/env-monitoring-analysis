"""一键运行流程：生成数据 → 清洗 → 计算 AQI → 统计分析 → 可视化。"""

from __future__ import annotations

import argparse
import json

from . import __version__
from .analyzer import analyze, save_tables
from .aqi import add_aqi
from .cleaner import clean_data, format_report, load_raw, save_cleaned
from .config import DATA_CLEAN, DATA_RAW, FIGURES_DIR, PROJECT_ROOT, SUMMARY_JSON, TABLES_DIR
from .generator import run as generate_raw
from .visualizer import plot_all


def run_pipeline(regenerate: bool = False, make_plots: bool = True):
    """执行完整流程，返回清洗后的数据、分析结果与清洗统计。"""
    if regenerate or not DATA_RAW.exists():
        generate_raw()

    raw = load_raw(DATA_RAW)
    cleaned, report = clean_data(raw)
    cleaned = add_aqi(cleaned)
    save_cleaned(cleaned, DATA_CLEAN)

    result = analyze(cleaned)
    save_tables(result, TABLES_DIR)

    figure_paths = plot_all(cleaned, result, FIGURES_DIR) if make_plots else {}
    (TABLES_DIR / "cleaning_report.txt").write_text(format_report(report), encoding="utf-8")

    summary = {
        "version": __version__,
        "cleaning": report,
        "overall": result["overall"],
        "mean_aqi_by_station": result["overall"]["mean_aqi_by_station"],
        "figures": {name: str(path.relative_to(PROJECT_ROOT)).replace("\\", "/") for name, path in figure_paths.items()},
    }
    SUMMARY_JSON.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return cleaned, result, report


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description="环境监测数据分析系统（实验四）")
    parser.add_argument("--regenerate", action="store_true", help="重新生成原始模拟数据")
    parser.add_argument("--skip-plot", action="store_true", help="跳过图表生成")
    args = parser.parse_args(argv)

    cleaned, result, report = run_pipeline(regenerate=args.regenerate, make_plots=not args.skip_plot)
    overall = result["overall"]

    print("=" * 64)
    print("环境监测数据分析系统 运行完成")
    print("=" * 64)
    print(f"原始数据：{DATA_RAW}")
    print(f"清洗后数据：{DATA_CLEAN}")
    print(f"清洗后记录：{len(cleaned)} 条")
    print(f"日期范围：{overall['start_date']} 至 {overall['end_date']}")
    print(f"平均 AQI：{overall['mean_aqi']}，最高 AQI：{overall['max_aqi']}")
    print(f"优良天数：{overall['good_days']} 天（{overall['good_rate']}%）")
    print(f"AQI 超过 100 的天数：{overall['exceed_days']} 天")
    print("各站点平均 AQI：")
    for station, value in overall["mean_aqi_by_station"].items():
        print(f"  - {station}：{value}")
    print(f"图表目录：{FIGURES_DIR}")
    print(f"汇总文件：{SUMMARY_JSON}")


if __name__ == "__main__":
    main()
