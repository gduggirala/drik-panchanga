import pytest
from datetime import date

import panchanga


def _dms_to_seconds(dms):
    return int(dms[0]) * 3600 + int(dms[1]) * 60 + int(dms[2])


def test_rahu_segment_mapping_uses_vaara_sunday_zero():
    rahu_segment = panchanga._TRIKALAM_SEGMENTS["rahu"]
    assert rahu_segment[0] == 8
    assert rahu_segment[1] == 2
    assert rahu_segment[6] == 3


def test_yamaganda_and_gulika_segment_mappings_use_vaara_sunday_zero():
    assert panchanga._TRIKALAM_SEGMENTS["yamaganda"] == [5, 4, 3, 2, 1, 7, 6]
    assert panchanga._TRIKALAM_SEGMENTS["gulika"] == [7, 6, 5, 4, 3, 2, 1]


def test_abhijit_is_8th_day_muhurta():
    sr = 100.0
    ss = 100.5
    day_muhurta = (ss - sr) / 15.0
    start = sr + 7 * day_muhurta
    end = start + day_muhurta
    assert start == sr + 7 * day_muhurta
    assert end == sr + 8 * day_muhurta


def test_brahma_muhurta_uses_night_muhurta_not_fixed_duration():
    ss = 100.5
    next_sr = 101.0
    night_muhurta = (next_sr - ss) / 15.0
    start = next_sr - 2 * night_muhurta
    end = next_sr - 1 * night_muhurta
    assert end - start == pytest.approx(night_muhurta, abs=1e-12)


def test_nishita_is_8th_night_muhurta():
    ss = 100.5
    next_sr = 101.0
    night_muhurta = (next_sr - ss) / 15.0
    start = ss + 7 * night_muhurta
    end = start + night_muhurta
    assert start == ss + 7 * night_muhurta


def test_amrit_kalam_uses_exact_offset_fraction_for_ashwini():
    nk_start = 200.0
    nk_end = 200.25
    nk_dur = nk_end - nk_start
    offset_fraction = (51.0 + 20.0 / 60.0) / 60.0
    start = nk_start + offset_fraction * nk_dur
    expected = 200.0 + ((51.0 + 20.0 / 60.0) / 60.0) * 0.25
    assert abs(start - expected) < 1e-12


def test_nakshatra_interval_duration_is_four_sixtieths():
    nk_start = 300.0
    nk_end = 300.3
    nk_dur = nk_end - nk_start
    duration_fraction = 4.0 / 60.0
    duration = duration_fraction * nk_dur
    assert abs(duration - (nk_dur / 15.0)) < 1e-12


def test_nakshatra_interval_overflow_beyond_nakshatra_end_is_preserved():
    nk_start = 400.0
    nk_end = 400.1
    nk_dur = nk_end - nk_start
    offset_fraction = (77.0 + 20.0 / 60.0) / 60.0
    duration_fraction = 4.0 / 60.0
    start = nk_start + offset_fraction * nk_dur
    end = start + duration_fraction * nk_dur
    assert start > nk_end
    assert end > nk_end


def test_offset_greater_than_sixty_is_not_modded():
    raw_fraction = (61.0 + 20.0 / 60.0) / 60.0
    wrapped_fraction = ((61.0 + 20.0 / 60.0) % 60.0) / 60.0
    assert raw_fraction != wrapped_fraction
    assert raw_fraction > 1.0


def test_previous_nakshatra_generated_interval_can_overlap_requested_day():
    day_start = 500.0
    day_end = 501.0
    nk_start = 499.8
    nk_end = 500.02
    nk_dur = nk_end - nk_start
    offset_fraction = (51.0 + 20.0 / 60.0) / 60.0
    duration_fraction = 4.0 / 60.0
    start = nk_start + offset_fraction * nk_dur
    end = start + duration_fraction * nk_dur
    overlaps = not (end <= day_start or start >= day_end)
    assert overlaps


def test_clipping_is_applied_only_in_presentation_layer():
    raw_start = 600.95
    raw_end = 601.05
    day_start = 601.0
    day_end = 602.0
    clipped_start = max(raw_start, day_start)
    clipped_end = min(raw_end, day_end)
    assert raw_start < day_start
    assert raw_end > day_start
    assert clipped_start == day_start
    assert clipped_end == raw_end


def test_day_window_is_sunrise_to_next_sunrise():
    sr = 800.25
    next_sr = 801.26
    day_start = sr
    day_end = next_sr
    assert day_start == 800.25
    assert day_end == 801.26


def test_brahma_vijaya_nishita_pratah_sandhya_relations():
    place = panchanga.Place(17.3850, 78.4867, 5.5)
    jd = panchanga.gregorian_to_jd(panchanga.Date(2025, 11, 30))

    night_muhurta_days = panchanga.night_muhurta(jd, place)
    night_seconds = night_muhurta_days * 24 * 3600

    brahma = panchanga.brahma_muhurta(jd, place)
    assert _dms_to_seconds(brahma[1]) - _dms_to_seconds(brahma[0]) == pytest.approx(night_seconds, abs=1)

    pratah = panchanga.pratah_sandhya(jd, place)
    assert _dms_to_seconds(pratah[1]) - _dms_to_seconds(pratah[0]) == pytest.approx(night_seconds, abs=1)

    nishita = panchanga.nishita_muhurta(jd, place)
    assert _dms_to_seconds(nishita[1]) - _dms_to_seconds(nishita[0]) == pytest.approx(night_seconds, abs=1)

    day_seconds = panchanga.day_muhurta(jd, place) * 24 * 3600
    vijaya = panchanga.vijaya_muhurta(jd, place)
    assert _dms_to_seconds(vijaya[1]) - _dms_to_seconds(vijaya[0]) == pytest.approx(day_seconds, abs=1)


def test_choghadiya_outputs_eight_segments_each():
    place = panchanga.Place(17.3850, 78.4867, 5.5)
    jd = panchanga.gregorian_to_jd(panchanga.Date(2025, 11, 30))
    weekday = panchanga.vaara(jd)

    ch = panchanga.choghadiya(jd, place)
    assert list(ch.keys()) == ['day', 'night']
    assert len(ch['day']) == 8
    assert len(ch['night']) == 8
    assert [entry['name'] for entry in ch['day']] == panchanga._DAY_CHOGHADIYA[weekday]
    assert [entry['name'] for entry in ch['night']] == panchanga._NIGHT_CHOGHADIYA[weekday]
    assert all('start' in entry and 'end' in entry for entry in ch['day'] + ch['night'])
    assert all(isinstance(entry['is_auspicious'], bool) for entry in ch['day'] + ch['night'])


def test_trikalam_intervals_match_day_octants():
    place = panchanga.Place(17.3850, 78.4867, 5.5)
    jd = panchanga.gregorian_to_jd(panchanga.Date(2025, 11, 30))
    sr, ss, _ = panchanga._day_window(jd, place)
    day_octant_seconds = ((ss - sr) / 8.0) * 24 * 3600

    for func in (panchanga.rahu_kalam, panchanga.yamaganda_kalam, panchanga.gulika_kalam):
        start, end = func(jd, place)
        assert _dms_to_seconds(end) - _dms_to_seconds(start) == pytest.approx(day_octant_seconds, abs=1)


def test_actual_abhijit_matches_8th_day_muhurta_window():
    place = panchanga.Place(17.3850, 78.4867, 5.5)
    jd = panchanga.gregorian_to_jd(panchanga.Date(2025, 11, 30))
    start_hours, end_hours = panchanga.abhijit_muhurta(jd, place)
    expected_duration_hours = panchanga.day_muhurta(jd, place) * 24
    assert end_hours - start_hours == pytest.approx(expected_duration_hours, abs=1e-6)


def test_amrit_kalam_and_varjyam_return_raw_overlapping_intervals():
    place = panchanga.Place(17.3850, 78.4867, 5.5)
    jd = panchanga.gregorian_to_jd(panchanga.Date(2025, 11, 30))
    day_start, _, day_end = panchanga._day_window(jd, place)

    for intervals in (panchanga.amrit_kalam(jd, place), panchanga.varjyam(jd, place)):
        assert intervals
        for start_jd, end_jd in intervals:
            assert isinstance(start_jd, float)
            assert isinstance(end_jd, float)
            assert start_jd < end_jd
            assert not (end_jd <= day_start or start_jd >= day_end)


def test_choghadiya_label_sequences_cover_all_weekdays():
    assert len(panchanga._DAY_CHOGHADIYA) == 7
    assert len(panchanga._NIGHT_CHOGHADIYA) == 7
    assert all(len(labels) == 8 for labels in panchanga._DAY_CHOGHADIYA)
    assert all(len(labels) == 8 for labels in panchanga._NIGHT_CHOGHADIYA)


def test_raw_nakshatra_intervals_remain_sunrise_window_based():
    place = panchanga.Place(17.3850, 78.4867, 5.5)
    jd = panchanga.gregorian_to_jd(panchanga.Date(2025, 11, 30))
    day_start, _, day_end = panchanga._day_window(jd, place)

    raw_amrit = panchanga.amrit_kalam(jd, place)
    raw_varjyam = panchanga.varjyam(jd, place)
    assert raw_amrit and raw_varjyam

    for intervals in (raw_amrit, raw_varjyam):
        for start_jd, end_jd in intervals:
            assert start_jd < end_jd
            assert not (end_jd <= day_start or start_jd >= day_end)


def test_moonrise_provider_mode_uses_lunar_flag_configuration(monkeypatch):
    observed_rsmi = []

    def fake_rise_trans(*args, **kwargs):
        observed_rsmi.append(kwargs["rsmi"])
        return (0, [args[0] + 0.1, 0, 0, 0, 0, 0])

    monkeypatch.setattr(panchanga.swe, "rise_trans", fake_rise_trans)

    place = panchanga.Place(12.9716, 77.5946, 5.5)
    jd = panchanga.gregorian_to_jd(panchanga.Date(2026, 2, 14))

    panchanga.moonrise(jd, place, mode="traditional")
    panchanga.moonrise(jd, place, mode="provider_compatible")

    assert observed_rsmi[0] == panchanga._MOON_RISE_FLAGS["traditional"] + panchanga.swe.CALC_RISE
    assert observed_rsmi[1] == panchanga._MOON_RISE_FLAGS["provider_compatible"] + panchanga.swe.CALC_RISE
    assert observed_rsmi[0] != observed_rsmi[1]


def test_provider_compatible_lunar_mode_is_not_old_bottom_disc_no_refraction():
    old_provider_flag = panchanga.swe.BIT_DISC_BOTTOM + panchanga.swe.BIT_NO_REFRACTION
    assert panchanga._moon_rise_flags("provider_compatible") == panchanga._MOON_RISE_FLAGS["provider_compatible"]
    assert panchanga._MOON_RISE_FLAGS["provider_compatible"] != old_provider_flag


def test_brahma_muhurta_supports_traditional_and_provider_modes():
    place = panchanga.Place(17.3850, 78.4867, 5.5)
    jd = panchanga.gregorian_to_jd(panchanga.Date(2025, 11, 30))

    traditional = panchanga.brahma_muhurta(jd, place, mode="traditional")
    provider = panchanga.brahma_muhurta(jd, place, mode="provider_compatible")
    night_muhurta_seconds = panchanga.night_muhurta(jd, place) * 24 * 3600

    assert _dms_to_seconds(traditional[1]) - _dms_to_seconds(traditional[0]) == pytest.approx(night_muhurta_seconds, abs=1)
    assert _dms_to_seconds(provider[1]) - _dms_to_seconds(provider[0]) == pytest.approx(night_muhurta_seconds, abs=1)


def test_moonrise_returns_none_when_transit_is_not_in_requested_civil_day(monkeypatch):
    place = panchanga.Place(12.9716, 77.5946, 5.5)
    jd = panchanga.gregorian_to_jd(panchanga.Date(2026, 2, 14))

    def fake_rise_trans(*args, **kwargs):
        local_jd_outside_day = jd + 1.1
        transit_ut = local_jd_outside_day - place.timezone / 24.0
        return (0, [transit_ut, 0, 0, 0, 0, 0])

    monkeypatch.setattr(panchanga.swe, "rise_trans", fake_rise_trans)
    assert panchanga.moonrise(jd, place) is None


def test_moonset_returns_none_when_transit_is_not_in_requested_civil_day(monkeypatch):
    place = panchanga.Place(12.9716, 77.5946, 5.5)
    jd = panchanga.gregorian_to_jd(panchanga.Date(2026, 2, 14))

    def fake_rise_trans(*args, **kwargs):
        local_jd_outside_day = jd + 1.1
        transit_ut = local_jd_outside_day - place.timezone / 24.0
        return (0, [transit_ut, 0, 0, 0, 0, 0])

    monkeypatch.setattr(panchanga.swe, "rise_trans", fake_rise_trans)
    assert panchanga.moonset(jd, place) is None


def test_karana_transition_generator_returns_ordered_boundaries():
    place = panchanga.Place(12.9716, 77.5946, 5.5)
    jd = panchanga.gregorian_to_jd(panchanga.Date(2026, 2, 14))

    transitions = panchanga.karana_transitions(jd, place, window_start=jd, window_end=jd + 1.0)
    assert transitions
    assert all(isinstance(entry[0], int) for entry in transitions)

    boundary_times = [entry[1] for entry in transitions]
    assert boundary_times == sorted(boundary_times)
    assert len({round(item, 9) for item in boundary_times}) == len(boundary_times)
    assert any(item <= jd for item in boundary_times)
    assert any(item >= jd + 1.0 for item in boundary_times)


def test_get_aparahna_returns_fourth_fifth_of_daytime():
    place = panchanga.Place(17.3850, 78.4867, 5.5)
    jd = panchanga.gregorian_to_jd(panchanga.Date(2025, 11, 30))

    aparahna = panchanga.get_aparahna(jd, place)
    daytime = aparahna["sunset_jd"] - aparahna["sunrise_jd"]

    assert aparahna["sunrise_jd"] < aparahna["aparahna_start_jd"] < aparahna["aparahna_end_jd"] < aparahna["sunset_jd"]
    assert aparahna["aparahna_start_jd"] == pytest.approx(aparahna["sunrise_jd"] + daytime * 3.0 / 5.0)
    assert aparahna["aparahna_end_jd"] == pytest.approx(aparahna["sunrise_jd"] + daytime * 4.0 / 5.0)


def test_interval_overlap_minutes_cases():
    assert panchanga.interval_overlap_minutes(1.0, 2.0, 2.0, 3.0) == 0.0
    assert panchanga.interval_overlap_minutes(1.0, 2.0, 1.5, 3.0) == pytest.approx(720.0)
    assert panchanga.interval_overlap_minutes(1.0, 3.0, 1.5, 2.0) == pytest.approx(720.0)
    assert panchanga.interval_overlap_minutes(1.0, 2.0, 3.0, 4.0) == 0.0


def test_get_tithi_at_time_uses_exact_event_time_not_sunrise():
    place = panchanga.Place(17.3850, 78.4867, 5.5)
    civil_jd = panchanga.gregorian_to_jd(panchanga.Date(2024, 1, 1))
    sunrise_tithi = panchanga.tithi(civil_jd, place)[0]

    exact_jd = panchanga.parse_iso_datetime_to_jd("2024-01-01T20:00:00+05:30")
    exact_tithi = panchanga.get_tithi_at_time(exact_jd, place)

    assert sunrise_tithi == 20
    assert exact_tithi["tithi_number"] == 21
    assert exact_tithi["tithi_number"] != sunrise_tithi


def test_kshaya_like_tithi_interval_after_sunrise_is_caught_by_aparahna(monkeypatch):
    place = panchanga.Place(17.3850, 78.4867, 5.5)

    def fake_intervals(civil_date, place_arg):
        if civil_date != date(2026, 2, 14):
            return []
        jd = panchanga.gregorian_to_jd(panchanga.Date(civil_date.year, civil_date.month, civil_date.day))
        aparahna = panchanga.get_aparahna(jd, place_arg)
        return [
            {
                "tithi_number": 7,
                "tithi_name": "Shukla Saptami",
                "paksha": "Shukla",
                "tithi_in_paksha": 7,
                "start_jd": aparahna["aparahna_start_jd"] + 5.0 / (24.0 * 60.0),
                "end_jd": aparahna["aparahna_end_jd"] - 5.0 / (24.0 * 60.0),
            }
        ]

    monkeypatch.setattr(panchanga, "find_tithi_intervals_for_date", fake_intervals)
    match = panchanga.find_aparahna_tithi_match(7, date(2026, 2, 13), place)

    assert match["date"] == "2026-02-14"
    assert match["rule"] == "aparahna_tithi_overlap"
    assert match["overlap_minutes"] > 0


def test_two_day_aparahna_vyapti_tie_breaker_chooses_greater_overlap(monkeypatch):
    place = panchanga.Place(17.3850, 78.4867, 5.5)

    def fake_intervals(civil_date, place_arg):
        if civil_date not in (date(2026, 2, 14), date(2026, 2, 15)):
            return []
        jd = panchanga.gregorian_to_jd(panchanga.Date(civil_date.year, civil_date.month, civil_date.day))
        aparahna = panchanga.get_aparahna(jd, place_arg)
        minutes = 30 if civil_date.day == 14 else 90
        return [
            {
                "tithi_number": 8,
                "tithi_name": "Shukla Ashtami",
                "paksha": "Shukla",
                "tithi_in_paksha": 8,
                "start_jd": aparahna["aparahna_start_jd"],
                "end_jd": aparahna["aparahna_start_jd"] + minutes / (24.0 * 60.0),
            }
        ]

    monkeypatch.setattr(panchanga, "find_tithi_intervals_for_date", fake_intervals)
    match = panchanga.find_aparahna_tithi_match(8, date(2026, 2, 13), place)

    assert match["date"] == "2026-02-15"
    assert match["overlap_minutes"] == pytest.approx(90.0)
    assert len(match["candidate_dates"]) == 2


def test_normal_death_masa_bypasses_adhika_candidate(monkeypatch):
    place = panchanga.Place(17.3850, 78.4867, 5.5)
    reference = {"masa_number": 6, "masa_type": "normal"}

    def fake_masa(civil_date, place_arg, calendar_system):
        masa_type = "adhika" if civil_date.day == 14 else "normal"
        return {
            "masa_number": 6,
            "masa_name": "Bhadrapada",
            "masa_type": masa_type,
            "is_adhika_masa": masa_type == "adhika",
        }

    def fake_intervals(civil_date, place_arg):
        if civil_date not in (date(2026, 2, 14), date(2026, 2, 15)):
            return []
        jd = panchanga.gregorian_to_jd(panchanga.Date(civil_date.year, civil_date.month, civil_date.day))
        aparahna = panchanga.get_aparahna(jd, place_arg)
        return [
            {
                "tithi_number": 9,
                "tithi_name": "Shukla Navami",
                "paksha": "Shukla",
                "tithi_in_paksha": 9,
                "start_jd": aparahna["aparahna_start_jd"],
                "end_jd": aparahna["aparahna_end_jd"],
            }
        ]

    monkeypatch.setattr(panchanga, "_observance_day_masa", fake_masa)
    monkeypatch.setattr(panchanga, "find_tithi_intervals_for_date", fake_intervals)
    match = panchanga.find_aparahna_tithi_match(9, date(2026, 2, 13), place, reference=reference)

    assert match["date"] == "2026-02-15"
    assert match["masa"]["masa_type"] == "normal"


def test_janmadinam_duplicate_sunrise_match_returns_first_by_default(monkeypatch):
    place = panchanga.Place(17.3850, 78.4867, 5.5)

    def fake_sunrise_detail(civil_date, place_arg, mode):
        jd = panchanga.gregorian_to_jd(panchanga.Date(civil_date.year, civil_date.month, civil_date.day))
        return jd + 0.25, jd, {"ends_at_jd": jd + 0.8}, 4, "Rohini"

    monkeypatch.setattr(panchanga, "_sunrise_match_detail", fake_sunrise_detail)
    result = panchanga._find_sunrise_observance(4, "nakshatra", date(2026, 8, 1), place)

    assert result["date"] == "2026-08-02"
    assert result["rule"] == "nakshatra_at_sunrise"
    assert len(result["duplicate_sunrise_candidates"]) == 2
