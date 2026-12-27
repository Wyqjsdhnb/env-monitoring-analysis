# 环境监测数据分析系统

> 《Python编程基础》实验四：Git 协作与小型项目开发  
> 储运22504班 · 2025008732 · 吴雨擎

## 项目简介

本项目以某城市 2024 年三个监测站点的逐日空气质量数据为对象，完成从**模拟数据生成 → 数据清洗 → AQI 计算 → 统计分析 → 可视化**的完整流程。项目采用 Git 分支管理与 GitHub Pull Request 协作流程开发，用于练习版本控制、分支管理、冲突解决和团队协作规范。

## 功能特性

- 可复现的模拟数据生成（固定随机种子）
- 自动识别并处理缺失值、重复记录、异常值和格式不一致
- 按 HJ 633-2012 计算 IAQI 与 AQI，并判定首要污染物
- 站点、月份、季节等多维统计与相关性分析
- 6 张中文可视化图表，直接输出 PNG
- 单元测试覆盖 AQI 计算与清洗逻辑

## 项目结构

```text
env-monitoring-analysis/
├── data/
│   ├── raw/                      # 原始数据（含“脏数据”）
│   └── processed/                # 清洗后的数据
├── src/envmonitor/
│   ├── config.py                 # 路径与常量
│   ├── generator.py              # 模拟数据生成
│   ├── cleaner.py                # 数据清洗
│   ├── aqi.py                    # AQI 计算
│   ├── analyzer.py               # 统计分析
│   ├── visualizer.py             # 可视化
│   └── pipeline.py               # 一键流程
├── tests/                        # 单元测试
├── output/
│   ├── figures/                  # 图表
│   └── tables/                   # 统计表
├── run.py                        # 入口
├── requirements.txt
└── README.md
```

## 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 运行完整流程（首次会生成原始数据）
python run.py --regenerate

# 3. 运行单元测试
python -m unittest discover -s tests -v
```

运行后，清洗数据写入 `data/processed/`，图表写入 `output/figures/`，统计表写入 `output/tables/`。

## 数据说明

| 字段 | 含义 | 单位 |
|---|---|---|
| date | 日期 | — |
| station | 监测站点 | — |
| pm25 / pm10 | 颗粒物 | μg/m³ |
| so2 / no2 / o3 | 气态污染物 | μg/m³ |
| co | 一氧化碳 | mg/m³ |
| temperature | 气温 | ℃ |
| humidity | 相对湿度 | % |
| wind_speed | 风速 | m/s |

数据为教学用模拟数据，由 `src/envmonitor/generator.py` 生成，随机种子为 `2025008732`，可完全复现。

## 输出结果

运行完整流程后生成以下结果：

| 图表 | 文件 | 说明 |
|---|---|---|
| 图 1 | `output/figures/fig1_monthly_aqi.png` | 各站点月均 AQI 变化趋势 |
| 图 2 | `output/figures/fig2_pollutant_bars.png` | 主要污染物年均浓度对比 |
| 图 3 | `output/figures/fig3_pm25_trend.png` | PM2.5 7 日滑动平均 |
| 图 4 | `output/figures/fig4_correlation_heatmap.png` | 污染物相关性热力图 |
| 图 5 | `output/figures/fig5_aqi_level_distribution.png` | AQI 等级分布 |
| 图 6 | `output/figures/fig6_seasonal_boxplot.png` | 分季节 AQI 箱线图 |

统计表位于 `output/tables/`，汇总数据位于 `output/summary.json`，清洗后的数据位于 `data/processed/air_quality_cleaned.csv`。

## Git 协作

（待补充）

## 作者

- 吴雨擎（储运22504班，学号 2025008732）
