import unittest

from src.geography.geography import Point
from src.geography.kml import landing_range_to_kml, parse_launch_site
from src.geography.landing_range import Folder, LandingRange, Line, Loop

TEST_LAUNCH_SITE_KML = """<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2" xmlns:gx="http://www.google.com/kml/ext/2.2" xmlns:kml="http://www.opengis.net/kml/2.2" xmlns:atom="http://www.w3.org/2005/Atom">
	<Document>
		<name>test.kml</name>
		<open>1</open>
		<Placemark>
			<name>ランチャー</name>
			<Point>
				<coordinates>150,40,0</coordinates>
			</Point>
		</Placemark>
		<Placemark>
			<name>落下可能域</name>
			<styleUrl>#6</styleUrl>
			<Polygon>
				<outerBoundaryIs>
					<LinearRing>
						<tessellate>1</tessellate>
						<coordinates>
							130,30,0
							140,30,0
						</coordinates>
					</LinearRing>
				</outerBoundaryIs>
			</Polygon>
		</Placemark>
	</Document>
</kml>"""  # noqa: E501

expected_landing_range_kml = """<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2" xmlns:gx="http://www.google.com/kml/ext/2.2" xmlns:kml="http://www.opengis.net/kml/2.2" xmlns:atom="http://www.w3.org/2005/Atom">
<Document>
<name>test landing range</name>
<open>1</open>
<Placemark>
<name>test loop1</name>
<MultiGeometry>
<LineString>
<coordinates>
150,40,0
140,30,0
150,40,0
</coordinates>
</LineString>
<Point>
<coordinates>
150,40,0
</coordinates>
</Point>
</MultiGeometry>
</Placemark>
<Placemark>
<name>test loop2</name>
<MultiGeometry>
<LineString>
<coordinates>
140,40,0
130,30,0
140,40,0
</coordinates>
</LineString>
<Point>
<coordinates>
140,40,0
</coordinates>
</Point>
</MultiGeometry>
</Placemark>
</Document>
</kml>"""  # noqa: E501

expected_landing_range_kml_with_line = """<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2" xmlns:gx="http://www.google.com/kml/ext/2.2" xmlns:kml="http://www.opengis.net/kml/2.2" xmlns:atom="http://www.w3.org/2005/Atom">
<Document>
<name>test landing range</name>
<open>1</open>
<Style id="magnetic_north">
<LineStyle>
<color>ffffffff</color>
<width>2</width>
</LineStyle>
<LabelStyle>
<scale>0.8</scale>
</LabelStyle>
<IconStyle>
<scale>0</scale>
</IconStyle>
</Style>
<Placemark>
<name>test loop1</name>
<MultiGeometry>
<LineString>
<coordinates>
150,40,0
140,30,0
150,40,0
</coordinates>
</LineString>
<Point>
<coordinates>
150,40,0
</coordinates>
</Point>
</MultiGeometry>
</Placemark>
<Placemark>
<name>磁北</name>
<styleUrl>#magnetic_north</styleUrl>
<MultiGeometry>
<LineString>
<coordinates>
130,30,0
140,40,0
</coordinates>
</LineString>
<Point>
<coordinates>
140,40,0
</coordinates>
</Point>
</MultiGeometry>
</Placemark>
</Document>
</kml>"""  # noqa: E501

expected_landing_range_kml_with_folders = """<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2" xmlns:gx="http://www.google.com/kml/ext/2.2" xmlns:kml="http://www.opengis.net/kml/2.2" xmlns:atom="http://www.w3.org/2005/Atom">
<Document>
<name>test landing range</name>
<open>1</open>
<Style id="magnetic_north">
<LineStyle>
<color>ffffffff</color>
<width>2</width>
</LineStyle>
<LabelStyle>
<scale>0.8</scale>
</LabelStyle>
<IconStyle>
<scale>0</scale>
</IconStyle>
</Style>
<Folder>
<name>parachute off</name>
<Placemark>
<name>test loop off</name>
<MultiGeometry>
<LineString>
<coordinates>
150,40,0
140,30,0
150,40,0
</coordinates>
</LineString>
<Point>
<coordinates>
150,40,0
</coordinates>
</Point>
</MultiGeometry>
</Placemark>
</Folder>
<Folder>
<name>parachute on</name>
<Placemark>
<name>test loop on</name>
<MultiGeometry>
<LineString>
<coordinates>
140,40,0
130,30,0
140,40,0
</coordinates>
</LineString>
<Point>
<coordinates>
140,40,0
</coordinates>
</Point>
</MultiGeometry>
</Placemark>
</Folder>
<Placemark>
<name>磁北</name>
<styleUrl>#magnetic_north</styleUrl>
<MultiGeometry>
<LineString>
<coordinates>
130,30,0
140,40,0
</coordinates>
</LineString>
<Point>
<coordinates>
140,40,0
</coordinates>
</Point>
</MultiGeometry>
</Placemark>
</Document>
</kml>"""  # noqa: E501

expected_landing_range_kml_with_wind_speed_colors = """<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2" xmlns:gx="http://www.google.com/kml/ext/2.2" xmlns:kml="http://www.opengis.net/kml/2.2" xmlns:atom="http://www.w3.org/2005/Atom">
<Document>
<name>test landing range</name>
<open>1</open>
<Style id="wind_0">
<LineStyle>
<color>ffff0000</color>
<width>2</width>
</LineStyle>
<LabelStyle>
<scale>0</scale>
</LabelStyle>
</Style>
<Style id="wind_1">
<LineStyle>
<color>ff00ff00</color>
<width>2</width>
</LineStyle>
<LabelStyle>
<scale>0</scale>
</LabelStyle>
</Style>
<Style id="caption">
<LabelStyle>
<scale>0.8</scale>
</LabelStyle>
<IconStyle>
<scale>0</scale>
</IconStyle>
</Style>
<Style id="magnetic_north">
<LineStyle>
<color>ffffffff</color>
<width>2</width>
</LineStyle>
<LabelStyle>
<scale>0.8</scale>
</LabelStyle>
<IconStyle>
<scale>0</scale>
</IconStyle>
</Style>
<Folder>
<name>parachute off</name>
<Placemark>
<name>3 m/s</name>
<styleUrl>#wind_0</styleUrl>
<LineString>
<coordinates>
150,40,0
140,30,0
150,40,0
</coordinates>
</LineString>
</Placemark>
<Placemark>
<name>6 m/s</name>
<styleUrl>#wind_1</styleUrl>
<LineString>
<coordinates>
140,40,0
130,30,0
140,40,0
</coordinates>
</LineString>
</Placemark>
</Folder>
<Folder>
<name>parachute on</name>
<Placemark>
<name>3 m/s</name>
<styleUrl>#wind_0</styleUrl>
<LineString>
<coordinates>
151,41,0
141,31,0
151,41,0
</coordinates>
</LineString>
</Placemark>
</Folder>
<Folder>
<name>風速</name>
<Folder>
<name>parachute off</name>
<Placemark>
<name>3 m/s</name>
<styleUrl>#caption</styleUrl>
<Point>
<coordinates>
150,40,0
</coordinates>
</Point>
</Placemark>
<Placemark>
<name>6 m/s</name>
<styleUrl>#caption</styleUrl>
<Point>
<coordinates>
140,40,0
</coordinates>
</Point>
</Placemark>
</Folder>
<Folder>
<name>parachute on</name>
<Placemark>
<name>3 m/s</name>
<styleUrl>#caption</styleUrl>
<Point>
<coordinates>
151,41,0
</coordinates>
</Point>
</Placemark>
</Folder>
</Folder>
<Folder>
<name>風向</name>
<Folder>
<name>parachute off</name>
<Placemark>
<name>0 deg</name>
<styleUrl>#caption</styleUrl>
<Point>
<coordinates>
140,40,0
</coordinates>
</Point>
</Placemark>
<Placemark>
<name>45 deg</name>
<styleUrl>#caption</styleUrl>
<Point>
<coordinates>
130,30,0
</coordinates>
</Point>
</Placemark>
</Folder>
</Folder>
<Placemark>
<name>磁北</name>
<styleUrl>#magnetic_north</styleUrl>
<MultiGeometry>
<LineString>
<coordinates>
130,30,0
140,40,0
</coordinates>
</LineString>
<Point>
<coordinates>
140,40,0
</coordinates>
</Point>
</MultiGeometry>
</Placemark>
</Document>
</kml>"""  # noqa: E501


class TestKml(unittest.TestCase):
    """KMLファイルのテスト"""

    def test_parse_launch_site(self) -> None:
        """発射地点と落下可能域の読み込みテスト"""
        launch_site = parse_launch_site(TEST_LAUNCH_SITE_KML, "ランチャー", "落下可能域")
        self.assertEqual(launch_site.launch_point.latitude, 40)
        self.assertEqual(launch_site.launch_point.longitude, 150)
        self.assertEqual(len(launch_site.allowed_area), 2)
        self.assertEqual(launch_site.allowed_area[0].latitude, 30)
        self.assertEqual(launch_site.allowed_area[0].longitude, 130)
        self.assertEqual(launch_site.allowed_area[1].latitude, 30)
        self.assertEqual(launch_site.allowed_area[1].longitude, 140)

    def test_landing_range_to_kml(self) -> None:
        """落下可能域のKMLファイルのテスト"""
        landing_range = LandingRange("test landing range", 0, 0)
        landing_range.loops = [
            Loop("test loop1", [Point.from_lat_lon(40, 150, 0, 0), Point.from_lat_lon(30, 140, 0, 0)]),
            Loop("test loop2", [Point.from_lat_lon(40, 140, 0, 0), Point.from_lat_lon(30, 130, 0, 0)]),
        ]
        result = landing_range_to_kml(landing_range)
        self.assertEqual(result, expected_landing_range_kml)

    def test_landing_range_to_kml_with_line(self) -> None:
        """線はループの後に、始点へ戻らず2点だけ出力される"""
        landing_range = LandingRange("test landing range", 0, 0)
        landing_range.loops = [
            Loop("test loop1", [Point.from_lat_lon(40, 150, 0, 0), Point.from_lat_lon(30, 140, 0, 0)]),
        ]
        landing_range.lines = [
            Line("磁北", [Point.from_lat_lon(30, 130, 0, 0), Point.from_lat_lon(40, 140, 0, 0)]),
        ]
        result = landing_range_to_kml(landing_range)
        self.assertEqual(result, expected_landing_range_kml_with_line)

    def test_landing_range_to_kml_with_folders(self) -> None:
        """パラシュートON/OFFはFolderにまとめて出力される"""
        landing_range = LandingRange("test landing range", 0, 0)
        landing_range.folders = [
            Folder(
                "parachute off",
                [Loop("test loop off", [Point.from_lat_lon(40, 150, 0, 0), Point.from_lat_lon(30, 140, 0, 0)])],
            ),
            Folder(
                "parachute on",
                [Loop("test loop on", [Point.from_lat_lon(40, 140, 0, 0), Point.from_lat_lon(30, 130, 0, 0)])],
            ),
        ]
        landing_range.lines = [
            Line("磁北", [Point.from_lat_lon(30, 130, 0, 0), Point.from_lat_lon(40, 140, 0, 0)]),
        ]
        result = landing_range_to_kml(landing_range)
        self.assertEqual(result, expected_landing_range_kml_with_folders)

    def test_landing_range_to_kml_with_wind_speed_colors(self) -> None:
        """風速と風向のキャプションは、それぞれフォルダでまとめて切り替えられる"""
        landing_range = LandingRange("test landing range", 0, 0)
        landing_range.folders = [
            Folder(
                "parachute off",
                [
                    Loop(
                        "3 m/s",
                        [Point.from_lat_lon(40, 150, 0, 0), Point.from_lat_lon(30, 140, 0, 0)],
                        wind_speed=3,
                    ),
                    Loop(
                        "6 m/s",
                        [Point.from_lat_lon(40, 140, 0, 0), Point.from_lat_lon(30, 130, 0, 0)],
                        wind_speed=6,
                        point_labels=["0 deg", "45 deg"],
                    ),
                ],
            ),
            Folder(
                "parachute on",
                [
                    Loop(
                        "3 m/s",
                        [Point.from_lat_lon(41, 151, 0, 0), Point.from_lat_lon(31, 141, 0, 0)],
                        wind_speed=3,
                    ),
                ],
            ),
        ]
        landing_range.lines = [
            Line("磁北", [Point.from_lat_lon(30, 130, 0, 0), Point.from_lat_lon(40, 140, 0, 0)]),
        ]
        result = landing_range_to_kml(landing_range)
        self.assertEqual(result, expected_landing_range_kml_with_wind_speed_colors)
