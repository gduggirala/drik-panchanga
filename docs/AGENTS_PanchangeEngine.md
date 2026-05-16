# AGENTS.md

## Purpose

This repository computes Panchanga-based auspicious and inauspicious timings in Python, using JD-based arithmetic and Swiss Ephemeris. Preserve the current programming model:

- keep calculations in Julian Day arithmetic
- preserve the existing `Place.timezone` handling
- preserve the existing weekday convention from `vaara(jd)`: Sunday = 0, Monday = 1, ..., Saturday = 6
- avoid converting core math to Python `datetime` unless only for final formatting
- keep changes minimal and compatible with current `panchanga.py` APIs

The codebase already computes:
- `sunrise(jd, place)`
- `sunset(jd, place)`
- `tithi`, `nakshatra`, `yoga`, `karana`
- `vaara(jd)`
- `rahu_kalam`, `yamaganda_kalam`, `gulika_kalam`
- `durmuhurtam`
- `abhijit_muhurta`

Extend the code in a way that is consistent with the existing style.

---

## Core time primitives and day-window convention

Unless an endpoint explicitly documents otherwise, the requested Panchanga day window is sunrise-based:

- `day_start = sr = sunrise(jd, place)`
- `day_end = next_sr = sunrise(jd + 1, place)`
- `ss = sunset(jd, place)`

Do not default core Panchanga interval filtering to local midnight-to-midnight. If midnight-based display is needed, implement it only as a presentation-layer option.

Derived durations:
- `day_dur = ss - sr`
- `night_dur = next_sr - ss`

Derived muhurtas:
- `day_muhurta = day_dur / 15`
- `night_muhurta = night_dur / 15`

Derived octants:
- `day_octant = day_dur / 8`
- `night_octant = night_dur / 8`

Do not hardcode 48-minute blocks. All muhurta lengths must remain location/date sensitive.

---

## Raw vs clipped intervals

Core timing functions must return raw `(start_jd, end_jd)` intervals with exact overflow preserved.

Presentation/API helpers may clip those raw intervals to the requested day window just before serialization.

---

## Inauspicious timings

### 1) Rahu Kalam

Segment mapping with `vaara(jd)` numbering (Sunday = 0):

```python
rahu_segment = [8, 2, 7, 5, 6, 4, 3]
```

### 2) Yamaganda

```python
yamaganda_segment = [5, 4, 3, 2, 1, 7, 6]
```

### 3) Gulika Kalam

```python
gulika_segment = [7, 6, 5, 4, 3, 2, 1]
```

Formula for all three:

```python
start = sr + (seg - 1) * day_octant
end   = start + day_octant
```

### 4) Durmuhurtam

Preserve the existing implementation unless there is a bug. Do not rewrite.

---

## Auspicious timings

### 1) Abhijit Muhurta

```python
start = sr + 7 * day_muhurta
end   = start + day_muhurta
```

### 2) Brahma Muhurta

Treat Brahma Muhurta as the 14th night muhurta:

```python
start = next_sr - 2 * night_muhurta
end   = next_sr - 1 * night_muhurta
```

### 3) Pratah Sandhya (optional)

The final night muhurta before sunrise:

```python
start = next_sr - 1 * night_muhurta
end   = next_sr
```

### 4) Nishita Muhurta

The 8th night muhurta:

```python
start = ss + 7 * night_muhurta
end   = start + night_muhurta
```

### 5) Vijaya Muhurta

The 11th daytime muhurta:

```python
start = sr + 10 * day_muhurta
end   = start + day_muhurta
```

### 6) Choghadiya

Implement both day and night Choghadiya.

- Divide `sr -> ss` into 8 equal parts
- Divide `ss -> next_sr` into 8 equal parts
- Use the following `vaara(jd)` (`Sun=0`) label tables
- Auspicious labels: `Amrit`, `Shubh`, `Labh`, `Char`
- Inauspicious labels: `Rog`, `Kaal`, `Udveg`

#### Day Choghadiya sequences

Index `0` is the 1st octant.

- `0 (Sun)`: `Udveg, Char, Labh, Amrit, Kaal, Shubh, Rog, Udveg`
- `1 (Mon)`: `Amrit, Kaal, Shubh, Rog, Udveg, Char, Labh, Amrit`
- `2 (Tue)`: `Rog, Udveg, Char, Labh, Amrit, Kaal, Shubh, Rog`
- `3 (Wed)`: `Labh, Amrit, Kaal, Shubh, Rog, Udveg, Char, Labh`
- `4 (Thu)`: `Shubh, Rog, Udveg, Char, Labh, Amrit, Kaal, Shubh`
- `5 (Fri)`: `Char, Labh, Amrit, Kaal, Shubh, Rog, Udveg, Char`
- `6 (Sat)`: `Kaal, Shubh, Rog, Udveg, Char, Labh, Amrit, Kaal`

#### Night Choghadiya sequences

- `0 (Sun)`: `Shubh, Amrit, Char, Rog, Kaal, Labh, Udveg, Shubh`
- `1 (Mon)`: `Char, Rog, Kaal, Labh, Udveg, Shubh, Amrit, Char`
- `2 (Tue)`: `Kaal, Labh, Udveg, Shubh, Amrit, Char, Rog, Kaal`
- `3 (Wed)`: `Udveg, Shubh, Amrit, Char, Rog, Kaal, Labh, Udveg`
- `4 (Thu)`: `Amrit, Char, Rog, Kaal, Labh, Udveg, Shubh, Amrit`
- `5 (Fri)`: `Rog, Kaal, Labh, Udveg, Shubh, Amrit, Char, Rog`
- `6 (Sat)`: `Labh, Udveg, Shubh, Amrit, Char, Rog, Kaal, Labh`

Return structured entries with:

- `name`
- `start`
- `end`
- `is_auspicious`

---

## Nakshatra-based intervals (Amrit Kalam and Varjyam)

Do not invent duration rules or overflow handling for Nakshatra-based timings. Keep all calculations in Julian Day arithmetic.

### Rules

1. **Duration is proportional**
   - Standard duration is 4 Ghatis out of 60
   - Event duration fraction is always `4.0 / 60.0`
   - `event_duration_jd = duration_fraction * nk_dur`

2. **Overflow is required**
   - Always compute exact raw `(start_jd, end_jd)`

3. **Large offset values**
   - Offsets greater than 60 Ghatis are valid
   - Do not normalize, wrap, or modulo them
   - Apply the offset fraction directly to the spawning Nakshatra duration and preserve overflow

4. **Nakshatra overlap search horizon**
   - Do not inspect only the Nakshatra active at `day_start`
   - Enumerate all relevant Nakshatra intervals needed to produce events overlapping the requested day window, including:
     - the Nakshatra active at `day_start`
     - subsequent Nakshatras that begin before `day_end`
     - the immediately preceding Nakshatra, because `allow_overflow` is `True`

### Unified policy schema

```python
NAKSHATRA_INTERVAL_POLICIES = {
    "amrit_kalam": {
        "duration_fraction": 4.0 / 60.0,
        "allow_overflow": True,
        "offsets": {
            # 1-based indexing (1=Ashwini)
            # Format: (ghati + vighati / 60.0) / 60.0
            1: (51.0 + 20.0 / 60.0) / 60.0,   # Ashwini
            2: (45.0 + 20.0 / 60.0) / 60.0,   # Bharani
            3: (51.0 + 20.0 / 60.0) / 60.0,   # Krittika
            4: (61.0 + 20.0 / 60.0) / 60.0,   # Rohini
            5: (35.0 + 20.0 / 60.0) / 60.0,   # Mrigashirsha
            6: (42.0 + 20.0 / 60.0) / 60.0,   # Ardra
            7: (51.0 + 20.0 / 60.0) / 60.0,   # Punarvasu
            8: (41.0 + 20.0 / 60.0) / 60.0,   # Pushya
            9: (53.0 + 20.0 / 60.0) / 60.0,   # Ashlesha
            10: (51.0 + 20.0 / 60.0) / 60.0,  # Magha
            11: (41.0 + 20.0 / 60.0) / 60.0,  # Purva Phalguni
            12: (39.0 + 20.0 / 60.0) / 60.0,  # Uttara Phalguni
            13: (42.0 + 20.0 / 60.0) / 60.0,  # Hasta
            14: (41.0 + 20.0 / 60.0) / 60.0,  # Chitra
            15: (35.0 + 20.0 / 60.0) / 60.0,  # Swati
            16: (35.0 + 20.0 / 60.0) / 60.0,  # Vishakha
            17: (31.0 + 20.0 / 60.0) / 60.0,  # Anuradha
            18: (35.0 + 20.0 / 60.0) / 60.0,  # Jyeshtha
            19: (77.0 + 20.0 / 60.0) / 60.0,  # Moola
            20: (45.0 + 20.0 / 60.0) / 60.0,  # Purva Ashadha
            21: (41.0 + 20.0 / 60.0) / 60.0,  # Uttara Ashadha
            22: (31.0 + 20.0 / 60.0) / 60.0,  # Shravana
            23: (31.0 + 20.0 / 60.0) / 60.0,  # Dhanishta
            24: (39.0 + 20.0 / 60.0) / 60.0,  # Shatabhisha
            25: (37.0 + 20.0 / 60.0) / 60.0,  # Purva Bhadra
            26: (45.0 + 20.0 / 60.0) / 60.0,  # Uttara Bhadra
            27: (51.0 + 20.0 / 60.0) / 60.0,  # Revati
        },
    },
    "varjyam": {
        "duration_fraction": 4.0 / 60.0,
        "allow_overflow": True,
        "offsets": {
            1: 50.0 / 60.0,
            2: 24.0 / 60.0,
            3: 30.0 / 60.0,
            4: 40.0 / 60.0,
            5: 14.0 / 60.0,
            6: 21.0 / 60.0,
            7: 30.0 / 60.0,
            8: 20.0 / 60.0,
            9: 32.0 / 60.0,
            10: 30.0 / 60.0,
            11: 20.0 / 60.0,
            12: 18.0 / 60.0,
            13: 21.0 / 60.0,
            14: 20.0 / 60.0,
            15: 14.0 / 60.0,
            16: 14.0 / 60.0,
            17: 10.0 / 60.0,
            18: 14.0 / 60.0,
            19: 56.0 / 60.0,
            20: 24.0 / 60.0,
            21: 20.0 / 60.0,
            22: 10.0 / 60.0,
            23: 10.0 / 60.0,
            24: 18.0 / 60.0,
            25: 16.0 / 60.0,
            26: 24.0 / 60.0,
            27: 30.0 / 60.0,
        },
    },
}
```

### Algorithm contract for policy processing

1. Identify all relevant Nakshatra intervals for the requested sunrise-based day window.
2. For each relevant Nakshatra, obtain:
   - `nk_index`
   - `nk_start_jd`
   - `nk_end_jd`
3. Compute:

```python
nk_dur = nk_end_jd - nk_start_jd
```

4. Load the event policy:

```python
policy = NAKSHATRA_INTERVAL_POLICIES[event_type]
```

5. Lookup the start offset fraction:

```python
start_offset_fraction = policy["offsets"][nk_index]
```

6. Compute raw event interval:

```python
start_jd = nk_start_jd + (start_offset_fraction * nk_dur)
end_jd = start_jd + (policy["duration_fraction"] * nk_dur)
```

7. Preserve overflow exactly.
8. Only clip at the presentation layer if needed.

---

## JD arithmetic rules

- Keep all internal calculations in Julian Day units
- Only convert to local clock time at the formatting/API layer
- Maintain timezone handling through the existing `Place` abstraction
- For night-based windows that extend after midnight, keep returned JDs exact and let the serializer format date rollover

---

## API rules

If exposing new timings in FastAPI:

- keep response fields parallel to existing timing fields
- return start/end in the same structure used for current kala endpoints
- do not change existing field names unless versioning the API

---

## Test suite requirements

Implement the following critical test cases to validate boundary logic, arithmetic, and mappings.

```python
def test_rahu_segment_mapping_uses_vaara_sunday_zero():
    rahu_segment = [8, 2, 7, 5, 6, 4, 3]
    assert rahu_segment[0] == 8  # Sunday
    assert rahu_segment[1] == 2  # Monday
    assert rahu_segment[6] == 3  # Saturday


def test_abhijit_is_8th_day_muhurta():
    sr = 100.0
    ss = 100.5  # 12 hours in JD = 0.5 day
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
    assert end - start == night_muhurta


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
    offset_fraction = (77.0 + 20.0 / 60.0) / 60.0  # Moola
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
```

### Additional recommended tests

- golden tests against known Panchanga outputs for multiple locations and dates
- long-day / short-night location coverage
- days where Nakshatra changes during the sunrise-based day window
- intervals crossing sunrise
- intervals crossing calendar midnight
- Choghadiya label-sequence validation for all 7 weekdays

---

## Implementation discipline

- Keep enhancements minimal and backward compatible
- Reuse existing sunrise/sunset and weekday helpers
- Do not introduce `datetime`-based arithmetic into core Panchanga math
- Prefer lookup tables and pure functions
- If a rule is inferred rather than textually documented, isolate it in one function and note that in the docstring

---

## Final response format for Codex

When making changes, always report:

- what timings were added or changed
- which formulas and schemas were used
- which files changed
- which test cases were run, especially overflow and boundary tests
