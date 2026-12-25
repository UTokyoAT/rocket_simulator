import unittest

from src.geography.geography import Point
from src.geography.kml import landing_range_to_kml, landing_range_to_submission_kml, parse_launch_site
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

expected_submission_landing_range_kml = """<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2" xmlns:gx="http://www.google.com/kml/ext/2.2" xmlns:kml="http://www.opengis.net/kml/2.2" xmlns:atom="http://www.w3.org/2005/Atom">
<Document>
	<name>4-8.弾道時落下範囲.kml</name>
	<open>1</open>
	<atom:link rel="app" href="https://www.google.com/earth/about/versions/#earth-pro" title="Google Earth Pro 7.3.6.10201"></atom:link>
	<StyleMap id="m_ylw-pushpin">
		<Pair>
			<key>normal</key>
			<styleUrl>#s_ylw-pushpin</styleUrl>
		</Pair>
		<Pair>
			<key>highlight</key>
			<styleUrl>#s_ylw-pushpin_hl</styleUrl>
		</Pair>
	</StyleMap>
	<Style id="s_ylw-pushpin">
		<IconStyle>
			<scale>1.1</scale>
			<Icon>
				<href>http://maps.google.com/mapfiles/kml/pushpin/ylw-pushpin.png</href>
			</Icon>
			<hotSpot x="20" y="2" xunits="pixels" yunits="pixels"/>
		</IconStyle>
		<LineStyle>
			<color>ff00aaff</color>
		</LineStyle>
		<PolyStyle>
			<color>0000aaff</color>
		</PolyStyle>
	</Style>
	<Style id="s_ylw-pushpin_hl">
		<IconStyle>
			<scale>1.3</scale>
			<Icon>
				<href>http://maps.google.com/mapfiles/kml/pushpin/ylw-pushpin.png</href>
			</Icon>
			<hotSpot x="20" y="2" xunits="pixels" yunits="pixels"/>
		</IconStyle>
		<LineStyle>
			<color>ff00aaff</color>
		</LineStyle>
		<PolyStyle>
			<color>0000aaff</color>
		</PolyStyle>
	</Style>
	<Folder>
		<name>弾道落下範囲_88deg</name>
		<Placemark>
			<name>1m/s</name>
			<styleUrl>#m_ylw-pushpin</styleUrl>
			<Polygon>
				<altitudeMode>relativeToGround</altitudeMode>
				<outerBoundaryIs>
					<LinearRing>
						<coordinates>
							150,40,0 140,30,0 150,40,0
						</coordinates>
					</LinearRing>
				</outerBoundaryIs>
			</Polygon>
		</Placemark>
	</Folder>
	<Folder>
		<name>弾道落下範囲_86deg</name>
		<Placemark>
			<name>2m/s</name>
			<styleUrl>#m_ylw-pushpin</styleUrl>
			<Polygon>
				<altitudeMode>relativeToGround</altitudeMode>
				<outerBoundaryIs>
					<LinearRing>
						<coordinates>
							151,41,0 141,31,0 151,41,0
						</coordinates>
					</LinearRing>
				</outerBoundaryIs>
			</Polygon>
		</Placemark>
	</Folder>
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

    def test_landing_range_to_submission_kml(self) -> None:
        """提出用KMLはStyleMapと閉じたPolygonで出力される"""
        landing_range = LandingRange("4-8.弾道時落下範囲.kml", 0, 0)
        landing_range.folders = [
            Folder(
                "弾道落下範囲_88deg",
                [
                    Loop(
                        "1m/s",
                        [Point.from_lat_lon(40, 150, 0, 0), Point.from_lat_lon(30, 140, 0, 0)],
                        wind_speed=1,
                    ),
                ],
            ),
            Folder(
                "弾道落下範囲_86deg",
                [
                    Loop(
                        "2m/s",
                        [Point.from_lat_lon(41, 151, 0, 0), Point.from_lat_lon(31, 141, 0, 0)],
                        wind_speed=2,
                    ),
                ],
            ),
        ]
        result = landing_range_to_submission_kml(landing_range)
        self.assertEqual(result, expected_submission_landing_range_kml)
