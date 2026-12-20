import unittest

import numpy as np
import pandas as pd

from src.core.config import Config, WindPowerLow
from src.make_report.make_result_for_report import Setting, changed_config


def config_with_declination(declination: float) -> Config:
    return Config(
        mass=pd.DataFrame({"mass": [10.0]}, index=[0.0]),
        wind=WindPowerLow(
            reference_height=10.0,
            wind_speed=5.0,
            exponent=7.0,
            wind_direction=90.0,
        ),
        thrust=pd.DataFrame({"thrust": [100.0]}, index=[0.0]),
        CA=0.5,
        CN_alpha=2.0,
        C_Mq=0.0,
        C_lp=0.0,
        body_area=0.01,
        wind_center=np.array([0.0, 0.0, 0.0]),
        dt=0.01,
        launcher_length=3.0,
        inertia_tensor_xx=1.0,
        inertia_tensor_yy=1.0,
        inertia_tensor_zz=0.1,
        inertia_tensor_zy=0.0,
        inertia_tensor_xz=0.0,
        inertia_tensor_xy=0.0,
        first_elevation=80.0,
        first_azimuth=0.0,
        first_roll=0.0,
        parachute_terminal_velocity=5.0,
        parachute_delay_time=2.0,
        first_gravity_center=np.array([0.5, 0.0, 0.0]),
        end_gravity_center=np.array([0.55, 0.0, 0.0]),
        length=1.0,
        magnetic_declination=declination,
    )


class TestChangedConfig(unittest.TestCase):
    def test_wind_direction_converted_from_magnetic_north(self) -> None:
        original = config_with_declination(7.5)
        setting = Setting(launcher_elevation=80.0, wind_speed=2.0, wind_direction=0.0)

        converted = changed_config(original, setting)

        self.assertAlmostEqual(converted.wind.wind_direction, 352.5)
        self.assertEqual(setting.wind_direction, 0.0)
        self.assertEqual(original.wind.wind_direction, 90.0)


if __name__ == "__main__":
    unittest.main()
