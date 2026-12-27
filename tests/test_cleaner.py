"""数据清洗模块的单元测试。"""

import unittest
from pathlib import Path
import sys

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from envmonitor.cleaner import clean_data  # noqa: E402


class TestCleaner(unittest.TestCase):
    def setUp(self):
        self.raw = pd.DataFrame(
            {
                "date": ["2024-01-01", "2024/01/02", "2024-01-01", "2024-01-03"],
                "station": ["城区站", "城区站 ", "城区站", "城区站"],
                "pm25": [10, 20, 10, -50],
                "pm10": [20, 30, 20, 40],
                "so2": [5, 6, 5, 7],
                "no2": [10, 11, 10, 12],
                "co": [0.5, 0.6, 0.5, 0.7],
                "o3": [30, 40, 30, 50],
                "temperature": [10, 11, 10, 12],
                "humidity": [50, 55, 50, 60],
                "wind_speed": [2, 2.5, 2, 3],
            }
        )

    def test_deduplicate_and_clean(self):
        cleaned, report = clean_data(self.raw)
        self.assertEqual(len(cleaned), 3)
        self.assertEqual(report["exact_duplicates_removed"], 1)
        self.assertGreaterEqual(report["physical_outliers_set_nan"], 1)
        self.assertEqual(cleaned["station"].tolist(), ["城区站"] * 3)
        self.assertTrue(cleaned["date"].is_monotonic_increasing)
        self.assertFalse(cleaned.isna().any().any())
        # -50 被置为缺失后，用前一个有效值 20 填充
        self.assertEqual(cleaned.loc[cleaned["date"] == pd.Timestamp("2024-01-03"), "pm25"].iloc[0], 20)


if __name__ == "__main__":
    unittest.main()
