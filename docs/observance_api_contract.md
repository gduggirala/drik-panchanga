# Observance API Contract

This document defines the public contract for calculated observance endpoints:

- `GET /next-maasikam`
- `GET /next-samvatsareekam`
- `GET /next-janmadinam`

The observance endpoints are separate from the provider-style daily Panchanga contract in `docs/drik_service_integration_contract.md`.

## Scope

These endpoints calculate candidate civil dates for ritual observances. They expose rule metadata and warnings so callers can distinguish a routine match from a case that needs Pandit or family-tradition confirmation.

The service does not claim to provide a final religious ruling. If a rule is tradition-specific or a fallback is applied, the response must mark `requires_pandit_confirmation: true`.

## Shared Concepts

### Event Location vs Performance Location

The event location is where the original birth or death occurred. It is used to calculate the reference tithi, nakshatra, and masa at the exact event datetime.

The performance location is where the future observance will be performed. It is used to calculate sunrise, sunset, Aparahna, and future sunrise matches.

### Exact Event Datetime

Death and birth observances require exact event datetimes:

- `death_datetime` for Maasikam and Samvatsareekam
- `birth_datetime` for Janmadinam

The datetime should include an ISO-8601 offset, such as:

```text
2024-01-15T15:30:00+05:30
```

If the datetime is timezone-naive, `event_tz_offset_hours` is required.

### Sraddha Selection Rule

Maasikam and Samvatsareekam use Aparahna tithi overlap.

For each candidate civil date at the performance location:

```text
day_duration   = sunset_jd - sunrise_jd
aparahna_start = sunrise_jd + day_duration * 3 / 5
aparahna_end   = sunrise_jd + day_duration * 4 / 5
```

The selected date is the date where the reference tithi overlaps the Aparahna window.

If the tithi overlaps Aparahna on multiple consecutive dates, the default tie breaker is greater overlap duration. The response includes candidate metadata when this happens.

If the target tithi does not overlap Aparahna at all, the default fallback is the civil day where the target tithi is active for the greatest interval before sunset. This response must set `requires_pandit_confirmation: true`.

### Janmadinam Selection Rule

Janmadinam uses the sunrise rule:

- `mode=tithi`: choose the day where the birth tithi is active at sunrise.
- `mode=nakshatra`: choose the day where the birth nakshatra is active at sunrise.
- `mode=both`: return both calculations.

If a tithi or nakshatra is active at two consecutive sunrises, default behavior is `duplicate_sunrise_rule=first`. Other supported values are `second` and `maximum_duration`.

## Shared Parameters

### Death Observance Parameters

| Parameter | Type | Required | Notes |
| --- | --- | --- | --- |
| `death_datetime` | string | yes | ISO-8601 exact death datetime. |
| `event_lat` | float | yes | Death location latitude. |
| `event_lon` | float | yes | Death location longitude. |
| `event_tz_offset_hours` | float | required if datetime lacks offset | Fixed UTC offset for event location. |
| `performance_lat` | float | yes | Observance location latitude. |
| `performance_lon` | float | yes | Observance location longitude. |
| `performance_tz_offset_hours` | float | yes | Fixed UTC offset for performance location. |
| `calendar_system` | string | no | `amanta` default, or `purnimanta`. |
| `adhika_masa_rule` | string | no | Default `bypass_adhika_for_normal_death`. |

### Janmadinam Parameters

| Parameter | Type | Required | Notes |
| --- | --- | --- | --- |
| `birth_datetime` | string | yes | ISO-8601 exact birth datetime. |
| `event_lat` | float | yes | Birth location latitude. |
| `event_lon` | float | yes | Birth location longitude. |
| `event_tz_offset_hours` | float | required if datetime lacks offset | Fixed UTC offset for event location. |
| `performance_lat` | float | yes | Observance location latitude. |
| `performance_lon` | float | yes | Observance location longitude. |
| `performance_tz_offset_hours` | float | yes | Fixed UTC offset for performance location. |
| `target_year` | int | no | Search within a Gregorian year. |
| `search_from_date` | string | no | `YYYY-MM-DD`. |
| `mode` | string | no | `nakshatra` default, `tithi`, or `both`. |
| `duplicate_sunrise_rule` | string | no | `first` default, `second`, or `maximum_duration`. |

## `GET /next-maasikam`

Additional parameters:

| Parameter | Type | Required | Notes |
| --- | --- | --- | --- |
| `search_from_date` | string | no | `YYYY-MM-DD`; search starts after this date. |
| `count` | int | no | Default `1`, min `1`, max `24`. |
| `direction` | string | no | `forward` default, or `backward`. |
| `tithi_selection_rule` | string | no | Currently only `aparahna`. |

Example:

```bash
curl "http://localhost:8000/next-maasikam?death_datetime=2024-01-15T15:30:00%2B05:30&event_lat=17.385&event_lon=78.4867&event_tz_offset_hours=5.5&performance_lat=37.7749&performance_lon=-122.4194&performance_tz_offset_hours=-8&search_from_date=2026-01-01&count=1"
```

Response shape:

```json
{
  "event": "maasikam",
  "input": {
    "death_datetime": "2024-01-15T15:30:00+05:30",
    "event_location": {
      "lat": 17.385,
      "lon": 78.4867,
      "tz_offset_hours": 5.5
    },
    "performance_location": {
      "lat": 37.7749,
      "lon": -122.4194,
      "tz_offset_hours": -8.0
    },
    "search_from_date": "2026-01-01",
    "count": 1,
    "direction": "forward"
  },
  "reference": {
    "tithi_number": 5,
    "tithi_name": "Shukla Panchami",
    "paksha": "Shukla",
    "tithi_in_paksha": 5,
    "masa_number": 10,
    "masa_name": "Pausha",
    "masa_type": "normal"
  },
  "results": [
    {
      "date": "2026-01-23",
      "rule": "aparahna_tithi_overlap",
      "sunrise": "2026-01-23T07:19:00-08:00",
      "sunset": "2026-01-23T17:22:00-08:00",
      "aparahna_start": "2026-01-23T13:21:00-08:00",
      "aparahna_end": "2026-01-23T15:22:00-08:00",
      "tithi_interval_start": "2026-01-23T08:10:00-08:00",
      "tithi_interval_end": "2026-01-24T07:42:00-08:00",
      "overlap_minutes": 121.0,
      "requires_pandit_confirmation": false,
      "warnings": []
    }
  ],
  "requires_pandit_confirmation": false,
  "warnings": []
}
```

## `GET /next-samvatsareekam`

Additional parameters:

| Parameter | Type | Required | Notes |
| --- | --- | --- | --- |
| `target_year` | int | no | Search within this Gregorian year. |
| `search_from_date` | string | no | `YYYY-MM-DD`; search starts after this date. |
| `direction` | string | no | `forward` default, or `backward`. |
| `tithi_selection_rule` | string | no | Currently only `aparahna`. |

Example:

```bash
curl "http://localhost:8000/next-samvatsareekam?death_datetime=2024-01-15T15:30:00%2B05:30&event_lat=17.385&event_lon=78.4867&event_tz_offset_hours=5.5&performance_lat=17.385&performance_lon=78.4867&performance_tz_offset_hours=5.5&search_from_date=2024-12-01"
```

Response shape:

```json
{
  "event": "samvatsareekam",
  "reference": {
    "tithi_number": 5,
    "tithi_name": "Shukla Panchami",
    "paksha": "Shukla",
    "tithi_in_paksha": 5,
    "masa_number": 10,
    "masa_name": "Pausha",
    "masa_type": "normal"
  },
  "observance": {
    "date": "2025-01-04",
    "rule": "same_masa_same_tithi_aparahna",
    "reason": "Reference tithi overlaps Aparahna kala on this civil date at performance location.",
    "sunrise": "2025-01-04T06:50:00+05:30",
    "sunset": "2025-01-04T17:51:00+05:30",
    "aparahna_start": "2025-01-04T13:26:00+05:30",
    "aparahna_end": "2025-01-04T15:38:00+05:30",
    "overlap_minutes": 132.0,
    "requires_pandit_confirmation": false,
    "warnings": []
  },
  "requires_pandit_confirmation": false,
  "warnings": []
}
```

### Adhika/Nija Masa Behavior

Supported `adhika_masa_rule` values are:

- `bypass_adhika_for_normal_death`
- `match_adhika_if_event_adhika`
- `tradition_specific`

Default behavior:

- A normal death masa bypasses adhika masa and uses the nija/normal masa.
- A death in adhika masa attempts to match adhika masa when it recurs.
- Tradition-specific rules are surfaced with warnings and `requires_pandit_confirmation: true`.

## `GET /next-janmadinam`

Example, nakshatra mode:

```bash
curl "http://localhost:8000/next-janmadinam?birth_datetime=2020-05-14T15:30:00%2B05:30&event_lat=17.385&event_lon=78.4867&event_tz_offset_hours=5.5&performance_lat=17.385&performance_lon=78.4867&performance_tz_offset_hours=5.5&target_year=2026&mode=nakshatra"
```

Response shape:

```json
{
  "event": "janmadinam",
  "mode": "nakshatra",
  "reference": {
    "birth_tithi_number": 23,
    "birth_tithi_name": "Krishna Ashtami",
    "birth_paksha": "Krishna",
    "birth_tithi_in_paksha": 8,
    "birth_nakshatra_number": 23,
    "birth_nakshatra_name": "Dhanishtha",
    "masa_number": 2,
    "masa_name": "Vaishakha",
    "masa_type": "normal"
  },
  "observance": {
    "date": "2026-01-21",
    "rule": "nakshatra_at_sunrise",
    "sunrise": "2026-01-21T06:53:18+05:30",
    "matched_nakshatra": "Dhanishtha",
    "matched_number": 23,
    "requires_pandit_confirmation": false,
    "warnings": []
  },
  "requires_pandit_confirmation": false,
  "warnings": []
}
```

For `mode=both`, `observance` has this shape:

```json
{
  "tithi": {
    "date": "2026-01-11",
    "rule": "tithi_at_sunrise"
  },
  "nakshatra": {
    "date": "2026-01-21",
    "rule": "nakshatra_at_sunrise"
  }
}
```

## Legacy Death-Date Inputs

The service still accepts old date-only inputs for death observances:

- `death_year`
- `death_month`
- `death_day`
- `latitude`
- `longitude`
- `tz_offset_hours`
- `from_year`
- `from_month`
- `from_day`

These inputs are deprecated because they cannot capture the exact death tithi when the tithi changes during the civil day. Responses generated from deprecated inputs include a warning and are marked for confirmation.

## Validation and Error Behavior

- Missing required query parameters return HTTP `422`.
- Invalid Gregorian dates return HTTP `400` for legacy date fields.
- Invalid `search_from_date` returns HTTP `422`.
- If no match is found within the search window, the service returns HTTP `422` with the failure detail.

## Response Metadata Requirements

Observance responses should include enough metadata for audit and family review:

- input datetime and locations
- reference tithi, paksha, tithi-in-paksha, and masa
- reference nakshatra for Janmadinam
- selected rule
- sunrise and sunset
- Aparahna start and end for sraddha observances
- tithi interval start and end when available
- overlap minutes
- candidate dates for two-day overlap decisions when applicable
- warnings
- `requires_pandit_confirmation`
