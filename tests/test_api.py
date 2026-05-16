import pytest
from fastapi.testclient import TestClient
from datetime import datetime, timedelta, timezone

from api.main import app


client = TestClient(app)

HYDERABAD_OBSERVANCE_PARAMS = {
    "event_lat": 17.3850,
    "event_lon": 78.4867,
    "event_tz_offset_hours": 5.5,
    "performance_lat": 17.3850,
    "performance_lon": 78.4867,
    "performance_tz_offset_hours": 5.5,
}


def _period_entry(periods, period_id):
    return next(entry for entry in periods if entry["id"] == period_id)


def test_root_health():
    resp = client.get("/")
    assert resp.status_code == 200
    assert resp.json() == {
        "message": "Drik Panchanga API",
        "endpoints": {
            "/panchanga": "Daily panchanga for a given date/place",
            "/v2/panchanga": "Provider-style Panchanga contract with ISO timestamps and normalized intervals",
            "/next-maasikam": "Next maasikam date(s) based on exact death tithi and Aparahna overlap",
            "/next-samvatsareekam": "Next samvatsareekam date based on exact death tithi, masa, and Aparahna overlap",
            "/next-janmadinam": "Next lunar birthday by tithi, nakshatra, or both at sunrise",
        },
    }


def test_panchanga_endpoint_hyderabad_example():
    params = {
        "year": 2025,
        "month": 11,
        "day": 30,
        "latitude": 17.3850,
        "longitude": 78.4867,
        "tz_offset_hours": 5.5,
    }
    resp = client.get("/panchanga", params=params)
    assert resp.status_code == 200

    payload = resp.json()
    assert payload["input"]["date"] == "2025-11-30"
    panchanga = payload["panchanga"]

    assert panchanga["sun_moon"]["sunrise"] == "06:33:12"
    assert panchanga["sun_moon"]["sunset"] == "17:36:07"
    assert panchanga["sun_moon"]["moonrise"] == "13:50:59"
    assert panchanga["sun_moon"]["moonset"] == "01:23:05"
    assert panchanga["sun_moon"]["day_duration_hours"] == pytest.approx(11.048596747219563, rel=1e-6)

    assert panchanga["angams"]["tithi"] == {
        "current_number": 10,
        "current_name": "Śukla pakṣa daśamī",
        "current_ends_at": "21:29:42",
    }
    assert panchanga["angams"]["nakshatra"] == {
        "current_number": 26,
        "current_name": "Uttarābhādrā",
        "current_ends_at": "25:11:00",
    }
    assert panchanga["angams"]["yoga"] == {
        "current_number": 15,
        "current_name": "Vajra",
        "current_ends_at": "07:12:21",
        "leap_number": 16,
        "leap_name": "Siddhi",
        "leap_ends_at": "28:22:01",
    }
    assert panchanga["angams"]["karana_numbers"] == [20]
    assert panchanga["angams"]["karana_names"] == ["Garaja"]
    assert panchanga["angams"]["karana_ends_at"] == "21:29:42"
    assert panchanga["angams"]["vaara_number"] == 0
    assert panchanga["angams"]["vaara_name"] == "Ravivāra"

    assert panchanga["month_year"] == {
        "masa_number": 9,
        "masa_name": "Mārgaśīrṣa",
        "is_adhika_masa": False,
        "ritu_number": 4,
        "ritu_name": "Hemanta",
        "samvatsara_number": 39,
        "samvatsara_name": "Viśvāvasu",
    }


def test_panchanga_invalid_date_returns_400():
    resp = client.get(
        "/panchanga",
        params={
            "year": 2025,
            "month": 2,
            "day": 30,  # invalid date
            "latitude": 17.3850,
            "longitude": 78.4867,
            "tz_offset_hours": 5.5,
        },
    )
    assert resp.status_code == 400
    assert "day is out of range" in resp.json()["detail"]


def test_next_maasikam_accepts_exact_datetime_and_dual_locations():
    params = {
        **HYDERABAD_OBSERVANCE_PARAMS,
        "death_datetime": "2024-01-15T15:30:00+05:30",
        "search_from_date": "2024-02-01",
    }
    resp = client.get("/next-maasikam", params=params)
    assert resp.status_code == 200

    payload = resp.json()
    assert payload["event"] == "maasikam"
    assert payload["input"]["event_location"]["lat"] == 17.385
    assert payload["input"]["performance_location"]["lon"] == 78.4867
    assert payload["reference"]["paksha"] == "Shukla"
    assert payload["reference"]["tithi_in_paksha"] == 5
    assert payload["results"][0]["rule"] in {"aparahna_tithi_overlap", "greatest_tithi_interval_before_sunset"}
    assert payload["results"][0]["aparahna_start"].endswith("+05:30")
    assert "overlap_minutes" in payload["results"][0]


def test_next_samvatsareekam_accepts_exact_datetime_and_dual_locations():
    params = {
        **HYDERABAD_OBSERVANCE_PARAMS,
        "death_datetime": "2024-01-15T15:30:00+05:30",
        "search_from_date": "2024-12-01",
    }
    resp = client.get("/next-samvatsareekam", params=params)
    assert resp.status_code == 200

    payload = resp.json()
    assert payload["event"] == "samvatsareekam"
    assert payload["reference"]["paksha"] == "Shukla"
    assert payload["reference"]["masa_name"] == "Pausha"
    assert payload["observance"]["rule"] == "same_masa_same_tithi_aparahna"
    assert payload["observance"]["masa"]["masa_name"] == "Pausha"
    assert payload["observance"]["aparahna_start"].endswith("+05:30")


def test_next_janmadinam_supports_tithi_mode():
    params = {
        **HYDERABAD_OBSERVANCE_PARAMS,
        "birth_datetime": "2020-05-14T15:30:00+05:30",
        "target_year": 2026,
        "mode": "tithi",
    }
    resp = client.get("/next-janmadinam", params=params)
    assert resp.status_code == 200

    payload = resp.json()
    assert payload["event"] == "janmadinam"
    assert payload["mode"] == "tithi"
    assert payload["reference"]["birth_tithi_number"]
    assert payload["observance"]["rule"] == "tithi_at_sunrise"
    assert payload["observance"]["matched_tithi"]


def test_next_janmadinam_supports_nakshatra_mode():
    params = {
        **HYDERABAD_OBSERVANCE_PARAMS,
        "birth_datetime": "2020-05-14T15:30:00+05:30",
        "target_year": 2026,
        "mode": "nakshatra",
    }
    resp = client.get("/next-janmadinam", params=params)
    assert resp.status_code == 200

    payload = resp.json()
    assert payload["event"] == "janmadinam"
    assert payload["mode"] == "nakshatra"
    assert payload["reference"]["birth_nakshatra_number"]
    assert payload["observance"]["rule"] == "nakshatra_at_sunrise"
    assert payload["observance"]["matched_nakshatra"]


def test_next_janmadinam_supports_both_mode():
    params = {
        **HYDERABAD_OBSERVANCE_PARAMS,
        "birth_datetime": "2020-05-14T15:30:00+05:30",
        "target_year": 2026,
        "mode": "both",
    }
    resp = client.get("/next-janmadinam", params=params)
    assert resp.status_code == 200

    payload = resp.json()
    assert payload["mode"] == "both"
    assert set(payload["observance"].keys()) == {"tithi", "nakshatra"}


def test_observance_api_rejects_naive_datetime_without_fallback_timezone():
    params = {
        "death_datetime": "2024-01-15T15:30:00",
        "event_lat": 17.3850,
        "event_lon": 78.4867,
        "performance_lat": 17.3850,
        "performance_lon": 78.4867,
        "performance_tz_offset_hours": 5.5,
    }
    resp = client.get("/next-maasikam", params=params)
    assert resp.status_code == 422


def test_observance_api_marks_tradition_specific_edge_case():
    params = {
        **HYDERABAD_OBSERVANCE_PARAMS,
        "death_datetime": "2024-01-15T15:30:00+05:30",
        "search_from_date": "2024-02-01",
        "adhika_masa_rule": "tradition_specific",
    }
    resp = client.get("/next-maasikam", params=params)
    assert resp.status_code == 200

    payload = resp.json()
    assert payload["requires_pandit_confirmation"] is True
    assert any("tradition-specific" in warning for warning in payload["warnings"])


def test_v2_panchanga_returns_provider_style_payload():
    payload = {
        "latitude": 12.9716,
        "longitude": 77.5946,
        "aayanamasa": 1,
        "datetime": "2026-02-14T12:00:00.000Z",
        "language": "en",
        "output_timezone": "Asia/Kolkata",
    }
    resp = client.post("/v2/panchanga", json=payload)
    assert resp.status_code == 200

    body = resp.json()
    assert body["status"] == "ok"
    data = body["data"]
    assert data["vaara"] == "Saturday"
    assert data["sunrise"].endswith("+05:30")
    assert data["sunset"].endswith("+05:30")
    assert data["moonrise"].endswith("+05:30")
    assert data["moonset"].endswith("+05:30")
    assert data["nakshatra"]
    assert data["tithi"]
    assert data["karana"]
    assert data["yoga"]
    assert data["auspicious_period"]
    assert data["inauspicious_period"]
    assert data["nakshatra"][0]["lord"]["name"]
    assert data["nakshatra"][0]["id"] == 20
    assert data["tithi"][0]["id"] == 42
    assert data["tithi"][0]["name"] == "Dwadashi"
    assert data["karana"][0]["id"] == 3
    assert data["karana"][0]["name"] == "Taitila"
    assert data["yoga"][0]["id"] == 16
    assert "meta" not in data


def test_v2_panchanga_accepts_options_output_timezone_shape():
    payload = {
        "latitude": 12.9716,
        "longitude": 77.5946,
        "aayanamasa": 3,
        "datetime": "2026-02-14T12:00:00.000Z",
        "options": {
            "la": "en",
            "output_timezone": "Asia/Kolkata",
        },
    }
    resp = client.post("/v2/panchanga", json=payload)
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["data"]["sunrise"].endswith("+05:30")


def test_v2_panchanga_top_level_values_win_over_options():
    payload = {
        "latitude": 12.9716,
        "longitude": 77.5946,
        "aayanamasa": 1,
        "datetime": "2026-02-14T12:00:00.000Z",
        "language": "en",
        "output_timezone": "Asia/Kolkata",
        "options": {
            "la": "te",
            "output_timezone": "UTC",
        },
    }
    resp = client.post("/v2/panchanga", json=payload)
    assert resp.status_code == 200
    assert resp.json()["data"]["sunrise"].endswith("+05:30")


def test_v2_panchanga_validation_error_shape():
    resp = client.post(
        "/v2/panchanga",
        json={
            "latitude": 12.9716,
            "longitude": 77.5946,
            "datetime": "not-a-date",
            "output_timezone": "Bad/Timezone",
        },
    )
    assert resp.status_code == 400
    payload = resp.json()
    assert payload["status"] == "error"
    assert payload["message"] == "Validation failed"
    assert any(item["field"] == "datetime" for item in payload["validation"])
    assert any(item["field"] == "output_timezone" for item in payload["validation"])
    assert any(item["field"] == "aayanamasa" for item in payload["validation"])


def test_v2_panchanga_rejects_unsupported_aayanamasa():
    resp = client.post(
        "/v2/panchanga",
        json={
            "latitude": 12.9716,
            "longitude": 77.5946,
            "datetime": "2026-02-14T12:00:00.000Z",
            "aayanamasa": 2,
        },
    )
    assert resp.status_code == 400
    payload = resp.json()
    assert payload == {
        "status": "error",
        "message": "Validation failed",
        "validation": [
            {
                "field": "aayanamasa",
                "message": "Unsupported value. Expected one of: 1, 3, 5",
            }
        ],
    }


def test_v2_output_timezone_does_not_change_calculation_day():
    base_payload = {
        "latitude": 12.9716,
        "longitude": 77.5946,
        "aayanamasa": 1,
        "datetime": "2026-02-14T00:10:00+05:30",
        "language": "en",
    }

    in_location_tz = client.post("/v2/panchanga", json={**base_payload, "output_timezone": "Asia/Kolkata"})
    in_utc = client.post("/v2/panchanga", json={**base_payload, "output_timezone": "UTC"})
    assert in_location_tz.status_code == 200
    assert in_utc.status_code == 200

    left = in_location_tz.json()["data"]
    right = in_utc.json()["data"]

    for anga_name in ("tithi", "nakshatra", "yoga", "karana"):
        assert [entry["id"] for entry in left[anga_name]] == [entry["id"] for entry in right[anga_name]]

    sunrise_left_utc = datetime.fromisoformat(left["sunrise"]).astimezone(timezone.utc)
    sunrise_right_utc = datetime.fromisoformat(right["sunrise"]).astimezone(timezone.utc)
    assert sunrise_left_utc == sunrise_right_utc
    assert left["sunrise"].endswith("+05:30")
    assert right["sunrise"].endswith("+00:00")


def test_local_jd_conversion_preserves_wall_clock_time():
    import api.main as api_main
    import panchanga
    from zoneinfo import ZoneInfo

    local_jd = panchanga.gregorian_to_jd(panchanga.Date(2026, 2, 14), 6.0)
    local_dt = api_main._jd_to_local_datetime(local_jd, ZoneInfo("Asia/Kolkata"), jd_kind="local")

    assert local_dt.year == 2026
    assert local_dt.month == 2
    assert local_dt.day == 14
    assert local_dt.hour == 6
    assert local_dt.minute == 0
    assert local_dt.second == 0
    assert local_dt.utcoffset() == timedelta(hours=5, minutes=30)


def test_v2_amrit_kalam_is_clipped_to_civil_day():
    payload = {
        "latitude": 12.9716,
        "longitude": 77.5946,
        "aayanamasa": 1,
        "datetime": "2026-02-14T12:00:00+05:30",
        "output_timezone": "Asia/Kolkata",
    }
    resp = client.post("/v2/panchanga", json=payload)
    assert resp.status_code == 200

    data = resp.json()["data"]
    amrit_periods = _period_entry(data["auspicious_period"], 6)["period"]
    assert amrit_periods

    requested_date = datetime.fromisoformat(payload["datetime"]).date()
    for period in amrit_periods:
        start_dt = datetime.fromisoformat(period["start"])
        end_dt = datetime.fromisoformat(period["end"])
        day_start = datetime(requested_date.year, requested_date.month, requested_date.day, tzinfo=start_dt.tzinfo)
        day_end = day_start + timedelta(days=1)
        assert day_start <= start_dt <= day_end
        assert day_start <= end_dt <= day_end
        assert start_dt < end_dt


def test_v2_amrit_kalam_local_jd_normalization_has_no_extra_timezone_shift(monkeypatch):
    import api.main as api_main
    import panchanga

    anchor_jd = panchanga.gregorian_to_jd(panchanga.Date(2026, 2, 14))

    def fake_amrit_kalam(jd, place):
        if abs(jd - anchor_jd) < 1e-9:
            return [[jd + (7.0 / 24.0), jd + (8.0 / 24.0)]]
        return []

    monkeypatch.setattr(api_main.panchanga, "amrit_kalam", fake_amrit_kalam)

    payload = {
        "latitude": 12.9716,
        "longitude": 77.5946,
        "aayanamasa": 1,
        "datetime": "2026-02-14T12:00:00+05:30",
        "output_timezone": "UTC",
    }
    resp = client.post("/v2/panchanga", json=payload)
    assert resp.status_code == 200

    amrit_periods = _period_entry(resp.json()["data"]["auspicious_period"], 6)["period"]
    assert len(amrit_periods) == 1
    start_dt = datetime.fromisoformat(amrit_periods[0]["start"])
    end_dt = datetime.fromisoformat(amrit_periods[0]["end"])
    expected_start = datetime(2026, 2, 14, 1, 30, 0, tzinfo=timezone.utc)
    expected_end = datetime(2026, 2, 14, 2, 30, 0, tzinfo=timezone.utc)
    assert abs((start_dt - expected_start).total_seconds()) <= 1
    assert abs((end_dt - expected_end).total_seconds()) <= 1


def test_v2_varjyam_retains_civil_day_overlap_interval(monkeypatch):
    import api.main as api_main

    def fake_varjyam(jd, place):
        srise_jd = api_main.panchanga.sunrise(jd, place)[0]
        return [[srise_jd - (0.5 / 24.0), srise_jd + (0.5 / 24.0)]]

    monkeypatch.setattr(api_main.panchanga, "varjyam", fake_varjyam)

    payload = {
        "latitude": 12.9716,
        "longitude": 77.5946,
        "aayanamasa": 1,
        "datetime": "2026-02-14T12:00:00+05:30",
        "output_timezone": "Asia/Kolkata",
    }
    resp = client.post("/v2/panchanga", json=payload)
    assert resp.status_code == 200

    varjyam_periods = _period_entry(resp.json()["data"]["inauspicious_period"], 105)["period"]
    data = resp.json()["data"]
    assert varjyam_periods
    assert any(period["start"] == data["sunrise"] for period in varjyam_periods)
    for period in varjyam_periods:
        assert datetime.fromisoformat(period["end"]) > datetime.fromisoformat(period["start"])


def test_v2_varjyam_splits_cross_midnight_interval(monkeypatch):
    import api.main as api_main
    import panchanga

    anchor_jd = panchanga.gregorian_to_jd(panchanga.Date(2026, 2, 14))

    def fake_varjyam(jd, place):
        if abs(jd - anchor_jd) < 1e-9:
            # 05:00 -> 06:00 next local day (IST), which is 23:30 -> 00:30 UTC.
            return [[jd + (29.0 / 24.0), jd + (30.0 / 24.0)]]
        return []

    monkeypatch.setattr(api_main.panchanga, "varjyam", fake_varjyam)

    payload = {
        "latitude": 12.9716,
        "longitude": 77.5946,
        "aayanamasa": 1,
        "datetime": "2026-02-14T12:00:00+05:30",
        "output_timezone": "UTC",
    }
    resp = client.post("/v2/panchanga", json=payload)
    assert resp.status_code == 200

    data = resp.json()["data"]
    varjyam_periods = _period_entry(data["inauspicious_period"], 105)["period"]
    assert len(varjyam_periods) == 2

    first_end = datetime.fromisoformat(varjyam_periods[0]["end"])
    second_start = datetime.fromisoformat(varjyam_periods[1]["start"])
    assert first_end == second_start
    assert first_end.time().isoformat() == "00:00:00"


def test_v2_karana_can_emit_multiple_intervals(monkeypatch):
    import api.main as api_main

    def fake_karana_transitions(jd, place, window_start=None, window_end=None):
        return [
            [1, jd - 0.10],
            [2, jd + 0.20],
            [3, jd + 0.40],
            [4, jd + 0.80],
            [5, jd + 1.10],
        ]

    monkeypatch.setattr(api_main.panchanga, "karana_transitions", fake_karana_transitions)

    payload = {
        "latitude": 12.9716,
        "longitude": 77.5946,
        "aayanamasa": 1,
        "datetime": "2026-02-14T12:00:00+05:30",
        "output_timezone": "Asia/Kolkata",
    }
    resp = client.post("/v2/panchanga", json=payload)
    assert resp.status_code == 200

    karana_entries = resp.json()["data"]["karana"]
    assert len(karana_entries) >= 4
    assert [entry["index"] for entry in karana_entries] == list(range(len(karana_entries)))


def test_v2_uses_provider_brahma_muhurta_mode(monkeypatch):
    import api.main as api_main

    called_modes = []

    def fake_brahma_muhurta(jd, place, mode="traditional"):
        called_modes.append(mode)
        return [4.0, 4.8]

    monkeypatch.setattr(api_main.panchanga, "brahma_muhurta", fake_brahma_muhurta)

    payload = {
        "latitude": 12.9716,
        "longitude": 77.5946,
        "aayanamasa": 1,
        "datetime": "2026-02-14T12:00:00+05:30",
        "output_timezone": "Asia/Kolkata",
    }
    resp = client.post("/v2/panchanga", json=payload)
    assert resp.status_code == 200
    assert called_modes
    assert called_modes[-1] == "provider_compatible"


def test_v2_uses_provider_lunar_rise_set_mode(monkeypatch):
    import api.main as api_main

    moonrise_modes = []
    moonset_modes = []

    def fake_moonrise(jd, place, mode=None):
        moonrise_modes.append(mode)
        return [6, 0, 0]

    def fake_moonset(jd, place, mode=None):
        moonset_modes.append(mode)
        return [18, 0, 0]

    monkeypatch.setattr(api_main.panchanga, "moonrise", fake_moonrise)
    monkeypatch.setattr(api_main.panchanga, "moonset", fake_moonset)

    payload = {
        "latitude": 12.9716,
        "longitude": 77.5946,
        "aayanamasa": 1,
        "datetime": "2026-02-14T12:00:00+05:30",
        "output_timezone": "Asia/Kolkata",
    }
    resp = client.post("/v2/panchanga", json=payload)
    assert resp.status_code == 200

    assert moonrise_modes == ["provider_compatible"]
    assert moonset_modes == ["provider_compatible"]
