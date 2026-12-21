"""make_reportの出力から頂点到達以降の対気速度を集計する

先に scripts.make_report を実行してから、このスクリプトを実行する
"""

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

RAW_DIR = Path("output") / "report" / "raw"
OUTPUT_PATH = Path("output") / "summary.json"
SECONDS_AFTER_APEX = 2.0

FILE_PATTERN = re.compile(
    r"launcher_elevation_(?P<elevation>[\d.]+)"
    r"_wind_speed_(?P<speed>[\d.]+)"
    r"_wind_direction_(?P<direction>[\d.]+)"
    r"_parachute_(?P<parachute>on|off)\.csv",
)

VALUE_KEYS = ["max_airspeed_after_apex", "airspeed_at_apex_plus_2s"]


def analyze(result: pd.DataFrame) -> dict[str, float]:
    """1ケース分のシミュレーション結果を集計する

    Args:
        result (pd.DataFrame): シミュレーション結果

    Returns:
        dict[str, float]: 頂点時刻、頂点以降の最大対気速度とその時刻、頂点2秒後の対気速度
    """
    airspeed = np.linalg.norm(
        result[[f"velocity_air_body_frame_{axis}" for axis in "xyz"]].to_numpy(),
        axis=1,
    )
    time = result["time"].to_numpy()
    # position_dは下向き正なので、最小の点が頂点
    apex = int(result["position_d"].to_numpy().argmin())
    fastest = apex + int(airspeed[apex:].argmax())
    return {
        "apex_time": float(time[apex]),
        "max_airspeed_after_apex": float(airspeed[fastest]),
        "max_airspeed_time": float(time[fastest]),
        "airspeed_at_apex_plus_2s": float(np.interp(time[apex] + SECONDS_AFTER_APEX, time, airspeed)),
    }


def summarize(cases: list[dict]) -> dict:
    """パラシュートの有無ごとに、各値が最大・最小となるケースを抜き出す

    Args:
        cases (list[dict]): 全ケースの集計結果

    Returns:
        dict: パラシュートの有無、値の種類、max/minの順に引ける辞書
    """
    summary = {}
    for parachute in sorted({case["parachute"] for case in cases}):
        group = [case for case in cases if case["parachute"] == parachute]
        summary[f"parachute_{parachute}"] = {
            key: {
                "max": max(group, key=lambda case: case[key]),
                "min": min(group, key=lambda case: case[key]),
            }
            for key in VALUE_KEYS
        }
    return summary


def run() -> None:
    cases = []
    for path in sorted(RAW_DIR.glob("*.csv")):
        match = FILE_PATTERN.fullmatch(path.name)
        if match is None:
            continue
        cases.append(
            {
                "parachute": match["parachute"],
                "launcher_elevation": float(match["elevation"]),
                "wind_speed": float(match["speed"]),
                "wind_direction": float(match["direction"]),
                **analyze(pd.read_csv(path)),
            },
        )
    if not cases:
        err_msg = f"{RAW_DIR}に結果がありません。先にscripts.make_reportを実行してください"
        raise FileNotFoundError(err_msg)
    body = {"summary": summarize(cases), "cases": cases}
    OUTPUT_PATH.write_text(json.dumps(body, indent=2), encoding="utf-8")


if __name__ == "__main__":
    run()
