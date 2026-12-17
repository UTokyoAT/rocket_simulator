import unittest
from unittest import mock

import matplotlib as mpl

mpl.use("Agg")

import numpy as np
import pandas as pd
from matplotlib import pyplot as plt
from matplotlib.figure import Figure
from matplotlib.lines import Line2D

from src.geography.launch_site import LaunchSite
from src.make_report import make_graph
from src.make_report.make_graph import (
    altitude_downrange_figure,
    angle_of_attack_figure,
    dynamic_pressure_figure,
    fall_dispersion_figure,
    landing_figure,
    rotation_figure,
)
from src.make_report.result_for_report import ResultByWindDirection, ResultByWindSpeed


def flight_data() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "time": 0.0,
                "burning": True,
                "dynamic_pressure": 100.0,
                "rotation_x": 0.1,
                "rotation_y": 0.2,
                "rotation_z": 0.3,
            },
            {
                "time": 1.0,
                "burning": False,
                "dynamic_pressure": 50.0,
                "rotation_x": 0.4,
                "rotation_y": 0.5,
                "rotation_z": 0.6,
            },
        ],
    )


def small_site() -> LaunchSite:
    """磁北の線(全長1 km)より十分小さい、一辺およそ100 mの落下可能域"""
    return LaunchSite.from_lat_lon(35.0, 135.0, [(35.001, 135.0), (35.001, 135.001), (35.0, 135.001)])


def small_dispersion() -> list[ResultByWindSpeed]:
    return [
        ResultByWindSpeed(
            wind_speed=3.0,
            result=[
                ResultByWindDirection(
                    wind_direction=direction,
                    result_parachute_off=pd.DataFrame([{"position_n": north, "position_e": east}]),
                    result_parachute_on=pd.DataFrame([{"position_n": north + 5, "position_e": east + 5}]),
                )
                for direction, north, east in [(0.0, 10.0, 20.0), (90.0, 30.0, 40.0), (180.0, 50.0, 10.0)]
            ],
        ),
    ]


def magnetic_north_lines(fig: Figure) -> list[Line2D]:
    return [line for line in fig.axes[0].get_lines() if line.get_label() == "磁北"]


class TestMagneticNorthPlot(unittest.TestCase):
    def tearDown(self) -> None:
        plt.close("all")

    def figures(self, magnetic_declination: float) -> list[Figure]:
        landing = pd.DataFrame([{"position_n": 60.0, "position_e": 20.0}])
        return [
            landing_figure(landing, small_site(), magnetic_declination),
            fall_dispersion_figure(small_dispersion(), small_site(), magnetic_declination, parachute=False),
            fall_dispersion_figure(small_dispersion(), small_site(), magnetic_declination, parachute=True),
        ]

    def test_line_points_to_magnetic_north(self) -> None:
        """射点を中点とする全長1 kmの線が磁南側、磁北側の順に描かれる"""
        for fig in self.figures(7.5):
            lines = magnetic_north_lines(fig)
            self.assertEqual(len(lines), 1)
            line = lines[0]
            np.testing.assert_allclose(line.get_xdata(), [65.263, -65.263], atol=1e-3)
            np.testing.assert_allclose(line.get_ydata(), [-495.722, 495.722], atol=1e-3)
            self.assertEqual(line.get_linewidth(), 0.8)
            self.assertEqual(line.get_zorder(), 0)
            other_artists = [
                artist for artist in [*fig.axes[0].lines, *fig.axes[0].collections] if artist.get_label() != "磁北"
            ]
            self.assertTrue(all(line.get_zorder() < artist.get_zorder() for artist in other_artists))
            legend_labels = [text.get_text() for text in fig.axes[0].get_legend().get_texts()]
            self.assertEqual(legend_labels[-1], "磁北")

    def test_line_does_not_change_view_limits(self) -> None:
        """表示範囲より長い磁北の線を描いても表示範囲は変わらない"""
        with mock.patch.object(make_graph, "plot_magnetic_north"):
            references = self.figures(7.5)
        figures = self.figures(7.5)
        for fig, reference in zip(figures, references, strict=True):
            self.assertEqual(len(magnetic_north_lines(reference)), 0)
            ax = fig.axes[0]
            # 描画時に自動スケールがやり直されても範囲が変わらないことを確認する
            fig.canvas.draw()
            reference.canvas.draw()
            np.testing.assert_allclose(ax.get_xlim(), reference.axes[0].get_xlim())
            np.testing.assert_allclose(ax.get_ylim(), reference.axes[0].get_ylim())
            # 線の両端は表示範囲の外にある
            y_south, y_north = magnetic_north_lines(fig)[0].get_ydata()
            self.assertLess(y_south, ax.get_ylim()[0])
            self.assertGreater(y_north, ax.get_ylim()[1])


class TestMakeGraph(unittest.TestCase):
    def tearDown(self) -> None:
        plt.close("all")

    def test_dynamic_pressure_figure_creates_one_figure(self) -> None:
        before = set(plt.get_fignums())
        fig = dynamic_pressure_figure(flight_data())
        created = set(plt.get_fignums()) - before
        self.assertEqual(created, {fig.number})

    def test_rotation_figure_uses_body_axes(self) -> None:
        data = flight_data()
        fig = rotation_figure(data)
        labels = [line.get_label() for line in fig.axes[0].get_lines()]
        self.assertEqual(
            labels,
            [
                "x burning",
                "y burning",
                "z burning",
                "x coasting",
                "y coasting",
                "z coasting",
            ],
        )
        burning = data[data["burning"]]
        np_rotation_x = burning["rotation_x"].to_numpy()
        self.assertEqual(list(fig.axes[0].get_lines()[0].get_ydata()), list(np_rotation_x))

    def test_angle_of_attack_figure_converts_airspeed_to_degrees(self) -> None:
        data = pd.DataFrame(
            [
                {
                    "time": 0.0,
                    "burning": True,
                    "on_launcher": True,
                    "velocity_air_body_frame_x": 0.0,
                    "velocity_air_body_frame_y": 0.0,
                    "velocity_air_body_frame_z": 1.0,
                },
                {
                    "time": 0.5,
                    "burning": True,
                    "on_launcher": False,
                    "velocity_air_body_frame_x": 1.0,
                    "velocity_air_body_frame_y": 0.0,
                    "velocity_air_body_frame_z": 1.0,
                },
                {
                    "time": 1.0,
                    "burning": False,
                    "on_launcher": False,
                    "velocity_air_body_frame_x": 1.0,
                    "velocity_air_body_frame_y": 1.0,
                    "velocity_air_body_frame_z": -1.0,
                },
            ],
        )
        fig = angle_of_attack_figure(data)
        labels = [line.get_label() for line in fig.axes[0].get_lines()]
        self.assertEqual(labels, ["burning", "coasting"])
        burning_angle = fig.axes[0].get_lines()[0].get_ydata()
        coasting_angle = fig.axes[0].get_lines()[1].get_ydata()
        self.assertEqual(len(burning_angle), 1)
        self.assertAlmostEqual(burning_angle[0], 45.0)
        self.assertAlmostEqual(coasting_angle[0], -45.0)

    def test_spatial_figures_use_equal_aspect(self) -> None:
        trajectory = pd.DataFrame(
            [
                {
                    "burning": True,
                    "position_n": 0.0,
                    "position_e": 0.0,
                    "position_d": 0.0,
                },
                {
                    "burning": False,
                    "position_n": 300.0,
                    "position_e": 40.0,
                    "position_d": -200.0,
                },
            ],
        )
        site = LaunchSite.from_lat_lon(35.0, 135.0, [(35.01, 135.0), (35.01, 135.01), (35.0, 135.01)])
        landing = pd.DataFrame([{"position_n": 100.0, "position_e": 20.0}])
        dispersion = [
            ResultByWindSpeed(
                wind_speed=3.0,
                result=[
                    ResultByWindDirection(
                        wind_direction=0.0,
                        result_parachute_off=pd.DataFrame([{"position_n": 10.0, "position_e": 20.0}]),
                        result_parachute_on=pd.DataFrame([{"position_n": 30.0, "position_e": 40.0}]),
                    ),
                ],
            ),
        ]
        figures = [
            altitude_downrange_figure(trajectory),
            landing_figure(landing, site, 7.5),
            fall_dispersion_figure(dispersion, site, 7.5, parachute=False),
        ]
        for fig in figures:
            self.assertEqual(fig.axes[0].get_aspect(), 1)
            self.assertEqual(fig.axes[0].get_adjustable(), "box")


if __name__ == "__main__":
    unittest.main()
