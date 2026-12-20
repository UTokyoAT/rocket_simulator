import json
from pathlib import Path

import numpy as np
import pandas as pd

from .core.config import Config, WindPowerLow


def magnetic_to_true_azimuth(azimuth_magnetic: float, declination_west: float) -> float:
    """磁北基準の方位角を真方位に変換する(偏角は西偏を正とする)

    Args:
        azimuth_magnetic (float): 磁北を0として時計回りに計った方位角[deg]
        declination_west (float): 磁気偏角[deg]。西偏を正とする

    Returns:
        float: 真北を0として時計回りに計った方位角[deg]
    """
    return (azimuth_magnetic - declination_west) % 360


def read(folder_path: Path) -> Config:
    """フォルダから設定を読み込む

    Args:
        folder_path (Path): フォルダのパス

    Returns:
        Config: 設定
    """
    mass_path = folder_path / "mass.csv"
    thrust_path = folder_path / "thrust.csv"
    config_path = folder_path / "config.json"

    mass_df = pd.read_csv(mass_path, index_col=0)
    thrust_df = pd.read_csv(thrust_path, index_col=0)
    js = json.loads(config_path.read_text())
    wind = WindPowerLow(
        js["wind_reference_height"],
        js["wind_speed"],
        js["wind_exponent"],
        magnetic_to_true_azimuth(js["wind_direction"], js["magnetic_declination"]),
    )
    return Config(
        mass_df,
        wind,
        thrust_df,
        js["CA"],
        js["CN_alpha"],
        js["C_Mq"],
        js["C_lp"],
        js["body_diameter"] ** 2 / 4 * np.pi,
        np.array(js["wind_center"]),
        js["dt"],
        js["launcher_length"],
        js["I_xx"],
        js["I_yy"],
        js["I_zz"],
        js["I_zy"],
        js["I_xz"],
        js["I_xy"],
        js["first_elevation"],
        magnetic_to_true_azimuth(js["first_azimuth"], js["magnetic_declination"]),
        js["first_roll"],
        js["parachute_terminal_velocity"],
        js["parachute_delay_time"],
        np.array(js["first_gravity_center"]),
        np.array(js["end_gravity_center"]),
        js["length"],
        js["magnetic_declination"],
    )
