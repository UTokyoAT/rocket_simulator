import unittest

import pandas as pd

from scripts import analyze_airspeed


class TestAnalyzeAirspeed(unittest.TestCase):
    def test_analyze_uses_only_after_apex(self) -> None:
        result = pd.DataFrame(
            {
                "time": [0.0, 1.0, 2.0, 3.0, 4.0],
                "position_d": [0.0, -10.0, -20.0, -15.0, -5.0],
                "velocity_air_body_frame_x": [100.0, 50.0, 3.0, 6.0, 9.0],
                "velocity_air_body_frame_y": [0.0, 0.0, 4.0, 8.0, 12.0],
                "velocity_air_body_frame_z": [0.0, 0.0, 0.0, 0.0, 0.0],
            },
        )
        actual = analyze_airspeed.analyze(result)
        self.assertEqual(actual["apex_time"], 2.0)
        self.assertEqual(actual["max_airspeed_after_apex"], 15.0)
        self.assertEqual(actual["max_airspeed_time"], 4.0)
        self.assertEqual(actual["airspeed_at_apex_plus_2s"], 15.0)

    def test_summarize_groups_by_parachute(self) -> None:
        cases = [
            {"parachute": "on", "max_airspeed_after_apex": 1.0, "airspeed_at_apex_plus_2s": 2.0},
            {"parachute": "on", "max_airspeed_after_apex": 3.0, "airspeed_at_apex_plus_2s": 1.0},
            {"parachute": "off", "max_airspeed_after_apex": 9.0, "airspeed_at_apex_plus_2s": 9.0},
        ]
        actual = analyze_airspeed.summarize(cases)
        self.assertEqual(actual["parachute_on"]["max_airspeed_after_apex"]["max"], cases[1])
        self.assertEqual(actual["parachute_on"]["airspeed_at_apex_plus_2s"]["max"], cases[0])
        self.assertEqual(actual["parachute_off"]["max_airspeed_after_apex"]["min"], cases[2])


if __name__ == "__main__":
    unittest.main()
