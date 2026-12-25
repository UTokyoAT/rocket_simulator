import json
import shutil
from pathlib import Path

#two libraries below are added by Kotaro B1
import numpy as np
import pandas as pd

from src import config_read, graph_writer, report_config_read
from src.geography.geography import magnetic_north_line
from src.geography.kml import landing_range_to_kml, landing_range_to_submission_kml, parse_launch_site
from src.geography.landing_range import LandingRange
from src.geography.launch_site import LaunchSite
from src.make_report import make_dict, make_graph, make_result_for_report
from src.make_report.result_for_report import ResultForReport


def write_row_data(result: ResultForReport) -> None:
    output_dir = Path("output") / "report" / "raw"
    output_dir.mkdir(parents=True, exist_ok=True)

    # 既存のCSV出力
    result.result_ideal_parachute_off.to_csv(
        output_dir / "ideal_parachute_off.csv",
    )
    result.result_ideal_parachute_on.to_csv(
        output_dir / "ideal_parachute_on.csv",
    )
    result.result_nominal_parachute_off.to_csv(
        output_dir / "nominal_parachute_off.csv",
    )
    result.result_nominal_parachute_on.to_csv(
        output_dir / "nominal_parachute_on.csv",
    )

    for elev_result in result.result_by_launcher_elevation:
        for wind_result in elev_result.result:
            for dir_result in wind_result.result:
                name = (
                    f"launcher_elevation_{elev_result.launcher_elevation}"
                    f"_wind_speed_{wind_result.wind_speed}"
                    f"_wind_direction_{dir_result.wind_direction}"
                )
                dir_result.result_parachute_off.to_csv(
                    output_dir / f"{name}_parachute_off.csv",
                )
                dir_result.result_parachute_on.to_csv(
                    output_dir / f"{name}_parachute_on.csv",
                )

    # 追加1：落下範囲CSV
    landing_range_rows = []

    for elev_result in result.result_by_launcher_elevation:
        for wind_result in elev_result.result:
            for dir_result in wind_result.result:
                # パラシュートOFF
                landing_off = dir_result.result_parachute_off.iloc[-1]
                landing_range_rows.append({
                    "launcher_elevation": elev_result.launcher_elevation,
                    "wind_speed": wind_result.wind_speed,
                    "wind_direction": dir_result.wind_direction,
                    "parachute": "off",
                    "position_n": landing_off["position_n"],
                    "position_e": landing_off["position_e"],
                    "position_d": landing_off["position_d"],
                })

                # パラシュートON
                landing_on = dir_result.result_parachute_on.iloc[-1]
                landing_range_rows.append({
                    "launcher_elevation": elev_result.launcher_elevation,
                    "wind_speed": wind_result.wind_speed,
                    "wind_direction": dir_result.wind_direction,
                    "parachute": "on",
                    "position_n": landing_on["position_n"],
                    "position_e": landing_on["position_e"],
                    "position_d": landing_on["position_d"],
                })

    pd.DataFrame(landing_range_rows).to_csv(
        output_dir / "landing_range.csv",
        index=False,
    )


    # 追加2：高度別風速モデルCSV
    wind_model_rows = []

    for altitude in np.arange(0, 500, 1):
        wind_vector = result.context_nominal.wind(float(altitude))

        # 風速成分
        # wind_vector[0]：北方向（North）
        # wind_vector[1]：東方向（East）
        v = wind_vector[0]
        u = wind_vector[1]

        # 水平方向の風速
        vel = np.hypot(u, v)

        # 風向（風が吹いてくる方向）
        # 北を0度、東を90度として時計回り
        direction = np.nan if vel == 0 else np.degrees(np.arctan2(-u, -v)) % 360

        wind_model_rows.append({
            "alt(高度) [m]": altitude,
            "u(東への風が正) [m/s]": u,
            "v(北への風が正) [m/s]": v,
            "vel(風速) [m/s]": vel,
            "dir(風向) [deg]": direction,
        })

    pd.DataFrame(wind_model_rows).to_csv(
        output_dir / "wind_model.csv",
        index=False,
        encoding="utf-8-sig",
    )



def write_landing_range_kml(
    result: ResultForReport,
    launch_site: LaunchSite,
    magnetic_declination: float,
    magnetic_north_line_length: float,
) -> None:
    """着陸範囲をKMLファイルとして出力する

    Args:
        result: シミュレーション結果
        launch_site: 発射地点情報
        magnetic_declination: 磁気偏角[deg]。西偏を正とする
        magnetic_north_line_length: 磁北を示す線分の全長[m]
    """
    output_dir = Path("output") / "report" / "kml"
    output_dir.mkdir(parents=True, exist_ok=True)

    # 各発射角度ごとにLandingRangeを作成（パラシュートON/OFFはフォルダで切替）
    for elev_result in result.result_by_launcher_elevation:
        landing_range = LandingRange.from_result_by_launcher_elevation(
            launch_site.launch_point.latitude,
            launch_site.launch_point.longitude,
            elev_result,
        )
        # 射点を中点とする磁北方向の線を追加
        landing_range.append_line(magnetic_north_line(magnetic_declination, magnetic_north_line_length), "磁北")
        # KMLファイルとして出力
        kml_str = landing_range_to_kml(landing_range)
        output_path = output_dir / f"landing_range_elevation_{elev_result.launcher_elevation}.kml"
        output_path.write_text(kml_str, encoding="utf-8")

    write_submission_landing_range_kml(result, launch_site)


def write_submission_landing_range_kml(
    result: ResultForReport,
    launch_site: LaunchSite,
) -> None:
    """審査提出用の弾道時・減速時落下範囲KMLを出力する

    Args:
        result: シミュレーション結果
        launch_site: 発射地点情報
    """
    output_dir = Path("output") / "report" / "kml"
    output_dir.mkdir(parents=True, exist_ok=True)
    launch_point_latitude = launch_site.launch_point.latitude
    launch_point_longitude = launch_site.launch_point.longitude
    submission_files = (
        ("4-8.弾道時落下範囲.kml", False),
        ("4-9.減速時落下範囲.kml", True),
    )
    for filename, parachute in submission_files:
        landing_range = LandingRange.from_launcher_elevation_results_for_submission(
            filename,
            launch_point_latitude,
            launch_point_longitude,
            result.result_by_launcher_elevation,
            parachute=parachute,
        )
        output_path = output_dir / filename
        output_path.write_text(landing_range_to_submission_kml(landing_range), encoding="utf-8")


def run() -> None:
    # 既存のoutputフォルダを削除
    output_dir = Path("output")
    if output_dir.exists():
        shutil.rmtree(output_dir)

    config_path = Path("config")
    config = config_read.read(config_path)
    report_config = report_config_read.read(config_path)

    # launch_site.kmlから発射地点情報を読み込む
    launch_site_kml = (config_path / "launch_site.kml").read_text()
    launch_site = parse_launch_site(launch_site_kml, "発射地点", "落下可能域")

    result = make_result_for_report.make_result_for_report(config, report_config)
    write_row_data(result)

    result_dict = make_dict.make_dict(result, launch_site, config)
    output_dir = Path("output") / "report"
    output_dir.mkdir(parents=True, exist_ok=True)
    path_dict = output_dir / "result_text.json"
    path_dict.write_text(json.dumps(result_dict, indent=4, ensure_ascii=False), encoding="utf-8")

    graphs = make_graph.make_graph(result, launch_site)
    path_graph = Path("output") / "report" / "graph"
    path_graph.mkdir(parents=True, exist_ok=True)
    graph_writer.write(
        path=path_graph,
        graphs=graphs,
    )

    # 着陸範囲をKMLファイルとして出力
    write_landing_range_kml(
        result,
        launch_site,
        config.magnetic_declination,
        report_config.magnetic_north_line_length,
    )


if __name__ == "__main__":
    run()
