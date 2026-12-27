"""AQI 计算模块的单元测试。"""

import unittest
from pathlib import Path
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from envmonitor.aqi import add_aqi, aqi_level, iaqi_series  # noqa: E402


class TestIAQI(unittest.TestCase):
    def test_pm25_breakpoints(self):
        values = np.array([0, 35, 75, 115, 150, 250, 350, 500, 600, -1])
        result = iaqi_series(values, "pm25")
        expected = np.array([0, 50, 100, 150, 200, 300, 400, 500, 500, np.nan])
        np.testing.assert_allclose(result, expected, equal_nan=True)

    def test_co_breakpoints(self):
        result = iaqi_series(np.array([0, 2, 4, 14, 60, 80]), "co")
        np.testing.assert_allclose(result, np.array([0, 50, 100, 150, 500, 500]))

    def test_o3_breakpoints(self):
        result = iaqi_series(np.array([0, 100, 160, 265, 800, 1000]), "o3")
        np.testing.assert_allclose(result, np.array([0, 50, 100, 200, 300, 300]))

    def test_ceil_rounding(self):
        # PM2.5=100 -> (100-75)/(115-75)*(150-100)+100 = 131.25，进位为 132
        result = iaqi_series(np.array([100]), "pm25")
        self.assertEqual(int(result[0]), 132)


class TestLevels(unittest.TestCase):
    def test_level_boundaries(self):
        self.assertEqual(aqi_level(50), "优")
        self.assertEqual(aqi_level(51), "良")
        self.assertEqual(aqi_level(100), "良")
        self.assertEqual(aqi_level(101), "轻度污染")
        self.assertEqual(aqi_level(150), "轻度污染")
        self.assertEqual(aqi_level(151), "中度污染")
        self.assertEqual(aqi_level(200), "中度污染")
        self.assertEqual(aqi_level(201), "重度污染")
        self.assertEqual(aqi_level(300), "重度污染")
        self.assertEqual(aqi_level(301), "严重污染")
        self.assertEqual(aqi_level(float("nan")), "未知")


class TestAddAQI(unittest.TestCase):
    def _frame(self, pm25):
        return pd.DataFrame(
            {
                "pm25": [pm25],
                "pm10": [50],
                "so2": [20],
                "no2": [20],
                "co": [0.5],
                "o3": [60],
            }
        )

    def test_primary_pollutant(self):
        result = add_aqi(self._frame(100))
        self.assertEqual(int(result.loc[0, "aqi"]), 132)
        self.assertEqual(result.loc[0, "aqi_level"], "轻度污染")
        self.assertEqual(result.loc[0, "primary_pollutant"], "PM2.5")

    def test_no_primary_pollutant_when_good(self):
        result = add_aqi(self._frame(10))
        self.assertLessEqual(result.loc[0, "aqi"], 50)
        self.assertEqual(result.loc[0, "primary_pollutant"], "无")


if __name__ == "__main__":
    unittest.main()
