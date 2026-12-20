import unittest
from pathlib import Path

from src import config_read


class TestMagneticToTrueAzimuth(unittest.TestCase):
    def test_normal(self) -> None:
        self.assertAlmostEqual(config_read.magnetic_to_true_azimuth(35, 7.5), 27.5)

    def test_cross_zero(self) -> None:
        self.assertAlmostEqual(config_read.magnetic_to_true_azimuth(5, 7.5), 357.5)

    def test_east_declination(self) -> None:
        self.assertAlmostEqual(config_read.magnetic_to_true_azimuth(355, -10), 5)


class TestConfigRead(unittest.TestCase):
    def test_first_azimuth_converted_from_sample(self) -> None:
        config = config_read.read(Path("config_sample"))
        self.assertAlmostEqual(config.first_azimuth, 27.5)

    def test_wind_direction_converted_from_sample(self) -> None:
        config = config_read.read(Path("config_sample"))
        self.assertAlmostEqual(config.wind.wind_direction, 307.5)

    def test_damping_coefficients_from_sample(self) -> None:
        config = config_read.read(Path("config_sample"))
        self.assertEqual(config.C_Mq, 0)
        self.assertEqual(config.C_lp, 0)


if __name__ == "__main__":
    unittest.main()
