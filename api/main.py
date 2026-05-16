from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

from fastapi import Body, FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse

import panchanga  # this is ../panchanga.py


app = FastAPI(
    title="Drik Panchanga API",
    version="1.0.0",
    description="FastAPI wrapper around webresh/drik-panchanga (Swiss Ephemeris).",
)


_V2_PANCHANGA_REQUEST_EXAMPLE = {
    "latitude": 12.9716,
    "longitude": 77.5946,
    "datetime": "2025-11-13T12:00:00.000Z",
    "aayanamasa": 1,
    "language": "en",
    "output_timezone": "Asia/Kolkata",
    "options": {
        "la": "en",
        "output_timezone": "Asia/Kolkata",
    },
}

_V2_PANCHANGA_SUCCESS_EXAMPLE = {
    "status": "ok",
    "data": {
        "vaara": "Thursday",
        "nakshatra": [
            {
                "id": 10,
                "name": "Magha",
                "lord": {
                    "id": 102,
                    "name": "Ketu",
                    "vedic_name": "Ketu",
                },
                "start": "2025-11-12T18:35:30+05:30",
                "end": "2025-11-13T19:38:16+05:30",
            }
        ],
        "tithi": [
            {
                "id": 39,
                "index": 0,
                "name": "Navami",
                "paksha": "Krishna Paksha",
                "start": "2025-11-12T22:58:56+05:30",
                "end": "2025-11-13T23:34:33+05:30",
            }
        ],
        "karana": [
            {
                "id": 5,
                "index": 0,
                "name": "Taitila",
                "start": "2025-11-12T22:58:56+05:30",
                "end": "2025-11-13T11:11:17+05:30",
            }
        ],
        "yoga": [
            {
                "id": 25,
                "name": "Brahma",
                "start": "2025-11-12T08:02:21+05:30",
                "end": "2025-11-13T06:57:44+05:30",
            }
        ],
        "sunrise": "2025-11-13T06:21:00+05:30",
        "sunset": "2025-11-13T17:46:39+05:30",
        "moonrise": "2025-11-14T01:28:51+05:30",
        "moonset": "2025-11-14T14:01:40+05:30",
        "auspicious_period": [
            {
                "id": 1,
                "name": "Abhijit Muhurat",
                "type": "Auspicious",
                "period": [
                    {
                        "start": "2025-11-13T11:58:00+05:30",
                        "end": "2025-11-13T12:46:00+05:30",
                    }
                ],
            }
        ],
        "inauspicious_period": [
            {
                "id": 101,
                "name": "Rahu Kalam",
                "type": "Inauspicious",
                "period": [
                    {
                        "start": "2025-11-13T13:30:00+05:30",
                        "end": "2025-11-13T15:00:00+05:30",
                    }
                ],
            }
        ],
    },
}

_V2_PANCHANGA_VALIDATION_ERROR_EXAMPLE = {
    "status": "error",
    "message": "Validation failed",
    "validation": [
        {
            "field": "aayanamasa",
            "message": "Unsupported value. Expected one of: 1, 3, 5",
        }
    ],
}

_V2_PANCHANGA_SERVER_ERROR_EXAMPLE = {
    "status": "error",
    "message": "Internal server error",
}


_NAMES: Dict[str, Dict[str, str]] = {}
try:
    names_path = Path(__file__).resolve().parents[1] / "sanskrit_names.json"
    with names_path.open("r", encoding="utf-8") as f:
        _NAMES = json.load(f)
except Exception:
    _NAMES = {}


def _fmt_time(dms):
    """Convert [h, m, s] list to 'HH:MM:SS' string; hours may be > 24."""
    if not dms or len(dms) != 3:
        return None
    h, m, s = [int(x) for x in dms]
    return f"{h:02d}:{m:02d}:{s:02d}"


def _name(bucket: str, num: int):
    return _NAMES.get(bucket, {}).get(str(int(num)))


_ENGLISH_VARA = [
    "Sunday",
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
]

_NAKSHATRA_NAMES_EN = {
    1: "Ashwini",
    2: "Bharani",
    3: "Krittika",
    4: "Rohini",
    5: "Mrigashirsha",
    6: "Ardra",
    7: "Punarvasu",
    8: "Pushya",
    9: "Ashlesha",
    10: "Magha",
    11: "Purva Phalguni",
    12: "Uttara Phalguni",
    13: "Hasta",
    14: "Chitra",
    15: "Swati",
    16: "Vishakha",
    17: "Anuradha",
    18: "Jyeshtha",
    19: "Moola",
    20: "Purva Ashadha",
    21: "Uttara Ashadha",
    22: "Shravana",
    23: "Dhanishtha",
    24: "Shatabhisha",
    25: "Purva Bhadrapada",
    26: "Uttara Bhadrapada",
    27: "Revati",
}

_NAKSHATRA_LORDS = {
    1: {"id": 102, "name": "Ketu", "vedic_name": "Ketu"},
    2: {"id": 101, "name": "Venus", "vedic_name": "Shukra"},
    3: {"id": 100, "name": "Sun", "vedic_name": "Surya"},
    4: {"id": 104, "name": "Moon", "vedic_name": "Chandra"},
    5: {"id": 103, "name": "Mars", "vedic_name": "Mangala"},
    6: {"id": 105, "name": "Rahu", "vedic_name": "Rahu"},
    7: {"id": 106, "name": "Jupiter", "vedic_name": "Guru"},
    8: {"id": 107, "name": "Saturn", "vedic_name": "Shani"},
    9: {"id": 108, "name": "Mercury", "vedic_name": "Budha"},
    10: {"id": 102, "name": "Ketu", "vedic_name": "Ketu"},
    11: {"id": 101, "name": "Venus", "vedic_name": "Shukra"},
    12: {"id": 100, "name": "Sun", "vedic_name": "Surya"},
    13: {"id": 104, "name": "Moon", "vedic_name": "Chandra"},
    14: {"id": 103, "name": "Mars", "vedic_name": "Mangala"},
    15: {"id": 105, "name": "Rahu", "vedic_name": "Rahu"},
    16: {"id": 106, "name": "Jupiter", "vedic_name": "Guru"},
    17: {"id": 107, "name": "Saturn", "vedic_name": "Shani"},
    18: {"id": 108, "name": "Mercury", "vedic_name": "Budha"},
    19: {"id": 102, "name": "Ketu", "vedic_name": "Ketu"},
    20: {"id": 101, "name": "Venus", "vedic_name": "Shukra"},
    21: {"id": 100, "name": "Sun", "vedic_name": "Surya"},
    22: {"id": 104, "name": "Moon", "vedic_name": "Chandra"},
    23: {"id": 103, "name": "Mars", "vedic_name": "Mangala"},
    24: {"id": 105, "name": "Rahu", "vedic_name": "Rahu"},
    25: {"id": 106, "name": "Jupiter", "vedic_name": "Guru"},
    26: {"id": 107, "name": "Saturn", "vedic_name": "Shani"},
    27: {"id": 108, "name": "Mercury", "vedic_name": "Budha"},
}

_TITHI_NAMES_EN = {
    1: "Prathama",
    2: "Dwitiya",
    3: "Tritiya",
    4: "Chaturthi",
    5: "Panchami",
    6: "Shashthi",
    7: "Saptami",
    8: "Ashtami",
    9: "Navami",
    10: "Dashami",
    11: "Ekadashi",
    12: "Dwadashi",
    13: "Trayodashi",
    14: "Chaturdashi",
    15: "Purnima",
    16: "Prathama",
    17: "Dwitiya",
    18: "Tritiya",
    19: "Chaturthi",
    20: "Panchami",
    21: "Shashthi",
    22: "Saptami",
    23: "Ashtami",
    24: "Navami",
    25: "Dashami",
    26: "Ekadashi",
    27: "Dwadashi",
    28: "Trayodashi",
    29: "Chaturdashi",
    30: "Amavasya",
}

_TITHI_NAMES_BY_PAKSHA_INDEX = {
    1: "Prathama",
    2: "Dwitiya",
    3: "Tritiya",
    4: "Chaturthi",
    5: "Panchami",
    6: "Shashthi",
    7: "Saptami",
    8: "Ashtami",
    9: "Navami",
    10: "Dashami",
    11: "Ekadashi",
    12: "Dwadashi",
    13: "Trayodashi",
    14: "Chaturdashi",
    15: "Purnima",
}

_YOGA_NAMES_EN = {
    1: "Vishkambha",
    2: "Priti",
    3: "Ayushman",
    4: "Saubhagya",
    5: "Shobhana",
    6: "Atiganda",
    7: "Sukarma",
    8: "Dhriti",
    9: "Shoola",
    10: "Ganda",
    11: "Vriddhi",
    12: "Dhruva",
    13: "Vyaghata",
    14: "Harshana",
    15: "Vajra",
    16: "Siddhi",
    17: "Vyatipata",
    18: "Variyana",
    19: "Parigha",
    20: "Shiva",
    21: "Siddha",
    22: "Sadhya",
    23: "Shubha",
    24: "Shukla",
    25: "Brahma",
    26: "Indra",
    27: "Vaidhriti",
}

_KARANA_PUBLIC_ID_BY_NAME = {
    "Bava": 1,
    "Balava": 2,
    "Taitila": 3,
    "Garaja": 4,
    "Vanija": 5,
    "Vishti": 6,
    "Shakuni": 7,
    "Chatushpada": 8,
    "Naga": 9,
    "Kimstughna": 10,
    "Kaulava": 11,
}

_KARANA_PUBLIC_NAME_BY_RAW = {
    1: "Kimstughna",
    2: "Bava",
    3: "Balava",
    4: "Kaulava",
    5: "Taitila",
    6: "Garaja",
    7: "Vanija",
    8: "Vishti",
    58: "Shakuni",
    59: "Chatushpada",
    60: "Naga",
}

_AYANAMSA_MAP = {
    1: "lahiri",
    3: "krishnamurti",
    5: "raman",
}


def _error_response(status_code: int, message: str, validation: Optional[List[Dict[str, str]]] = None):
    payload: Dict[str, Any] = {"status": "error", "message": message}
    if validation:
        payload["validation"] = validation
    return JSONResponse(status_code=status_code, content=payload)


def _parse_iso_datetime(value: Any) -> datetime:
    if not isinstance(value, str) or not value:
        raise ValueError("Invalid ISO-8601 timestamp")
    iso_value = value.replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(iso_value)
    except ValueError as exc:
        raise ValueError("Invalid ISO-8601 timestamp") from exc
    if parsed.tzinfo is None:
        raise ValueError("Invalid ISO-8601 timestamp")
    return parsed


def _resolve_output_timezone(output_timezone_name: Optional[str], dt: datetime):
    if output_timezone_name:
        return ZoneInfo(output_timezone_name)
    return dt.tzinfo


def _resolve_calculation_timezone(request_dt: datetime):
    if request_dt.tzinfo is None:
        raise ValueError("Invalid ISO-8601 timestamp")
    return request_dt.tzinfo


def _civil_day_bounds(local_date: date, tzinfo) -> Tuple[datetime, datetime]:
    day_start = datetime(local_date.year, local_date.month, local_date.day, tzinfo=tzinfo)
    return day_start, day_start + timedelta(days=1)


def _coerce_ayanamsa(value: Any) -> str:
    if isinstance(value, bool):
        raise ValueError("Unsupported value. Expected one of: 1, 3, 5")
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    if isinstance(value, str):
        stripped = value.strip()
        if stripped.isdigit():
            value = int(stripped)
    if isinstance(value, int) and value in _AYANAMSA_MAP:
        return _AYANAMSA_MAP[value]
    raise ValueError("Unsupported value. Expected one of: 1, 3, 5")


def _hours_to_local_datetime(local_date: date, hours: float, tzinfo) -> datetime:
    return datetime(local_date.year, local_date.month, local_date.day, tzinfo=tzinfo) + timedelta(hours=hours)


def _dms_to_local_datetime(local_date: date, dms: List[int], tzinfo) -> datetime:
    return _hours_to_local_datetime(local_date, dms[0] + dms[1] / 60.0 + dms[2] / 3600.0, tzinfo)


def _jd_to_local_datetime(jd_value: float, tzinfo, jd_kind: str = "absolute") -> datetime:
    year, month, day, hours = panchanga.jd_to_gregorian(jd_value)
    if jd_kind == "local":
        return datetime(year, month, day, tzinfo=tzinfo) + timedelta(hours=hours)
    if jd_kind == "absolute":
        utc_dt = datetime(year, month, day, tzinfo=timezone.utc) + timedelta(hours=hours)
        return utc_dt.astimezone(tzinfo)
    raise ValueError("Unsupported jd_kind. Expected one of: absolute, local")


def _jd_local_to_iso(local_jd: float, calculation_tzinfo, output_tzinfo) -> str:
    return _jd_to_local_datetime(local_jd, calculation_tzinfo, jd_kind="local").astimezone(output_tzinfo).isoformat(timespec="seconds")


def _datetime_to_jd_and_place(
    request_dt: datetime,
    latitude: float,
    longitude: float,
    calculation_tzinfo=None,
):
    tzinfo = calculation_tzinfo or _resolve_calculation_timezone(request_dt)
    calc_dt = request_dt.astimezone(tzinfo)
    local_date = calc_dt.date()
    tz_offset = calc_dt.utcoffset()
    tz_offset_hours = 0.0 if tz_offset is None else tz_offset.total_seconds() / 3600.0
    dt = panchanga.Date(local_date.year, local_date.month, local_date.day)
    jd = panchanga.gregorian_to_jd(dt)
    place = panchanga.Place(latitude, longitude, tz_offset_hours)
    return local_date, jd, place


def _build_calculation_context(
    request_datetime: datetime,
    latitude: float,
    longitude: float,
    output_timezone_name: Optional[str],
) -> Dict[str, Any]:
    calculation_tzinfo = _resolve_calculation_timezone(request_datetime)
    output_tzinfo = _resolve_output_timezone(output_timezone_name, request_datetime)
    civil_date, jd_for_date_anchor, place = _datetime_to_jd_and_place(request_datetime, latitude, longitude, calculation_tzinfo)
    day_start, day_end = _civil_day_bounds(civil_date, calculation_tzinfo)
    return {
        "civil_date": civil_date,
        "calculation_tzinfo": calculation_tzinfo,
        "output_tzinfo": output_tzinfo,
        "place": place,
        "jd_for_date_anchor": jd_for_date_anchor,
        "civil_day_start": day_start,
        "civil_day_end": day_end,
        "day_start_jd": jd_for_date_anchor,
        "day_end_jd": jd_for_date_anchor + 1.0,
    }


def _dms_to_hours(dms: Any) -> float:
    if not isinstance(dms, (list, tuple)) or len(dms) != 3:
        raise ValueError("Expected [hour, minute, second] time value")
    return float(dms[0]) + float(dms[1]) / 60.0 + float(dms[2]) / 3600.0


def _raw_boundary_events(base_jd: float, raw_values: List[Any]) -> List[Dict[str, Any]]:
    events: List[Dict[str, Any]] = []
    if len(raw_values) >= 2:
        events.append({"id": int(raw_values[0]), "jd": base_jd + _dms_to_hours(raw_values[1]) / 24.0})
    if len(raw_values) >= 4:
        events.append({"id": int(raw_values[2]), "jd": base_jd + _dms_to_hours(raw_values[3]) / 24.0})
    return events


def _dedupe_sorted_boundaries(boundaries: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    deduped: Dict[float, Dict[str, Any]] = {}
    for boundary in boundaries:
        key = round(float(boundary["jd"]), 12)
        deduped[key] = {"id": int(boundary["id"]), "jd": float(boundary["jd"])}
    return [deduped[key] for key in sorted(deduped)]


def _collect_boundaries(
    raw_fetcher: Callable[[float], List[Any]],
    jd: float,
    window_start: float,
    window_end: float,
    initial_span: int = 1,
    max_span: int = 4,
) -> List[Dict[str, Any]]:
    last_boundaries: List[Dict[str, Any]] = []
    for span in range(initial_span, max_span + 1):
        boundaries: List[Dict[str, Any]] = []
        for offset in range(-span, span + 1):
            base_jd = jd + offset
            boundaries.extend(_raw_boundary_events(base_jd, raw_fetcher(base_jd)))
        ordered = _dedupe_sorted_boundaries(boundaries)
        if not ordered:
            continue
        has_left_boundary = any(item["jd"] <= window_start for item in ordered)
        has_right_boundary = any(item["jd"] >= window_end for item in ordered)
        last_boundaries = ordered
        if has_left_boundary and has_right_boundary:
            return ordered
    return last_boundaries


def _collect_tithi_boundaries(jd: float, place, window_start: float, window_end: float) -> List[Dict[str, Any]]:
    return _collect_boundaries(lambda base_jd: panchanga.tithi(base_jd, place), jd, window_start, window_end)


def _collect_nakshatra_boundaries(jd: float, place, window_start: float, window_end: float) -> List[Dict[str, Any]]:
    return _collect_boundaries(lambda base_jd: panchanga.nakshatra(base_jd, place), jd, window_start, window_end)


def _collect_yoga_boundaries(jd: float, place, window_start: float, window_end: float) -> List[Dict[str, Any]]:
    return _collect_boundaries(lambda base_jd: panchanga.yoga(base_jd, place), jd, window_start, window_end)


def _collect_karana_boundaries(jd: float, place, window_start: float, window_end: float) -> List[Dict[str, Any]]:
    if hasattr(panchanga, "karana_transitions"):
        transitions = panchanga.karana_transitions(
            jd,
            place,
            window_start=window_start - 1.0,
            window_end=window_end + 1.0,
        )
        if transitions:
            return _dedupe_sorted_boundaries([{"id": int(item[0]), "jd": float(item[1])} for item in transitions])
    return _collect_boundaries(lambda base_jd: panchanga.karana(base_jd, place), jd, window_start, window_end)


def _interval_overlaps_window(start: float, end: float, window_start: float, window_end: float) -> bool:
    return end > window_start and start < window_end


def _clip_interval_to_window(start, end, window_start, window_end):
    return max(start, window_start), min(end, window_end)


def _intervals_from_boundaries(
    boundaries: List[Dict[str, Any]],
    window_start: float,
    window_end: float,
    clip_to_window: bool = True,
):
    intervals: List[Dict[str, Any]] = []
    if len(boundaries) < 2:
        return intervals
    for index in range(1, len(boundaries)):
        start = float(boundaries[index - 1]["jd"])
        end = float(boundaries[index]["jd"])
        if end <= start:
            continue
        if not _interval_overlaps_window(start, end, window_start, window_end):
            continue
        if clip_to_window:
            start, end = _clip_interval_to_window(start, end, window_start, window_end)
            if end <= start:
                continue
        intervals.append({"id": int(boundaries[index]["id"]), "start_jd": start, "end_jd": end})
    return intervals


def _paksha_label(tithi_num: int) -> str:
    return "Shukla Paksha" if 1 <= tithi_num <= 15 else "Krishna Paksha"


def _tithi_public_id(tithi_num: int) -> int:
    if 1 <= tithi_num <= 15:
        return tithi_num
    return 30 + ((tithi_num - 1) % 15) + 1


def _tithi_public_name(tithi_num: int) -> str:
    return _TITHI_NAMES_BY_PAKSHA_INDEX[((tithi_num - 1) % 15) + 1]


def _karana_public_name(raw_karana_num: int) -> str:
    if raw_karana_num in _KARANA_PUBLIC_NAME_BY_RAW:
        return _KARANA_PUBLIC_NAME_BY_RAW[raw_karana_num]
    cycle_position = ((raw_karana_num - 2) % 7) + 2
    return _KARANA_PUBLIC_NAME_BY_RAW[cycle_position]


def _karana_public_id(raw_karana_num: int) -> int:
    public_name = _karana_public_name(raw_karana_num)
    return _KARANA_PUBLIC_ID_BY_NAME[public_name]


def _normalize_tithi_entries(
    jd: float,
    place,
    day_start_jd: float,
    day_end_jd: float,
    calculation_tzinfo,
    output_tzinfo,
):
    boundaries = _collect_tithi_boundaries(jd, place, day_start_jd, day_end_jd)
    intervals = _intervals_from_boundaries(boundaries, day_start_jd, day_end_jd, clip_to_window=True)
    entries = []
    for index, interval in enumerate(intervals):
        tithi_num = interval["id"]
        entries.append(
            {
                "id": _tithi_public_id(tithi_num),
                "index": index,
                "name": _tithi_public_name(tithi_num),
                "paksha": _paksha_label(tithi_num),
                "start": _jd_local_to_iso(interval["start_jd"], calculation_tzinfo, output_tzinfo),
                "end": _jd_local_to_iso(interval["end_jd"], calculation_tzinfo, output_tzinfo),
            }
        )
    return entries


def _normalize_nakshatra_entries(
    jd: float,
    place,
    day_start_jd: float,
    day_end_jd: float,
    calculation_tzinfo,
    output_tzinfo,
):
    boundaries = _collect_nakshatra_boundaries(jd, place, day_start_jd, day_end_jd)
    intervals = _intervals_from_boundaries(boundaries, day_start_jd, day_end_jd, clip_to_window=True)
    entries = []
    for interval in intervals:
        nak_num = interval["id"]
        entries.append(
            {
                "id": nak_num,
                "name": _NAKSHATRA_NAMES_EN.get(nak_num, _name("nakshatras", nak_num)),
                "lord": _NAKSHATRA_LORDS.get(nak_num),
                "start": _jd_local_to_iso(interval["start_jd"], calculation_tzinfo, output_tzinfo),
                "end": _jd_local_to_iso(interval["end_jd"], calculation_tzinfo, output_tzinfo),
            }
        )
    return entries


def _normalize_yoga_entries(
    jd: float,
    place,
    day_start_jd: float,
    day_end_jd: float,
    calculation_tzinfo,
    output_tzinfo,
):
    boundaries = _collect_yoga_boundaries(jd, place, day_start_jd, day_end_jd)
    intervals = _intervals_from_boundaries(boundaries, day_start_jd, day_end_jd, clip_to_window=True)
    entries = []
    for interval in intervals:
        yoga_num = interval["id"]
        entries.append(
            {
                "id": yoga_num,
                "name": _YOGA_NAMES_EN.get(yoga_num, _name("yogas", yoga_num)),
                "start": _jd_local_to_iso(interval["start_jd"], calculation_tzinfo, output_tzinfo),
                "end": _jd_local_to_iso(interval["end_jd"], calculation_tzinfo, output_tzinfo),
            }
        )
    return entries


def _normalize_karana_entries(
    jd: float,
    place,
    day_start_jd: float,
    day_end_jd: float,
    calculation_tzinfo,
    output_tzinfo,
):
    boundaries = _collect_karana_boundaries(jd, place, day_start_jd, day_end_jd)
    intervals = _intervals_from_boundaries(boundaries, day_start_jd, day_end_jd, clip_to_window=True)
    entries = []
    for index, interval in enumerate(intervals):
        karana_num = interval["id"]
        entries.append(
            {
                "id": _karana_public_id(karana_num),
                "index": index,
                "name": _karana_public_name(karana_num),
                "start": _jd_local_to_iso(interval["start_jd"], calculation_tzinfo, output_tzinfo),
                "end": _jd_local_to_iso(interval["end_jd"], calculation_tzinfo, output_tzinfo),
            }
        )
    return entries


def _value_to_local_datetime(local_date: date, value: Any, calculation_tzinfo) -> datetime:
    if isinstance(value, (int, float)):
        return _hours_to_local_datetime(local_date, float(value), calculation_tzinfo)
    return _dms_to_local_datetime(local_date, value, calculation_tzinfo)


def _local_time_pair_to_iso(local_date: date, pair, calculation_tzinfo, output_tzinfo):
    start_dt = _value_to_local_datetime(local_date, pair[0], calculation_tzinfo).astimezone(output_tzinfo)
    end_dt = _value_to_local_datetime(local_date, pair[1], calculation_tzinfo).astimezone(output_tzinfo)
    return {"start": start_dt.isoformat(timespec="seconds"), "end": end_dt.isoformat(timespec="seconds")}


def _durmuhurtam_to_periods(local_date: date, periods, calculation_tzinfo, output_tzinfo):
    start_hours, end_hours = periods
    result = []
    for start_hour, end_hour in zip(start_hours, end_hours):
        if start_hour and end_hour:
            start_dt = _hours_to_local_datetime(local_date, start_hour, calculation_tzinfo).astimezone(output_tzinfo)
            end_dt = _hours_to_local_datetime(local_date, end_hour, calculation_tzinfo).astimezone(output_tzinfo)
            result.append(
                {
                    "start": start_dt.isoformat(timespec="seconds"),
                    "end": end_dt.isoformat(timespec="seconds"),
                }
            )
    return result


def _build_period_entry(entry_id: int, name: str, kind: str, periods: List[Dict[str, str]]):
    return {"id": entry_id, "name": name, "type": kind, "period": periods}


def _jd_interval_to_local_datetimes(start_jd: float, end_jd: float, calculation_tzinfo, output_tzinfo, jd_kind: str = "local"):
    start_dt = _jd_to_local_datetime(start_jd, calculation_tzinfo, jd_kind=jd_kind).astimezone(output_tzinfo)
    end_dt = _jd_to_local_datetime(end_jd, calculation_tzinfo, jd_kind=jd_kind).astimezone(output_tzinfo)
    return start_dt, end_dt


def _split_interval_at_midnight_if_needed(start_dt: datetime, end_dt: datetime) -> List[Tuple[datetime, datetime]]:
    if end_dt <= start_dt:
        return []
    if start_dt.date() == end_dt.date():
        return [(start_dt, end_dt)]
    intervals: List[Tuple[datetime, datetime]] = []
    cursor = start_dt
    while cursor.date() < end_dt.date():
        next_midnight = datetime(cursor.year, cursor.month, cursor.day, tzinfo=cursor.tzinfo) + timedelta(days=1)
        intervals.append((cursor, next_midnight))
        cursor = next_midnight
    intervals.append((cursor, end_dt))
    return intervals


def _normalize_raw_jd_periods_to_civil_day(
    raw_periods: List[List[float]],
    window_start: datetime,
    window_end: datetime,
    calculation_tzinfo,
    output_tzinfo,
    split_midnight: bool = True,
) -> List[Dict[str, str]]:
    normalized_segments: List[Tuple[datetime, datetime]] = []
    for period in raw_periods:
        if not isinstance(period, (list, tuple)) or len(period) != 2:
            continue
        start_jd = float(period[0])
        end_jd = float(period[1])
        if end_jd <= start_jd:
            continue

        # Raw Amrit/Varjyam intervals from the engine are local JD intervals.
        start_local_dt = _jd_to_local_datetime(start_jd, calculation_tzinfo, jd_kind="local")
        end_local_dt = _jd_to_local_datetime(end_jd, calculation_tzinfo, jd_kind="local")
        if end_local_dt <= start_local_dt:
            continue
        if not _interval_overlaps_window(start_local_dt, end_local_dt, window_start, window_end):
            continue

        clipped_start_local, clipped_end_local = _clip_interval_to_window(start_local_dt, end_local_dt, window_start, window_end)
        if clipped_end_local <= clipped_start_local:
            continue

        start_dt = clipped_start_local.astimezone(output_tzinfo)
        end_dt = clipped_end_local.astimezone(output_tzinfo)
        if split_midnight:
            normalized_segments.extend(_split_interval_at_midnight_if_needed(start_dt, end_dt))
        else:
            normalized_segments.append((start_dt, end_dt))

    deduped: Dict[Tuple[str, str], Tuple[datetime, datetime]] = {}
    for start_dt, end_dt in normalized_segments:
        if end_dt <= start_dt:
            continue
        key = (
            start_dt.isoformat(timespec="seconds"),
            end_dt.isoformat(timespec="seconds"),
        )
        deduped[key] = (start_dt, end_dt)

    ordered = sorted(deduped.values(), key=lambda item: item[0])
    return [
        {
            "start": start_dt.isoformat(timespec="seconds"),
            "end": end_dt.isoformat(timespec="seconds"),
        }
        for start_dt, end_dt in ordered
    ]


def _normalize_periods(
    jd: float,
    place,
    local_date: date,
    calculation_tzinfo,
    output_tzinfo,
):
    # Default Panchanga day window is sunrise -> next sunrise.
    sunrise_jd = panchanga.sunrise(jd, place)[0]
    next_sunrise_jd = panchanga.sunrise(jd + 1, place)[0]
    window_start = _jd_to_local_datetime(sunrise_jd, calculation_tzinfo, jd_kind="local")
    window_end = _jd_to_local_datetime(next_sunrise_jd, calculation_tzinfo, jd_kind="local")

    amrit_raw: List[List[float]] = []
    varjyam_raw: List[List[float]] = []
    for offset in (-1, 0, 1):
        amrit_raw.extend(panchanga.amrit_kalam(jd + offset, place))
        varjyam_raw.extend(panchanga.varjyam(jd + offset, place))

    auspicious = [
        _build_period_entry(
            1,
            "Abhijit Muhurat",
            "Auspicious",
            [_local_time_pair_to_iso(local_date, panchanga.abhijit_muhurta(jd, place), calculation_tzinfo, output_tzinfo)],
        ),
        _build_period_entry(
            2,
            "Brahma Muhurta",
            "Auspicious",
            [_local_time_pair_to_iso(local_date, panchanga.brahma_muhurta(jd, place, mode="provider_compatible"), calculation_tzinfo, output_tzinfo)],
        ),
        _build_period_entry(
            3,
            "Pratah Sandhya",
            "Auspicious",
            [_local_time_pair_to_iso(local_date, panchanga.pratah_sandhya(jd, place), calculation_tzinfo, output_tzinfo)],
        ),
        _build_period_entry(
            4,
            "Nishita Muhurta",
            "Auspicious",
            [_local_time_pair_to_iso(local_date, panchanga.nishita_muhurta(jd, place), calculation_tzinfo, output_tzinfo)],
        ),
        _build_period_entry(
            5,
            "Vijaya Muhurta",
            "Auspicious",
            [_local_time_pair_to_iso(local_date, panchanga.vijaya_muhurta(jd, place), calculation_tzinfo, output_tzinfo)],
        ),
        _build_period_entry(
            6,
            "Amrit Kalam",
            "Auspicious",
            _normalize_raw_jd_periods_to_civil_day(
                amrit_raw,
                window_start,
                window_end,
                calculation_tzinfo,
                output_tzinfo,
                split_midnight=True,
            ),
        ),
    ]
    inauspicious = [
        _build_period_entry(
            101,
            "Rahu Kalam",
            "Inauspicious",
            [_local_time_pair_to_iso(local_date, panchanga.rahu_kalam(jd, place), calculation_tzinfo, output_tzinfo)],
        ),
        _build_period_entry(
            102,
            "Yamaganda Kalam",
            "Inauspicious",
            [_local_time_pair_to_iso(local_date, panchanga.yamaganda_kalam(jd, place), calculation_tzinfo, output_tzinfo)],
        ),
        _build_period_entry(
            103,
            "Gulika Kalam",
            "Inauspicious",
            [_local_time_pair_to_iso(local_date, panchanga.gulika_kalam(jd, place), calculation_tzinfo, output_tzinfo)],
        ),
        _build_period_entry(
            104,
            "Durmuhurtam",
            "Inauspicious",
            _durmuhurtam_to_periods(local_date, panchanga.durmuhurtam(jd, place), calculation_tzinfo, output_tzinfo),
        ),
        _build_period_entry(
            105,
            "Varjyam",
            "Inauspicious",
            _normalize_raw_jd_periods_to_civil_day(
                varjyam_raw,
                window_start,
                window_end,
                calculation_tzinfo,
                output_tzinfo,
                split_midnight=True,
            ),
        ),
    ]

    choghadiya = panchanga.choghadiya(jd, place)
    next_id = 200
    for label, kind in [("day", "Day Choghadiya"), ("night", "Night Choghadiya")]:
        for entry in choghadiya[label]:
            container = auspicious if entry["is_auspicious"] else inauspicious
            container.append(
                _build_period_entry(
                    next_id,
                    f"{kind} - {entry['name']}",
                    "Auspicious" if entry["is_auspicious"] else "Inauspicious",
                    [_local_time_pair_to_iso(local_date, [entry["start"], entry["end"]], calculation_tzinfo, output_tzinfo)],
                )
            )
            next_id += 1
    return auspicious, inauspicious


def compute_panchanga_v2(
    latitude: float,
    longitude: float,
    request_datetime: datetime,
    output_timezone_name: Optional[str] = None,
    aayanamasa: Any = None,
    language: Optional[str] = None,
) -> Dict[str, Any]:
    context = _build_calculation_context(request_datetime, latitude, longitude, output_timezone_name)
    local_date = context["civil_date"]
    calculation_tzinfo = context["calculation_tzinfo"]
    output_tzinfo = context["output_tzinfo"]
    place = context["place"]
    jd = context["jd_for_date_anchor"]
    day_start_jd = context["day_start_jd"]
    day_end_jd = context["day_end_jd"]

    chosen_ayanamsa = _coerce_ayanamsa(aayanamasa)
    previous_ayanamsa = panchanga.chosen_ayanamsa
    panchanga.set_chosen_ayanamsa(chosen_ayanamsa)
    try:
        sunrise_raw = panchanga.sunrise(jd, place)
        sunset_raw = panchanga.sunset(jd, place)
        moonrise_raw = panchanga.moonrise(jd, place, mode="provider_compatible")
        moonset_raw = panchanga.moonset(jd, place, mode="provider_compatible")
        vaara_raw = panchanga.vaara(jd)

        auspicious_period, inauspicious_period = _normalize_periods(
            jd,
            place,
            local_date,
            calculation_tzinfo,
            output_tzinfo,
        )

        return {
            "status": "ok",
            "data": {
                "vaara": _ENGLISH_VARA[int(vaara_raw)],
                "nakshatra": _normalize_nakshatra_entries(jd, place, day_start_jd, day_end_jd, calculation_tzinfo, output_tzinfo),
                "tithi": _normalize_tithi_entries(jd, place, day_start_jd, day_end_jd, calculation_tzinfo, output_tzinfo),
                "karana": _normalize_karana_entries(jd, place, day_start_jd, day_end_jd, calculation_tzinfo, output_tzinfo),
                "yoga": _normalize_yoga_entries(jd, place, day_start_jd, day_end_jd, calculation_tzinfo, output_tzinfo),
                "sunrise": _jd_local_to_iso(sunrise_raw[0], calculation_tzinfo, output_tzinfo),
                "sunset": _jd_local_to_iso(sunset_raw[0], calculation_tzinfo, output_tzinfo),
                "moonrise": (
                    _dms_to_local_datetime(local_date, moonrise_raw, calculation_tzinfo).astimezone(output_tzinfo).isoformat(timespec="seconds")
                    if moonrise_raw
                    else None
                ),
                "moonset": (
                    _dms_to_local_datetime(local_date, moonset_raw, calculation_tzinfo).astimezone(output_tzinfo).isoformat(timespec="seconds")
                    if moonset_raw
                    else None
                ),
                "auspicious_period": auspicious_period,
                "inauspicious_period": inauspicious_period,
            },
        }
    finally:
        panchanga.set_chosen_ayanamsa(previous_ayanamsa)


# --- Observance API helpers ---
def _infer_datetime_tz_offset_hours(dt_iso: Optional[str], fallback_tz_offset_hours: Optional[float]) -> Optional[float]:
    if not dt_iso:
        return fallback_tz_offset_hours
    try:
        parsed = datetime.fromisoformat(dt_iso.replace("Z", "+00:00"))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Invalid ISO datetime") from exc
    if parsed.tzinfo is not None and parsed.utcoffset() is not None:
        return parsed.utcoffset().total_seconds() / 3600.0
    return fallback_tz_offset_hours


def _deprecated_date_to_datetime(prefix: str, year: Optional[int], month: Optional[int], day: Optional[int]) -> Optional[str]:
    if year is None and month is None and day is None:
        return None
    if year is None or month is None or day is None:
        raise HTTPException(status_code=422, detail=f"{prefix}_year, {prefix}_month, and {prefix}_day must be supplied together")
    try:
        parsed_date = date(year, month, day)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid {prefix} date: {exc}") from exc
    return f"{parsed_date.isoformat()}T00:00:00"


def _deprecated_from_date(from_year: Optional[int], from_month: Optional[int], from_day: Optional[int]) -> Optional[date]:
    if from_year is None and from_month is None and from_day is None:
        return None
    if from_year is None or from_month is None or from_day is None:
        raise HTTPException(status_code=422, detail="from_year, from_month, and from_day must be supplied together")
    try:
        return date(from_year, from_month, from_day)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid from date: {exc}") from exc


def _parse_search_from_date(value: Optional[str], legacy_value: Optional[date]) -> Optional[date]:
    if value:
        try:
            return date.fromisoformat(value)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="search_from_date must be YYYY-MM-DD") from exc
    return legacy_value


def _build_place(lat: Optional[float], lon: Optional[float], tz_offset_hours: Optional[float], field_prefix: str):
    missing = []
    if lat is None:
        missing.append(f"{field_prefix}_lat")
    if lon is None:
        missing.append(f"{field_prefix}_lon")
    if tz_offset_hours is None:
        missing.append(f"{field_prefix}_tz_offset_hours")
    if missing:
        raise HTTPException(status_code=422, detail=f"Missing required parameter(s): {', '.join(missing)}")
    return panchanga.Place(float(lat), float(lon), float(tz_offset_hours))


def _add_response_warnings(payload: Dict[str, Any], warnings: List[str]) -> Dict[str, Any]:
    if not warnings:
        return payload
    combined = list(payload.get("warnings", [])) + warnings
    payload["warnings"] = sorted(set(combined))
    payload["requires_pandit_confirmation"] = bool(payload.get("requires_pandit_confirmation")) or any("Deprecated" in item for item in warnings)
    return payload


def _observance_error(exc: ValueError):
    raise HTTPException(status_code=422, detail=str(exc)) from exc


def compute_panchanga(
    year: int,
    month: int,
    day: int,
    latitude: float,
    longitude: float,
    tz_offset_hours: float,
) -> Dict[str, Any]:
    # Build Date and Place from panchanga.py
    dt = panchanga.Date(year, month, day)
    jd = panchanga.gregorian_to_jd(dt)
    place = panchanga.Place(latitude, longitude, tz_offset_hours)

    # Core angas
    tithi_raw = panchanga.tithi(jd, place)
    nak_raw = panchanga.nakshatra(jd, place)
    yoga_raw = panchanga.yoga(jd, place)
    kar_raw = panchanga.karana(jd, place)
    vaara_raw = panchanga.vaara(jd)
    masa_raw = panchanga.masa(jd, place)
    ritu_raw = panchanga.ritu(masa_raw[0] if isinstance(masa_raw, (list, tuple)) else masa_raw)
    samvatsara_raw = panchanga.samvatsara(jd, masa_raw[0] if isinstance(masa_raw, (list, tuple)) else masa_raw)

    # Sun / Moon data
    sunrise_raw = panchanga.sunrise(jd, place)    # [jd_local, [h,m,s]]
    sunset_raw = panchanga.sunset(jd, place)      # [jd_local, [h,m,s]]
    moonrise_raw = panchanga.moonrise(jd, place)  # [h,m,s]
    moonset_raw = panchanga.moonset(jd, place)    # [h,m,s]

    day_dur_raw = panchanga.day_duration(jd, place)  # [hours_float, [h,m,s]]

    # Normalize to a clean JSON structure
    tithi_dict = {
        "current_number": int(tithi_raw[0]),
        "current_name": _name("tithis", int(tithi_raw[0])),
        "current_ends_at": _fmt_time(tithi_raw[1]),
    }
    if len(tithi_raw) > 2:
        tithi_dict["leap_number"] = int(tithi_raw[2])
        tithi_dict["leap_name"] = _name("tithis", int(tithi_raw[2]))
        tithi_dict["leap_ends_at"] = _fmt_time(tithi_raw[3])

    nak_dict = {
        "current_number": int(nak_raw[0]),
        "current_name": _name("nakshatras", int(nak_raw[0])),
        "current_ends_at": _fmt_time(nak_raw[1]),
    }
    if len(nak_raw) > 2:
        nak_dict["leap_number"] = int(nak_raw[2])
        nak_dict["leap_name"] = _name("nakshatras", int(nak_raw[2]))
        nak_dict["leap_ends_at"] = _fmt_time(nak_raw[3])

    yoga_dict = {
        "current_number": int(yoga_raw[0]),
        "current_name": _name("yogas", int(yoga_raw[0])),
        "current_ends_at": _fmt_time(yoga_raw[1]),
    }
    if len(yoga_raw) > 2:
        yoga_dict["leap_number"] = int(yoga_raw[2])
        yoga_dict["leap_name"] = _name("yogas", int(yoga_raw[2]))
        yoga_dict["leap_ends_at"] = _fmt_time(yoga_raw[3])

    # karana() may return:
    # - legacy: [karana_num] or [karana_num, next_karana_num]
    # - current: [karana_num, [h, m, s]]
    karana_list = []
    karana_names = []
    karana_ends_at = None
    if isinstance(kar_raw, (list, tuple)):
        for idx, item in enumerate(kar_raw):
            if isinstance(item, (int, float, str)):
                k_num = int(item)
                karana_list.append(k_num)
                karana_names.append(_name("karanas", k_num))
            elif idx == 1 and isinstance(item, (list, tuple)) and len(item) == 3:
                karana_ends_at = _fmt_time(item)
    else:
        k_num = int(kar_raw)
        karana_list = [k_num]
        karana_names = [_name("karanas", k_num)]

    # Masa: [masa_num] or [masa_num, is_adhika]
    masa_dict: Dict[str, Any] = {}
    if isinstance(masa_raw, (list, tuple)) and len(masa_raw) > 0:
        masa_dict["number"] = int(masa_raw[0])
        if len(masa_raw) > 1:
            masa_dict["is_adhika_masa"] = bool(masa_raw[1])
    else:
        masa_dict["number"] = int(masa_raw)

    return {
        "sun_moon": {
            "sunrise": _fmt_time(sunrise_raw[1]),
            "sunset": _fmt_time(sunset_raw[1]),
            "moonrise": _fmt_time(moonrise_raw),
            "moonset": _fmt_time(moonset_raw),
            "day_duration_hours": day_dur_raw[0],
            "day_duration_hms": _fmt_time(day_dur_raw[1]),
        },
        "angams": {
            "tithi": tithi_dict,
            "nakshatra": nak_dict,
            "yoga": yoga_dict,
            "karana_numbers": karana_list,
            "karana_names": karana_names,
            "karana_ends_at": karana_ends_at,
            "vaara_number": int(vaara_raw),
            "vaara_name": _name("varas", int(vaara_raw)),
        },
        "month_year": {
            "masa_number": masa_dict["number"],
            "masa_name": _name("masas", masa_dict["number"]),
            "is_adhika_masa": masa_dict.get("is_adhika_masa", False),
            "ritu_number": int(ritu_raw),
            "ritu_name": _name("ritus", int(ritu_raw)),
            "samvatsara_number": int(samvatsara_raw),
            "samvatsara_name": _name("samvats", int(samvatsara_raw)),
        },
        "raw": {
            "tithi": tithi_raw,
            "nakshatra": nak_raw,
            "yoga": yoga_raw,
            "karana": kar_raw,
            "masa": masa_raw,
        },
    }


@app.get("/")
def root():
    return {
        "message": "Drik Panchanga API",
        "endpoints": {
            "/panchanga": "Daily panchanga for a given date/place",
            "/v2/panchanga": "Provider-style Panchanga contract with ISO timestamps and normalized intervals",
            "/next-maasikam": "Next maasikam date(s) based on exact death tithi and Aparahna overlap",
            "/next-samvatsareekam": "Next samvatsareekam date based on exact death tithi, masa, and Aparahna overlap",
            "/next-janmadinam": "Next lunar birthday by tithi, nakshatra, or both at sunrise",
        },
    }


@app.get("/panchanga")
def get_panchanga(
    year: int = Query(...),
    month: int = Query(...),
    day: int = Query(...),
    latitude: float = Query(...),
    longitude: float = Query(...),
    tz_offset_hours: float = Query(..., description="UTC offset in hours (IST = 5.5)"),
):
    try:
        d = date(year, month, day)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    data = compute_panchanga(year, month, day, latitude, longitude, tz_offset_hours)

    return {
        "input": {
            "date": d.isoformat(),
            "latitude": latitude,
            "longitude": longitude,
            "tz_offset_hours": tz_offset_hours,
        },
        "panchanga": data,
    }


@app.post(
    "/v2/panchanga",
    summary="Provider-style Panchanga endpoint",
    description=(
        "Canonical provider-facing Panchanga contract. Accepts ISO-8601 datetime, "
        "supports aayanamasa values 1/3/5, returns normalized anga arrays and "
        "ISO-8601 timestamps with offsets."
    ),
    responses={
        200: {
            "description": "Provider-style Panchanga payload",
            "content": {
                "application/json": {
                    "example": _V2_PANCHANGA_SUCCESS_EXAMPLE,
                }
            },
        },
        400: {
            "description": "Validation failed",
            "content": {
                "application/json": {
                    "example": _V2_PANCHANGA_VALIDATION_ERROR_EXAMPLE,
                }
            },
        },
        500: {
            "description": "Internal server error",
            "content": {
                "application/json": {
                    "example": _V2_PANCHANGA_SERVER_ERROR_EXAMPLE,
                }
            },
        },
    },
)
def get_panchanga_v2(
    payload: Dict[str, Any] = Body(
        ...,
        openapi_examples={
            "provider_contract": {
                "summary": "Canonical provider request",
                "value": _V2_PANCHANGA_REQUEST_EXAMPLE,
            }
        },
    )
):
    validation = []

    latitude = payload.get("latitude")
    longitude = payload.get("longitude")
    raw_datetime = payload.get("datetime")
    aayanamasa = payload.get("aayanamasa")
    language = payload.get("language") or payload.get("options", {}).get("la")
    output_timezone_name = payload.get("output_timezone") or payload.get("options", {}).get("output_timezone")

    if latitude is None:
        validation.append({"field": "latitude", "message": "latitude is required"})
    if longitude is None:
        validation.append({"field": "longitude", "message": "longitude is required"})
    if raw_datetime is None:
        validation.append({"field": "datetime", "message": "datetime is required"})
    if aayanamasa is None:
        validation.append({"field": "aayanamasa", "message": "aayanamasa is required"})

    if latitude is not None:
        try:
            latitude = float(latitude)
        except (TypeError, ValueError):
            validation.append({"field": "latitude", "message": "latitude must be numeric"})

    if longitude is not None:
        try:
            longitude = float(longitude)
        except (TypeError, ValueError):
            validation.append({"field": "longitude", "message": "longitude must be numeric"})

    request_datetime = None
    if raw_datetime is not None:
        try:
            request_datetime = _parse_iso_datetime(raw_datetime)
        except ValueError as exc:
            validation.append({"field": "datetime", "message": str(exc)})

    if aayanamasa is not None:
        try:
            _coerce_ayanamsa(aayanamasa)
        except ValueError as exc:
            validation.append({"field": "aayanamasa", "message": str(exc)})

    if output_timezone_name:
        try:
            ZoneInfo(output_timezone_name)
        except Exception:
            validation.append({"field": "output_timezone", "message": "Invalid timezone identifier"})

    if validation:
        return _error_response(400, "Validation failed", validation)

    try:
        return compute_panchanga_v2(
            latitude=latitude,
            longitude=longitude,
            request_datetime=request_datetime,
            output_timezone_name=output_timezone_name,
            aayanamasa=aayanamasa,
            language=language,
        )
    except ValueError as exc:
        return _error_response(400, "Validation failed", [{"field": "request", "message": str(exc)}])
    except Exception:
        return _error_response(500, "Internal server error")


@app.get("/next-maasikam")
def get_next_maasikam(
    death_datetime: Optional[str] = Query(None, description="Exact death datetime, ISO 8601"),
    event_lat: Optional[float] = Query(None),
    event_lon: Optional[float] = Query(None),
    event_tz_offset_hours: Optional[float] = Query(None),
    performance_lat: Optional[float] = Query(None),
    performance_lon: Optional[float] = Query(None),
    performance_tz_offset_hours: Optional[float] = Query(None),
    search_from_date: Optional[str] = Query(None, description="YYYY-MM-DD"),
    count: int = Query(1, ge=1, le=24, description="How many maasikams to return"),
    direction: str = Query("forward", pattern="^(forward|backward)$"),
    calendar_system: str = Query("amanta", pattern="^(amanta|purnimanta)$"),
    tithi_selection_rule: str = Query("aparahna", pattern="^aparahna$"),
    adhika_masa_rule: str = Query("bypass_adhika_for_normal_death"),
    death_year: Optional[int] = Query(None, description="Deprecated; use death_datetime"),
    death_month: Optional[int] = Query(None, description="Deprecated; use death_datetime"),
    death_day: Optional[int] = Query(None, description="Deprecated; use death_datetime"),
    latitude: Optional[float] = Query(None, description="Deprecated; use event_lat/performance_lat"),
    longitude: Optional[float] = Query(None, description="Deprecated; use event_lon/performance_lon"),
    tz_offset_hours: Optional[float] = Query(None, description="Deprecated; use event_tz_offset_hours/performance_tz_offset_hours"),
    from_year: Optional[int] = Query(None, description="Deprecated; use search_from_date"),
    from_month: Optional[int] = Query(None, description="Deprecated; use search_from_date"),
    from_day: Optional[int] = Query(None, description="Deprecated; use search_from_date"),
):
    """Compute Maasikam by exact death tithi and future Aparahna tithi overlap."""
    warnings: List[str] = []
    legacy_death_datetime = _deprecated_date_to_datetime("death", death_year, death_month, death_day)
    if death_datetime is None and legacy_death_datetime:
        death_datetime = legacy_death_datetime
        warnings.append("Deprecated date-only input was used. Exact death_datetime is required for religiously accurate calculation.")
    if death_datetime is None:
        raise HTTPException(status_code=422, detail="death_datetime is required")

    if latitude is not None:
        event_lat = event_lat if event_lat is not None else latitude
        performance_lat = performance_lat if performance_lat is not None else latitude
    if longitude is not None:
        event_lon = event_lon if event_lon is not None else longitude
        performance_lon = performance_lon if performance_lon is not None else longitude
    if tz_offset_hours is not None:
        event_tz_offset_hours = event_tz_offset_hours if event_tz_offset_hours is not None else tz_offset_hours
        performance_tz_offset_hours = performance_tz_offset_hours if performance_tz_offset_hours is not None else tz_offset_hours

    event_tz_offset_hours = _infer_datetime_tz_offset_hours(death_datetime, event_tz_offset_hours)
    legacy_from = _deprecated_from_date(from_year, from_month, from_day)
    search_from = _parse_search_from_date(search_from_date, legacy_from)

    event_place = _build_place(event_lat, event_lon, event_tz_offset_hours, "event")
    performance_place = _build_place(performance_lat, performance_lon, performance_tz_offset_hours, "performance")

    try:
        payload = panchanga.calculate_next_maasikam(
            death_datetime=death_datetime,
            event_place=event_place,
            performance_place=performance_place,
            search_from_date=search_from,
            count=count,
            direction=direction,
            calendar_system=calendar_system,
            adhika_masa_rule=adhika_masa_rule,
        )
    except ValueError as exc:
        _observance_error(exc)
    return _add_response_warnings(payload, warnings)

@app.get("/next-samvatsareekam")
def get_next_samvatsareekam(
    death_datetime: Optional[str] = Query(None, description="Exact death datetime, ISO 8601"),
    event_lat: Optional[float] = Query(None),
    event_lon: Optional[float] = Query(None),
    event_tz_offset_hours: Optional[float] = Query(None),
    performance_lat: Optional[float] = Query(None),
    performance_lon: Optional[float] = Query(None),
    performance_tz_offset_hours: Optional[float] = Query(None),
    target_year: Optional[int] = Query(None),
    search_from_date: Optional[str] = Query(None, description="YYYY-MM-DD"),
    direction: str = Query("forward", pattern="^(forward|backward)$"),
    calendar_system: str = Query("amanta", pattern="^(amanta|purnimanta)$"),
    tithi_selection_rule: str = Query("aparahna", pattern="^aparahna$"),
    adhika_masa_rule: str = Query("bypass_adhika_for_normal_death"),
    death_year: Optional[int] = Query(None, description="Deprecated; use death_datetime"),
    death_month: Optional[int] = Query(None, description="Deprecated; use death_datetime"),
    death_day: Optional[int] = Query(None, description="Deprecated; use death_datetime"),
    latitude: Optional[float] = Query(None, description="Deprecated; use event_lat/performance_lat"),
    longitude: Optional[float] = Query(None, description="Deprecated; use event_lon/performance_lon"),
    tz_offset_hours: Optional[float] = Query(None, description="Deprecated; use event_tz_offset_hours/performance_tz_offset_hours"),
    from_year: Optional[int] = Query(None, description="Deprecated; use search_from_date"),
    from_month: Optional[int] = Query(None, description="Deprecated; use search_from_date"),
    from_day: Optional[int] = Query(None, description="Deprecated; use search_from_date"),
    min_days_after: int = Query(300, ge=1, le=370, description="Deprecated compatibility parameter; ignored when search_from_date is supplied"),
):
    """Compute Samvatsareekam by exact death tithi, masa, and Aparahna overlap."""
    warnings: List[str] = []
    legacy_death_datetime = _deprecated_date_to_datetime("death", death_year, death_month, death_day)
    if death_datetime is None and legacy_death_datetime:
        death_datetime = legacy_death_datetime
        warnings.append("Deprecated date-only input was used. Exact death_datetime is required for religiously accurate calculation.")
    if death_datetime is None:
        raise HTTPException(status_code=422, detail="death_datetime is required")

    if latitude is not None:
        event_lat = event_lat if event_lat is not None else latitude
        performance_lat = performance_lat if performance_lat is not None else latitude
    if longitude is not None:
        event_lon = event_lon if event_lon is not None else longitude
        performance_lon = performance_lon if performance_lon is not None else longitude
    if tz_offset_hours is not None:
        event_tz_offset_hours = event_tz_offset_hours if event_tz_offset_hours is not None else tz_offset_hours
        performance_tz_offset_hours = performance_tz_offset_hours if performance_tz_offset_hours is not None else tz_offset_hours

    event_tz_offset_hours = _infer_datetime_tz_offset_hours(death_datetime, event_tz_offset_hours)
    legacy_from = _deprecated_from_date(from_year, from_month, from_day)
    search_from = _parse_search_from_date(search_from_date, legacy_from)
    if search_from is None and target_year is None and legacy_death_datetime and min_days_after != 300:
        search_from = date.fromisoformat(death_datetime[:10]) + timedelta(days=min_days_after - 1)

    event_place = _build_place(event_lat, event_lon, event_tz_offset_hours, "event")
    performance_place = _build_place(performance_lat, performance_lon, performance_tz_offset_hours, "performance")

    try:
        payload = panchanga.calculate_next_samvatsareekam(
            death_datetime=death_datetime,
            event_place=event_place,
            performance_place=performance_place,
            target_year=target_year,
            search_from_date=search_from,
            direction=direction,
            calendar_system=calendar_system,
            adhika_masa_rule=adhika_masa_rule,
        )
    except ValueError as exc:
        _observance_error(exc)
    return _add_response_warnings(payload, warnings)


@app.get("/next-janmadinam")
def get_next_janmadinam(
    birth_datetime: Optional[str] = Query(None, description="Exact birth datetime, ISO 8601"),
    event_lat: Optional[float] = Query(None),
    event_lon: Optional[float] = Query(None),
    event_tz_offset_hours: Optional[float] = Query(None),
    performance_lat: Optional[float] = Query(None),
    performance_lon: Optional[float] = Query(None),
    performance_tz_offset_hours: Optional[float] = Query(None),
    target_year: Optional[int] = Query(None),
    search_from_date: Optional[str] = Query(None, description="YYYY-MM-DD"),
    mode: str = Query("nakshatra", pattern="^(tithi|nakshatra|both)$"),
    calendar_system: str = Query("amanta", pattern="^(amanta|purnimanta)$"),
    duplicate_sunrise_rule: str = Query("first", pattern="^(first|second|maximum_duration)$"),
):
    """Compute Janmadinam by tithi or nakshatra at sunrise."""
    if birth_datetime is None:
        raise HTTPException(status_code=422, detail="birth_datetime is required")

    event_tz_offset_hours = _infer_datetime_tz_offset_hours(birth_datetime, event_tz_offset_hours)
    search_from = _parse_search_from_date(search_from_date, None)

    event_place = _build_place(event_lat, event_lon, event_tz_offset_hours, "event")
    performance_place = _build_place(performance_lat, performance_lon, performance_tz_offset_hours, "performance")

    try:
        return panchanga.calculate_next_janmadinam(
            birth_datetime=birth_datetime,
            event_place=event_place,
            performance_place=performance_place,
            target_year=target_year,
            search_from_date=search_from,
            mode=mode,
            calendar_system=calendar_system,
            duplicate_sunrise_rule=duplicate_sunrise_rule,
        )
    except ValueError as exc:
        _observance_error(exc)
