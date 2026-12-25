from dataclasses import dataclass

import pandas as pd

from src.geography.geography import Point
from src.make_report.result_for_report import ResultByLauncherElevation, ResultByWindDirection


@dataclass
class Loop:
    name: str
    points: list[Point]
    wind_speed: float | None = None
    point_labels: list[str] | None = None


def wind_speed_label(wind_speed: float) -> str:
    return f"{wind_speed:g} m/s"


def submission_wind_speed_label(wind_speed: float) -> str:
    return f"{wind_speed:g}m/s"


def submission_folder_name(prefix: str, launcher_elevation: float) -> str:
    return f"{prefix}_{launcher_elevation:g}deg"


def wind_direction_label(wind_direction: float) -> str:
    return f"{wind_direction:g} deg"


@dataclass
class Folder:
    """Google Earth上でまとめて表示切替できるグループ"""

    name: str
    loops: list[Loop]


@dataclass
class Line:
    """閉じない折れ線"""

    name: str
    points: list[Point]


def get_last_position(df: pd.DataFrame) -> tuple[float, float]:
    """DataFrameの最後の行から位置を取得する

    Args:
        df: 位置情報を含むDataFrame

    Returns:
        tuple[float, float]: 最後の行の位置((north, east)の形式)
    """
    last_row = df.iloc[-1]
    return (last_row["position_n"], last_row["position_e"])


@dataclass
class LandingRange:
    name: str
    launch_point: Point
    loops: list[Loop]
    folders: list[Folder]
    lines: list[Line]

    def __init__(self, name: str, launch_point_latitude: float, launch_point_longitude: float) -> None:
        self.name = name
        self.launch_point = Point.from_lat_lon(
            launch_point_latitude,
            launch_point_longitude,
            launch_point_latitude,
            launch_point_longitude,
        )
        self.loops = []
        self.folders = []
        self.lines = []

    def _to_points(self, points_north_east: list[tuple[float, float]]) -> list[Point]:
        return [
            Point.from_north_east(
                north,
                east,
                self.launch_point.latitude,
                self.launch_point.longitude,
            )
            for north, east in points_north_east
        ]

    def _get_or_create_folder(self, folder_name: str) -> Folder:
        for folder in self.folders:
            if folder.name == folder_name:
                return folder
        folder = Folder(folder_name, [])
        self.folders.append(folder)
        return folder

    def append_loop(self, points_north_east: list[tuple[float, float]], name: str) -> None:
        self.loops.append(Loop(name, self._to_points(points_north_east)))

    def append_loop_to_folder(
        self,
        folder_name: str,
        points_north_east: list[tuple[float, float]],
        name: str,
        wind_speed: float,
        point_labels: list[str] | None = None,
    ) -> None:
        folder = self._get_or_create_folder(folder_name)
        folder.loops.append(Loop(name, self._to_points(points_north_east), wind_speed, point_labels))

    def append_line(self, points_north_east: list[tuple[float, float]], name: str) -> None:
        """閉じない折れ線を追加する

        Args:
            points_north_east: 発射地点を原点とする(north, east)[m]のリスト
            name: 折れ線の名前
        """
        self.lines.append(Line(name, self._to_points(points_north_east)))

    @classmethod
    def from_result_by_launcher_elevation(
        cls,
        launch_point_latitude: float,
        launch_point_longitude: float,
        result: ResultByLauncherElevation,
    ) -> "LandingRange":
        """ResultByLauncherElevationからLandingRangeを作成する

        Args:
            launch_point_latitude: 発射地点の緯度
            launch_point_longitude: 発射地点の経度
            result: 発射角度ごとの結果

        Returns:
            LandingRange: 作成された着陸範囲
        """
        name = f"launcher elevation = {result.launcher_elevation} deg"
        landing_range = cls(name, launch_point_latitude, launch_point_longitude)

        max_wind_speed = max((item.wind_speed for item in result.result), default=None)
        # 各風速ごとにループを作成（パラシュートON/OFFはフォルダで分ける）
        for wind_speed_result in result.result:
            label = wind_speed_label(wind_speed_result.wind_speed)
            point_labels = (
                [wind_direction_label(item.wind_direction) for item in wind_speed_result.result]
                if wind_speed_result.wind_speed == max_wind_speed
                else None
            )
            points = [
                get_last_position(wind_direction_result.result_parachute_off)
                for wind_direction_result in wind_speed_result.result
            ]
            landing_range.append_loop_to_folder(
                "parachute off",
                points,
                label,
                wind_speed_result.wind_speed,
                point_labels,
            )
            points = [
                get_last_position(wind_direction_result.result_parachute_on)
                for wind_direction_result in wind_speed_result.result
            ]
            landing_range.append_loop_to_folder(
                "parachute on",
                points,
                label,
                wind_speed_result.wind_speed,
                point_labels,
            )

        return landing_range

    @classmethod
    def from_launcher_elevation_results_for_submission(
        cls,
        name: str,
        launch_point_latitude: float,
        launch_point_longitude: float,
        results: list[ResultByLauncherElevation],
        *,
        parachute: bool,
    ) -> "LandingRange":
        """提出用の落下範囲を作成する

        Args:
            name: 落下範囲の名前
            launch_point_latitude: 発射地点の緯度
            launch_point_longitude: 発射地点の経度
            results: 発射角度ごとの結果
            parachute: Trueなら減速落下、Falseなら弾道落下

        Returns:
            LandingRange: 射角ごとのFolderを持つ落下範囲
        """
        landing_range = cls(name, launch_point_latitude, launch_point_longitude)
        folder_prefix = "減速落下範囲" if parachute else "弾道落下範囲"
        for elev_result in results:
            folder_name = submission_folder_name(folder_prefix, elev_result.launcher_elevation)
            for wind_speed_result in sorted(elev_result.result, key=lambda item: item.wind_speed):
                direction_results = sorted(wind_speed_result.result, key=lambda item: item.wind_direction)
                points = [
                    _submission_landing_position(item, parachute=parachute) for item in direction_results
                ]
                landing_range.append_loop_to_folder(
                    folder_name,
                    points,
                    submission_wind_speed_label(wind_speed_result.wind_speed),
                    wind_speed_result.wind_speed,
                )
        return landing_range


def _submission_landing_position(
    wind_direction_result: ResultByWindDirection,
    *,
    parachute: bool,
) -> tuple[float, float]:
    result = (
        wind_direction_result.result_parachute_on if parachute else wind_direction_result.result_parachute_off
    )
    return get_last_position(result)
