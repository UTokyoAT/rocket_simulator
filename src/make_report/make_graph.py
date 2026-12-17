from dataclasses import dataclass

import japanize_matplotlib  # noqa: F401
import numpy as np
import pandas as pd
from matplotlib import pyplot as plt
from matplotlib.axes import Axes
from matplotlib.figure import Figure

from src.geography.geography import magnetic_north_line
from src.geography.launch_site import LaunchSite

from .result_for_report import ResultByLauncherElevation, ResultByWindSpeed, ResultForReport, SimulationContext


def to_cycle(x: list[float]) -> list[float]:
    return [*x, x[0]]


def plot_magnetic_north(ax: Axes, magnetic_declination: float) -> None:
    """表示範囲を変えずに、射点を中点とする磁北方向の線を描く

    表示範囲は呼び出し時点で描かれている要素から決まるため、他の要素を全て描いた後に呼ぶこと。
    範囲からはみ出した部分は軸の枠で切り取られる。

    Args:
        ax (Axes): 横軸が東、縦軸が北の軸
        magnetic_declination (float): 磁気偏角[deg]。西偏を正とする
    """
    xlim, ylim = ax.get_xlim(), ax.get_ylim()
    south, north = magnetic_north_line(magnetic_declination)
    ax.plot(
        [south[1], north[1]],
        [south[0], north[0]],
        label="磁北",
        linewidth=0.8,
        zorder=0,
    )
    ax.set_xlim(xlim)
    ax.set_ylim(ylim)


@dataclass
class Graphs:
    ideal_dynamic_pressure: Figure
    ideal_air_velocity_figure: Figure
    ideal_altitude_downrange_figure: Figure
    ideal_time_altitude_figure: Figure
    ideal_landing_figure: Figure
    ideal_stability_figure: Figure
    ideal_acceleration_figure: Figure
    ideal_rotation_figure: Figure
    ideal_angle_of_attack_figure: Figure
    nominal_dynamic_pressure: Figure
    nominal_air_velocity_figure: Figure
    nominal_altitude_downrange_figure: Figure
    nominal_time_altitude_figure: Figure
    nominal_landing_figure: Figure
    nominal_acceleration_figure: Figure
    nominal_rotation_figure: Figure
    nominal_angle_of_attack_figure: Figure
    nominal_wind_figure: Figure
    fall_dispersion_figure_parachute_off: dict[float, Figure]
    fall_dispersion_figure_parachute_on: dict[float, Figure]


def burning_coasting_division(data: pd.DataFrame) -> pd.DataFrame:
    burning = data[data["burning"]]
    coasting = data[~data["burning"]]
    return burning, coasting


def dynamic_pressure_figure(data: pd.DataFrame) -> Figure:
    burning, coasting = burning_coasting_division(data)
    fig, ax = plt.subplots()
    ax.plot(burning["time"], burning["dynamic_pressure"], label="burning")
    ax.plot(coasting["time"], coasting["dynamic_pressure"], label="coasting")
    ax.legend()
    ax.set_xlabel("時刻/s")
    ax.set_ylabel("動圧/Pa")
    ax.grid(which="both")
    return fig


def air_velocity_figure(data: pd.DataFrame) -> Figure:
    burning, coasting = burning_coasting_division(data)
    fig, ax = plt.subplots()
    ax.plot(burning["time"], burning["velocity_air_body_frame_x"], label="x burning")
    ax.plot(burning["time"], burning["velocity_air_body_frame_y"], label="y burning")
    ax.plot(burning["time"], burning["velocity_air_body_frame_z"], label="z burning")
    ax.plot(coasting["time"], coasting["velocity_air_body_frame_x"], label="x coasting")
    ax.plot(coasting["time"], coasting["velocity_air_body_frame_y"], label="y coasting")
    ax.plot(coasting["time"], coasting["velocity_air_body_frame_z"], label="z coasting")
    ax.legend()
    ax.set_ylabel("大気速度/(m/s)")
    ax.set_xlabel("時刻/s")
    ax.grid(which="both")
    return fig


def time_altitude_figure(data: pd.DataFrame) -> Figure:
    burning, coasting = burning_coasting_division(data)
    fig, ax = plt.subplots()
    ax.plot(burning["time"], -burning["position_d"], label="burning")
    ax.plot(coasting["time"], -coasting["position_d"], label="coasting")
    ax.set_xlabel("時刻/s")
    ax.set_ylabel("高度/m")
    ax.legend()
    ax.grid(which="both")
    return fig


def altitude_downrange_figure(data: pd.DataFrame) -> Figure:
    burning, coasting = burning_coasting_division(data)

    def downrange(row: pd.Series) -> float:
        return (row["position_n"] ** 2 + row["position_e"] ** 2) ** 0.5

    def altitude(row: pd.Series) -> float:
        return -row["position_d"]

    fig, ax = plt.subplots()
    ax.plot(burning.apply(downrange, axis=1), burning.apply(altitude, axis=1), label="burning")
    ax.plot(coasting.apply(downrange, axis=1), coasting.apply(altitude, axis=1), label="coasting")
    ax.legend()
    ax.set_xlabel("ダウンレンジ/m")
    ax.set_ylabel("高度/m")
    ax.grid(which="both")
    ax.set_aspect("equal", adjustable="box")
    return fig


def landing_figure(data: pd.DataFrame, site: LaunchSite, magnetic_declination: float) -> Figure:
    fig, ax = plt.subplots()
    ax.scatter(0, 0, label="射点")
    ax.plot(to_cycle(site.points_east()), to_cycle(site.points_north()), label="落下可能域")
    landing = data.iloc[-1]
    ax.scatter(landing["position_e"], landing["position_n"], label="着地点")
    plot_magnetic_north(ax, magnetic_declination)
    ax.legend()
    ax.grid(which="both")
    ax.set_xlabel("東/m")
    ax.set_ylabel("北/m")
    ax.set_aspect("equal", adjustable="box")
    return fig


def stability_figure(result: ResultForReport, data: pd.DataFrame) -> Figure:
    fig, ax = plt.subplots()
    burning, coasting = burning_coasting_division(data)
    times_burning = burning["time"]
    times_coasting = coasting["time"]
    # 各時刻における重心位置を取得
    gravity_centers_burning = np.array([result.context_nominal.gravity_center(t)[0] for t in times_burning])
    gravity_centers_coasting = np.array([result.context_nominal.gravity_center(t)[0] for t in times_coasting])
    wind_center = result.context_nominal.wind_center[0]
    length = result.config_nominal.length
    # 安定性 = 相対距離（風圧中心 - 重心） / 長さ × 100
    stability_burning = (gravity_centers_burning - wind_center) / length * 100
    stability_coasting = (gravity_centers_coasting - wind_center) / length * 100
    ax.plot(times_burning, stability_burning, label="burning")
    ax.plot(times_coasting, stability_coasting, label="coasting")
    ax.legend()
    ax.set_xlabel("時刻/s")
    ax.set_ylabel("安定比/%")
    ax.grid(which="both")
    return fig


def wind_figure(context: SimulationContext) -> Figure:
    altitude = np.arange(0, 500, 1)
    # 各高度における風速ベクトルの絶対値（速さ）を計算
    wind_speed = np.array([np.linalg.norm(context.wind(alt)) for alt in altitude])
    fig, ax = plt.subplots()
    ax.plot(wind_speed, altitude)
    ax.set_ylabel("高度/m")
    ax.set_xlabel("風速/(m/s)")
    ax.grid(which="both")
    return fig


def acceleration_figure(data: pd.DataFrame) -> Figure:
    burning, coasting = burning_coasting_division(data)
    fig, ax = plt.subplots()
    ax.plot(burning["time"], burning["acceleration_body_frame_x"], label="x burning")
    ax.plot(burning["time"], burning["acceleration_body_frame_y"], label="y burning")
    ax.plot(burning["time"], burning["acceleration_body_frame_z"], label="z burning")
    ax.plot(coasting["time"], coasting["acceleration_body_frame_x"], label="x coasting")
    ax.plot(coasting["time"], coasting["acceleration_body_frame_y"], label="y coasting")
    ax.plot(coasting["time"], coasting["acceleration_body_frame_z"], label="z coasting")
    ax.legend()
    ax.set_ylabel("加速度/(m/s^2)")
    ax.set_xlabel("時刻/s")
    ax.grid(which="both")
    return fig


def angle_of_attack_degrees(data: pd.DataFrame) -> pd.Series:
    """順風迎角[deg]。対気速度が機体の+z側にあるとき正。"""
    airspeed = data[["velocity_air_body_frame_x", "velocity_air_body_frame_y", "velocity_air_body_frame_z"]].to_numpy()
    return pd.Series(np.rad2deg(np.arctan2(airspeed[:, 2], airspeed[:, 0])), index=data.index)


def angle_of_attack_figure(data: pd.DataFrame) -> Figure:
    data = data[~data["on_launcher"]]
    burning, coasting = burning_coasting_division(data)
    fig, ax = plt.subplots()
    ax.plot(burning["time"], angle_of_attack_degrees(burning), label="burning")
    ax.plot(coasting["time"], angle_of_attack_degrees(coasting), label="coasting")
    ax.legend()
    ax.set_xlabel("時刻/s")
    ax.set_ylabel("順風迎角/deg")
    ax.grid(which="both")
    return fig


def rotation_figure(data: pd.DataFrame) -> Figure:
    burning, coasting = burning_coasting_division(data)
    fig, ax = plt.subplots()
    ax.plot(burning["time"], burning["rotation_x"], label="x burning")
    ax.plot(burning["time"], burning["rotation_y"], label="y burning")
    ax.plot(burning["time"], burning["rotation_z"], label="z burning")
    ax.plot(coasting["time"], coasting["rotation_x"], label="x coasting")
    ax.plot(coasting["time"], coasting["rotation_y"], label="y coasting")
    ax.plot(coasting["time"], coasting["rotation_z"], label="z coasting")
    ax.legend()
    ax.set_ylabel("角速度/(rad/s)")
    ax.set_xlabel("時刻/s")
    ax.grid(which="both")
    return fig


def fall_dispersion_figure(
    result_by_wind_speed: list[ResultByWindSpeed],
    site: LaunchSite,
    magnetic_declination: float,
    *,
    parachute: bool,
) -> Figure:
    fig, ax = plt.subplots()
    ax.scatter(0, 0, label="射点")
    ax.plot(
        to_cycle(site.points_east()),
        to_cycle(site.points_north()),
        label="落下可能域",
    )
    for speed_result in result_by_wind_speed:
        wind_speed = speed_result.wind_speed
        landing_point_east = to_cycle(
            [
                direction_result.result_parachute_on.iloc[-1]["position_e"]
                if (parachute)
                else direction_result.result_parachute_off.iloc[-1]["position_e"]
                for direction_result in speed_result.result
            ],
        )
        landing_point_north = to_cycle(
            [
                direction_result.result_parachute_on.iloc[-1]["position_n"]
                if (parachute)
                else direction_result.result_parachute_off.iloc[-1]["position_n"]
                for direction_result in speed_result.result
            ],
        )
        ax.plot(landing_point_east, landing_point_north, label=f"{wind_speed} m/s")
    plot_magnetic_north(ax, magnetic_declination)
    ax.legend()
    ax.grid(which="both")
    ax.set_xlabel("東/m")
    ax.set_ylabel("北/m")
    ax.set_aspect("equal", adjustable="box")
    return fig


def generate_all_fall_dispersion_figures(
    result: ResultForReport,
    site: LaunchSite,
    *,
    parachute: bool,
) -> dict[float, Figure]:
    def figure(result_by_elevation: ResultByLauncherElevation) -> Figure:
        wind_results = result_by_elevation.result
        return fall_dispersion_figure(
            result_by_wind_speed=wind_results,
            site=site,
            magnetic_declination=result.config_nominal.magnetic_declination,
            parachute=parachute,
        )

    return {
        result_by_elevation.launcher_elevation: figure(result_by_elevation)
        for result_by_elevation in result.result_by_launcher_elevation
    }


def make_graph(result: ResultForReport, site: LaunchSite) -> Graphs:
    magnetic_declination = result.config_nominal.magnetic_declination
    return Graphs(
        ideal_dynamic_pressure=dynamic_pressure_figure(result.result_ideal_parachute_off),
        ideal_air_velocity_figure=air_velocity_figure(result.result_ideal_parachute_off),
        ideal_altitude_downrange_figure=altitude_downrange_figure(result.result_ideal_parachute_off),
        ideal_time_altitude_figure=time_altitude_figure(result.result_ideal_parachute_off),
        ideal_landing_figure=landing_figure(result.result_ideal_parachute_off, site, magnetic_declination),
        ideal_stability_figure=stability_figure(result, result.result_ideal_parachute_off),
        ideal_acceleration_figure=acceleration_figure(result.result_ideal_parachute_off),
        ideal_rotation_figure=rotation_figure(result.result_ideal_parachute_off),
        ideal_angle_of_attack_figure=angle_of_attack_figure(result.result_ideal_parachute_off),
        nominal_dynamic_pressure=dynamic_pressure_figure(result.result_nominal_parachute_off),
        nominal_air_velocity_figure=air_velocity_figure(result.result_nominal_parachute_off),
        nominal_altitude_downrange_figure=altitude_downrange_figure(result.result_nominal_parachute_off),
        nominal_time_altitude_figure=time_altitude_figure(result.result_nominal_parachute_off),
        nominal_landing_figure=landing_figure(result.result_nominal_parachute_off, site, magnetic_declination),
        nominal_acceleration_figure=acceleration_figure(result.result_nominal_parachute_off),
        nominal_rotation_figure=rotation_figure(result.result_nominal_parachute_off),
        nominal_angle_of_attack_figure=angle_of_attack_figure(result.result_nominal_parachute_off),
        nominal_wind_figure=wind_figure(result.context_nominal),
        fall_dispersion_figure_parachute_off=generate_all_fall_dispersion_figures(result, site, parachute=False),
        fall_dispersion_figure_parachute_on=generate_all_fall_dispersion_figures(result, site, parachute=True),
    )
