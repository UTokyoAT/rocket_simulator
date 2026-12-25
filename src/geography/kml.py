import re
from collections.abc import Callable

from src.geography.geography import Point
from src.geography.landing_range import Folder, LandingRange, Line, Loop
from src.geography.launch_site import LaunchSite

re_place_mark = re.compile(r"<Placemark>(.*?)</Placemark>", re.DOTALL)
re_coordinates = re.compile(r"<coordinates>(.*?)</coordinates>", re.DOTALL)
re_name = re.compile(r"<name>(.*?)</name>", re.DOTALL)


def lat_lon(line: str) -> tuple[float, float]:
    splitted = line.split(",")
    return float(splitted[1].strip()), float(splitted[0].strip())


def parse_launch_site(kml_str: str, launch_point_name: str, allowed_area_name: str) -> LaunchSite:
    place_marks = re_place_mark.findall(kml_str)
    launch_point = next((pm for pm in place_marks if re_name.search(pm).group(1).strip() == launch_point_name), None)
    allowed_area = next((pm for pm in place_marks if re_name.search(pm).group(1).strip() == allowed_area_name), None)
    if launch_point is None:
        msg = f"発射地点 '{launch_point_name}' が見つかりません"
        raise ValueError(msg)
    if allowed_area is None:
        msg = f"落下可能域 '{allowed_area_name}' が見つかりません"
        raise ValueError(msg)
    launch_point_coordinates = re_coordinates.search(launch_point).group(1).strip()
    allowed_area_coordinates = re_coordinates.search(allowed_area).group(1).strip()
    launch_point_lat, launch_point_lon = lat_lon(launch_point_coordinates)
    allowed_area_lat_lon = [lat_lon(line) for line in allowed_area_coordinates.split("\n")]
    return LaunchSite.from_lat_lon(launch_point_lat, launch_point_lon, allowed_area_lat_lon)


kml_template = """<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2" xmlns:gx="http://www.google.com/kml/ext/2.2" xmlns:kml="http://www.opengis.net/kml/2.2" xmlns:atom="http://www.w3.org/2005/Atom">
<Document>
<name>{name}</name>
<open>1</open>
{place_marks}
</Document>
</kml>"""  # noqa: E501
kml_style_template = """<Style id="{style_id}">
<LineStyle>
<color>{color}</color>
<width>2</width>
</LineStyle>
<LabelStyle>
<scale>0.8</scale>
</LabelStyle>
<IconStyle>
<scale>0</scale>
</IconStyle>
</Style>"""
kml_line_style_template = """<Style id="{style_id}">
<LineStyle>
<color>{color}</color>
<width>2</width>
</LineStyle>
<LabelStyle>
<scale>0</scale>
</LabelStyle>
</Style>"""
kml_caption_style = """<Style id="caption">
<LabelStyle>
<scale>0.8</scale>
</LabelStyle>
<IconStyle>
<scale>0</scale>
</IconStyle>
</Style>"""
kml_place_mark_template = """<Placemark>
<name>{name}</name>
{style_url}<MultiGeometry>
<LineString>
<coordinates>
{coordinates}
</coordinates>
</LineString>
<Point>
<coordinates>
{label}
</coordinates>
</Point>
</MultiGeometry>
</Placemark>"""
kml_line_place_mark_template = """<Placemark>
<name>{name}</name>
{style_url}<LineString>
<coordinates>
{coordinates}
</coordinates>
</LineString>
</Placemark>"""
kml_point_place_mark_template = """<Placemark>
<name>{name}</name>
{style_url}<Point>
<coordinates>
{coordinates}
</coordinates>
</Point>
</Placemark>"""
kml_folder_template = """<Folder>
<name>{name}</name>
{place_marks}
</Folder>"""

# KMLの色はaabbggrr。風速の昇順に青→緑→黄→赤の順で割り当て、足りなければ繰り返す。
WIND_SPEED_COLORS = (
    "ffff0000",
    "ff00ff00",
    "ff00ffff",
    "ff0000ff",
    "ffff00ff",
    "ffffff00",
    "ff0080ff",
    "ff800080",
)
MAGNETIC_NORTH_COLOR = "ffffffff"
MAGNETIC_NORTH_STYLE_ID = "magnetic_north"
CAPTION_STYLE_ID = "caption"
WIND_SPEED_FOLDER_NAME = "風速"
WIND_DIRECTION_FOLDER_NAME = "風向"


def points_to_coordinates(points: list[Point]) -> str:
    return "\n".join([f"{point.longitude},{point.latitude},0" for point in points])


def point_coordinates(point: Point) -> str:
    return f"{point.longitude},{point.latitude},0"


def style_url_line(style_id: str | None) -> str:
    if style_id is None:
        return ""
    return f"<styleUrl>#{style_id}</styleUrl>\n"


def iter_loops(landing_range: LandingRange) -> list[Loop]:
    return [
        *landing_range.loops,
        *(loop for folder in landing_range.folders for loop in folder.loops),
    ]


def wind_speed_style_ids(landing_range: LandingRange) -> dict[float, str]:
    speeds = sorted({loop.wind_speed for loop in iter_loops(landing_range) if loop.wind_speed is not None})
    return {speed: f"wind_{index}" for index, speed in enumerate(speeds)}


def needs_caption_style(landing_range: LandingRange) -> bool:
    return any(loop.wind_speed is not None or loop.point_labels for loop in iter_loops(landing_range))


def styles_kml(landing_range: LandingRange, style_ids: dict[float, str]) -> str:
    styles = [
        kml_line_style_template.format(
            style_id=style_id,
            color=WIND_SPEED_COLORS[index % len(WIND_SPEED_COLORS)],
        )
        for index, style_id in enumerate(style_ids.values())
    ]
    if needs_caption_style(landing_range):
        styles.append(kml_caption_style)
    if any(line.name == "磁北" for line in landing_range.lines):
        styles.append(
            kml_style_template.format(style_id=MAGNETIC_NORTH_STYLE_ID, color=MAGNETIC_NORTH_COLOR),
        )
    return "\n".join(styles)


def place_mark(name: str, coordinates: str, label: str, style_id: str | None) -> str:
    return kml_place_mark_template.format(
        name=name,
        style_url=style_url_line(style_id),
        coordinates=coordinates,
        label=label,
    )


def loop_style_id(loop: Loop, style_ids: dict[float, str]) -> str | None:
    if loop.wind_speed is None:
        return None
    return style_ids[loop.wind_speed]


def loop_to_place_mark(loop: Loop, style_ids: dict[float, str]) -> str:
    loop_points = [*loop.points, loop.points[0]]
    coordinates = points_to_coordinates(loop_points)
    style_id = loop_style_id(loop, style_ids)
    if loop.wind_speed is None:
        return place_mark(loop.name, coordinates, point_coordinates(loop.points[0]), style_id)
    return kml_line_place_mark_template.format(
        name=loop.name,
        style_url=style_url_line(style_id),
        coordinates=coordinates,
    )


def wind_speed_captions_kml(loop: Loop) -> list[str]:
    if loop.wind_speed is None:
        return []
    return [
        kml_point_place_mark_template.format(
            name=loop.name,
            style_url=style_url_line(CAPTION_STYLE_ID),
            coordinates=point_coordinates(loop.points[0]),
        ),
    ]


def direction_points_kml(loop: Loop) -> list[str]:
    if not loop.point_labels:
        return []
    return [
        kml_point_place_mark_template.format(
            name=label,
            style_url=style_url_line(CAPTION_STYLE_ID),
            coordinates=point_coordinates(point),
        )
        for label, point in zip(loop.point_labels, loop.points, strict=True)
    ]


def line_to_place_mark(line: Line) -> str:
    label_point = line.points[1] if len(line.points) > 1 else line.points[0]
    style_id = MAGNETIC_NORTH_STYLE_ID if line.name == "磁北" else None
    return place_mark(line.name, points_to_coordinates(line.points), point_coordinates(label_point), style_id)


def folder_to_kml(folder: Folder, style_ids: dict[float, str]) -> str:
    place_marks = "\n".join(loop_to_place_mark(loop, style_ids) for loop in folder.loops)
    return kml_folder_template.format(name=folder.name, place_marks=place_marks)


def caption_folder_kml(
    landing_range: LandingRange,
    folder_name: str,
    captions_for_loop: Callable[[Loop], list[str]],
) -> str:
    sections: list[str] = []
    for folder in landing_range.folders:
        points = [point for loop in folder.loops for point in captions_for_loop(loop)]
        if points:
            sections.append(kml_folder_template.format(name=folder.name, place_marks="\n".join(points)))
    loose_points = [point for loop in landing_range.loops for point in captions_for_loop(loop)]
    if loose_points:
        sections.append("\n".join(loose_points))
    if not sections:
        return ""
    return kml_folder_template.format(name=folder_name, place_marks="\n".join(sections))


def landing_range_to_kml(landing_range: LandingRange) -> str:
    style_ids = wind_speed_style_ids(landing_range)
    place_marks = [
        *(folder_to_kml(folder, style_ids) for folder in landing_range.folders),
        *(loop_to_place_mark(loop, style_ids) for loop in landing_range.loops),
        caption_folder_kml(landing_range, WIND_SPEED_FOLDER_NAME, wind_speed_captions_kml),
        caption_folder_kml(landing_range, WIND_DIRECTION_FOLDER_NAME, direction_points_kml),
        *(line_to_place_mark(line) for line in landing_range.lines),
    ]
    features = "\n".join(part for part in place_marks if part)
    body = [part for part in (styles_kml(landing_range, style_ids), features) if part]
    return kml_template.format(name=landing_range.name, place_marks="\n".join(body))


SUBMISSION_STYLE_MAP_ID = "m_ylw-pushpin"
SUBMISSION_KML_TEMPLATE = """<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2" xmlns:gx="http://www.google.com/kml/ext/2.2" xmlns:kml="http://www.opengis.net/kml/2.2" xmlns:atom="http://www.w3.org/2005/Atom">
<Document>
	<name>{name}</name>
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
{folders}
</Document>
</kml>"""  # noqa: E501
SUBMISSION_FOLDER_TEMPLATE = """	<Folder>
		<name>{name}</name>
{place_marks}
	</Folder>"""
SUBMISSION_PLACE_MARK_TEMPLATE = """		<Placemark>
			<name>{name}</name>
			<styleUrl>#{style_id}</styleUrl>
			<Polygon>
				<altitudeMode>relativeToGround</altitudeMode>
				<outerBoundaryIs>
					<LinearRing>
						<coordinates>
							{coordinates}
						</coordinates>
					</LinearRing>
				</outerBoundaryIs>
			</Polygon>
		</Placemark>"""


def points_to_submission_coordinates(points: list[Point]) -> str:
    """提出用KMLのPolygon座標を1行で返す

    Args:
        points: 閉じる前の頂点

    Returns:
        str: 先頭座標を末尾に繰り返した「経度,緯度,0」の空白区切り
    """
    closed_points = [*points, points[0]]
    return " ".join(f"{point.longitude},{point.latitude},0" for point in closed_points)


def loop_to_submission_place_mark(loop: Loop) -> str:
    return SUBMISSION_PLACE_MARK_TEMPLATE.format(
        name=loop.name,
        style_id=SUBMISSION_STYLE_MAP_ID,
        coordinates=points_to_submission_coordinates(loop.points),
    )


def folder_to_submission_kml(folder: Folder) -> str:
    place_marks = "\n".join(loop_to_submission_place_mark(loop) for loop in folder.loops)
    return SUBMISSION_FOLDER_TEMPLATE.format(name=folder.name, place_marks=place_marks)


def landing_range_to_submission_kml(landing_range: LandingRange) -> str:
    """審査提出用の落下範囲KMLを返す

    Args:
        landing_range: 射角ごとのFolderと風速ごとのLoopを持つ落下範囲

    Returns:
        str: 提出例と同じStyleMapとPolygon形式のKML
    """
    folders = "\n".join(folder_to_submission_kml(folder) for folder in landing_range.folders)
    return SUBMISSION_KML_TEMPLATE.format(name=landing_range.name, folders=folders)
