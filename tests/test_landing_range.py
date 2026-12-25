import unittest

import pandas as pd

from src.geography.geography import from_north_east_to_lat_lon
from src.geography.landing_range import LandingRange, get_last_position
from src.make_report.result_for_report import ResultByLauncherElevation, ResultByWindDirection, ResultByWindSpeed


class TestLandingRange(unittest.TestCase):
    """LandingRangeクラスのテスト"""

    def setUp(self) -> None:
        """テストで使用する基準点"""
        self.name = "Test Landing Range"
        self.lat_0 = 36
        self.lon_0 = 140
        self.tolerance = 1e-5

    def test_init(self) -> None:
        """初期化テスト"""
        # LandingRangeの作成
        landing_range = LandingRange(self.name, self.lat_0, self.lon_0)

        # 発射地点の確認
        self.assertEqual(landing_range.name, self.name)
        self.assertAlmostEqual(landing_range.launch_point.latitude, self.lat_0, delta=self.tolerance)
        self.assertAlmostEqual(landing_range.launch_point.longitude, self.lon_0, delta=self.tolerance)
        self.assertAlmostEqual(landing_range.launch_point.north, 0, delta=self.tolerance)
        self.assertAlmostEqual(landing_range.launch_point.east, 0, delta=self.tolerance)

        # ループ・フォルダの確認
        self.assertEqual(len(landing_range.loops), 0)
        self.assertEqual(len(landing_range.folders), 0)
        self.assertEqual(len(landing_range.lines), 0)

    def test_append_line(self) -> None:
        """線の追加テスト"""
        landing_range = LandingRange(self.name, self.lat_0, self.lon_0)
        line_name = "磁北"
        points_north_east = [(-495.7, 65.3), (495.7, -65.3)]

        landing_range.append_line(points_north_east, line_name)

        # ループには追加されない
        self.assertEqual(len(landing_range.loops), 0)
        self.assertEqual(len(landing_range.lines), 1)
        line = landing_range.lines[0]
        self.assertEqual(line.name, line_name)
        self.assertEqual(len(line.points), len(points_north_east))

        for point, (north, east) in zip(line.points, points_north_east, strict=True):
            self.assertAlmostEqual(point.north, north, delta=self.tolerance)
            self.assertAlmostEqual(point.east, east, delta=self.tolerance)
            lat, lon = from_north_east_to_lat_lon(north, east, self.lat_0, self.lon_0)
            self.assertAlmostEqual(point.latitude, lat, delta=self.tolerance)
            self.assertAlmostEqual(point.longitude, lon, delta=self.tolerance)

    def test_append_loop(self) -> None:
        """ループの追加テスト"""
        # LandingRangeの作成
        landing_range = LandingRange(self.name, self.lat_0, self.lon_0)

        # ループの座標
        loop_name = "Test Loop"
        points_north_east = [
            (1000, 1000),
            (1000, -1000),
            (-1000, -1000),
            (-1000, 1000),
        ]

        # ループの追加
        landing_range.append_loop(points_north_east, loop_name)

        # ループの確認
        self.assertEqual(len(landing_range.loops), 1)
        loop = landing_range.loops[0]
        self.assertEqual(loop.name, loop_name)
        self.assertEqual(len(loop.points), len(points_north_east))

        # 各点の確認
        for point, (north, east) in zip(loop.points, points_north_east, strict=True):
            self.assertAlmostEqual(point.north, north, delta=self.tolerance)
            self.assertAlmostEqual(point.east, east, delta=self.tolerance)
            lat, lon = from_north_east_to_lat_lon(north, east, self.lat_0, self.lon_0)
            self.assertAlmostEqual(point.latitude, lat, delta=self.tolerance)
            self.assertAlmostEqual(point.longitude, lon, delta=self.tolerance)

    def test_get_last_position(self) -> None:
        """get_last_position関数のテスト"""
        # テスト用のDataFrameを作成
        test_result = pd.DataFrame(
            {
                "position_n": [100, 200, 300],
                "position_e": [400, 500, 600],
            }
        )

        # 最後の位置を取得
        position = get_last_position(test_result)

        # 位置の確認
        self.assertEqual(position, (300, 600))

    def test_from_result_by_launcher_elevation(self) -> None:
        """from_result_by_launcher_elevationメソッドのテスト"""
        # テスト用のデータを作成
        result = ResultByLauncherElevation(launcher_elevation=45, result=[])

        # 風速5m/sの結果を追加
        wind_speed_result = ResultByWindSpeed(wind_speed=5, result=[])
        # 風向0度の結果を追加
        wind_direction_result = ResultByWindDirection(
            wind_direction=0,
            result_parachute_off=pd.DataFrame(
                {
                    "position_n": [100, 200, 300],
                    "position_e": [400, 500, 600],
                }
            ),
            result_parachute_on=pd.DataFrame(
                {
                    "position_n": [150, 250, 350],
                    "position_e": [450, 550, 650],
                }
            ),
        )
        wind_speed_result.result.append(wind_direction_result)
        result.result.append(wind_speed_result)
        slower_wind = ResultByWindSpeed(wind_speed=3, result=[])
        slower_wind.result.append(
            ResultByWindDirection(
                wind_direction=90,
                result_parachute_off=pd.DataFrame({"position_n": [1], "position_e": [2]}),
                result_parachute_on=pd.DataFrame({"position_n": [3], "position_e": [4]}),
            ),
        )
        result.result.append(slower_wind)

        # LandingRangeの作成
        landing_range = LandingRange.from_result_by_launcher_elevation(
            self.lat_0,
            self.lon_0,
            result,
        )

        # 名前の確認
        self.assertEqual(landing_range.name, "launcher elevation = 45 deg")

        # フォルダの確認
        self.assertEqual(len(landing_range.loops), 0)
        self.assertEqual(len(landing_range.folders), 2)
        folder_off = landing_range.folders[0]
        self.assertEqual(folder_off.name, "parachute off")
        self.assertEqual(len(folder_off.loops), 2)
        self.assertEqual(folder_off.loops[0].name, "5 m/s")
        self.assertEqual(folder_off.loops[0].wind_speed, 5)
        self.assertEqual(folder_off.loops[0].point_labels, ["0 deg"])
        self.assertEqual(folder_off.loops[0].points[0].north, 300)
        self.assertEqual(folder_off.loops[0].points[0].east, 600)
        self.assertEqual(folder_off.loops[1].name, "3 m/s")
        self.assertIsNone(folder_off.loops[1].point_labels)

        folder_on = landing_range.folders[1]
        self.assertEqual(folder_on.name, "parachute on")
        self.assertEqual(len(folder_on.loops), 2)
        self.assertEqual(folder_on.loops[0].name, "5 m/s")
        self.assertEqual(folder_on.loops[0].wind_speed, 5)
        self.assertEqual(folder_on.loops[0].point_labels, ["0 deg"])
        self.assertEqual(folder_on.loops[0].points[0].north, 350)
        self.assertEqual(folder_on.loops[0].points[0].east, 650)
        self.assertIsNone(folder_on.loops[1].point_labels)

    def test_from_launcher_elevation_results_for_submission(self) -> None:
        """提出用の落下範囲は弾道と減速を分け、風速昇順・風向順で組み立てる"""
        higher_elevation = ResultByLauncherElevation(launcher_elevation=88, result=[])
        wind_speed_5 = ResultByWindSpeed(wind_speed=5, result=[])
        wind_speed_5.result.append(
            ResultByWindDirection(
                wind_direction=90,
                result_parachute_off=pd.DataFrame({"position_n": [10], "position_e": [20]}),
                result_parachute_on=pd.DataFrame({"position_n": [11], "position_e": [21]}),
            ),
        )
        wind_speed_5.result.append(
            ResultByWindDirection(
                wind_direction=0,
                result_parachute_off=pd.DataFrame({"position_n": [30], "position_e": [40]}),
                result_parachute_on=pd.DataFrame({"position_n": [31], "position_e": [41]}),
            ),
        )
        higher_elevation.result.append(wind_speed_5)
        wind_speed_1 = ResultByWindSpeed(wind_speed=1, result=[])
        wind_speed_1.result.append(
            ResultByWindDirection(
                wind_direction=45,
                result_parachute_off=pd.DataFrame({"position_n": [50], "position_e": [60]}),
                result_parachute_on=pd.DataFrame({"position_n": [51], "position_e": [61]}),
            ),
        )
        higher_elevation.result.append(wind_speed_1)

        lower_elevation = ResultByLauncherElevation(launcher_elevation=86, result=[])
        lower_wind = ResultByWindSpeed(wind_speed=1, result=[])
        lower_wind.result.append(
            ResultByWindDirection(
                wind_direction=180,
                result_parachute_off=pd.DataFrame({"position_n": [70], "position_e": [80]}),
                result_parachute_on=pd.DataFrame({"position_n": [71], "position_e": [81]}),
            ),
        )
        lower_elevation.result.append(lower_wind)

        ballistic = LandingRange.from_launcher_elevation_results_for_submission(
            "4-8.弾道時落下範囲.kml",
            self.lat_0,
            self.lon_0,
            [higher_elevation, lower_elevation],
            parachute=False,
        )
        self.assertEqual(ballistic.name, "4-8.弾道時落下範囲.kml")
        self.assertEqual(len(ballistic.folders), 2)
        self.assertEqual(ballistic.folders[0].name, "弾道落下範囲_88deg")
        self.assertEqual([loop.name for loop in ballistic.folders[0].loops], ["1m/s", "5m/s"])
        self.assertEqual(ballistic.folders[0].loops[0].points[0].north, 50)
        self.assertEqual(ballistic.folders[0].loops[0].points[0].east, 60)
        self.assertEqual(
            [(point.north, point.east) for point in ballistic.folders[0].loops[1].points],
            [(30, 40), (10, 20)],
        )
        self.assertEqual(ballistic.folders[1].name, "弾道落下範囲_86deg")
        self.assertEqual(ballistic.folders[1].loops[0].points[0].north, 70)
        self.assertEqual(ballistic.folders[1].loops[0].points[0].east, 80)

        decelerated = LandingRange.from_launcher_elevation_results_for_submission(
            "4-9.減速時落下範囲.kml",
            self.lat_0,
            self.lon_0,
            [higher_elevation, lower_elevation],
            parachute=True,
        )
        self.assertEqual(decelerated.name, "4-9.減速時落下範囲.kml")
        self.assertEqual(decelerated.folders[0].name, "減速落下範囲_88deg")
        self.assertEqual(
            [(point.north, point.east) for point in decelerated.folders[0].loops[1].points],
            [(31, 41), (11, 21)],
        )
        self.assertEqual(decelerated.folders[1].name, "減速落下範囲_86deg")
        self.assertEqual(decelerated.folders[1].loops[0].points[0].north, 71)
        self.assertEqual(decelerated.folders[1].loops[0].points[0].east, 81)


if __name__ == "__main__":
    unittest.main()
