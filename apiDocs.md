# Drik Panchanga API

FastAPI wrapper around `webresh/drik-panchanga` using Swiss Ephemeris.

## Base URLs

Local:

```bash
http://localhost:8000
```

Example deployed host:

```bash
http://13.234.17.15:8000
```

Swagger UI:

```bash
http://13.234.17.15:8000/docs
```

## Endpoints

- `GET /`
- `GET /panchanga`
- `POST /v2/panchanga`
- `GET /next-maasikam`
- `GET /next-samvatsareekam`
- `GET /next-janmadinam`

## Observance Calculation Rules

Maasikam and Samvatsareekam now use exact event-time reference calculation:

- The reference death tithi is calculated from `death_datetime`, not from sunrise on the death date.
- The event location is supplied separately from the performance location.
- Future sraddha dates are selected by target tithi overlap with Aparahna kala at the performance location.
- Aparahna is the fourth of five equal daytime divisions from sunrise to sunset:

```text
aparahna_start = sunrise + (sunset - sunrise) * 3 / 5
aparahna_end   = sunrise + (sunset - sunrise) * 4 / 5
```

Janmadinam uses the sunrise rule:

- `mode=tithi`: match birth tithi at sunrise.
- `mode=nakshatra`: match birth nakshatra at sunrise.
- `mode=both`: return both matches.

Some edge cases vary by family or sampradaya. When the service applies a fallback or tradition-specific rule, responses include `requires_pandit_confirmation: true` and explanatory `warnings`.

## Shared Observance Parameters

For death observances:

| Parameter | Type | Required | Notes |
| --- | --- | --- | --- |
| `death_datetime` | string | yes | ISO 8601 exact death datetime. Include offset, or provide `event_tz_offset_hours`. |
| `event_lat` | float | yes | Latitude where the death occurred. |
| `event_lon` | float | yes | Longitude where the death occurred. |
| `event_tz_offset_hours` | float | required if datetime is naive | Fixed UTC offset for event datetime and event metadata. |
| `performance_lat` | float | yes | Latitude where the observance will be performed. |
| `performance_lon` | float | yes | Longitude where the observance will be performed. |
| `performance_tz_offset_hours` | float | yes | Fixed UTC offset for future observance calculations. |
| `calendar_system` | string | no | `amanta` default, or `purnimanta`. |
| `adhika_masa_rule` | string | no | Default `bypass_adhika_for_normal_death`. |

For Janmadinam, replace `death_datetime` with `birth_datetime`.

Deprecated date-only parameters are still accepted for death observances:

- `death_year`
- `death_month`
- `death_day`
- `latitude`
- `longitude`
- `tz_offset_hours`
- `from_year`
- `from_month`
- `from_day`

When deprecated inputs are used, the response includes:

```json
{
  "warnings": [
    "Deprecated date-only input was used. Exact death_datetime is required for religiously accurate calculation."
  ],
  "requires_pandit_confirmation": true
}
```

## 1. `GET /`

Health and endpoint discovery.

Example:

```bash
curl "http://13.234.17.15:8000/"
```

Response:

```json
{
  "message": "Drik Panchanga API",
  "endpoints": {
    "/panchanga": "Daily panchanga for a given date/place",
    "/v2/panchanga": "Provider-style Panchanga contract with ISO timestamps and normalized intervals",
    "/next-maasikam": "Next maasikam date(s) based on exact death tithi and Aparahna overlap",
    "/next-samvatsareekam": "Next samvatsareekam date based on exact death tithi, masa, and Aparahna overlap",
    "/next-janmadinam": "Next lunar birthday by tithi, nakshatra, or both at sunrise"
  }
}
```

## 2. `GET /panchanga`

Returns daily Panchanga data for a Gregorian date and location.

Parameters:

| Parameter | Type | Required | Example |
| --- | --- | --- | --- |
| `year` | int | yes | `2025` |
| `month` | int | yes | `11` |
| `day` | int | yes | `30` |
| `latitude` | float | yes | `17.3850` |
| `longitude` | float | yes | `78.4867` |
| `tz_offset_hours` | float | yes | `5.5` |

Example:

```bash
curl "http://13.234.17.15:8000/panchanga?year=2025&month=11&day=30&latitude=17.3850&longitude=78.4867&tz_offset_hours=5.5"
```

High-level response shape:

```json
{
  "input": {
    "date": "2025-11-30",
    "latitude": 17.385,
    "longitude": 78.4867,
    "tz_offset_hours": 5.5
  },
  "panchanga": {
    "sun_moon": {
      "sunrise": "06:33:12",
      "sunset": "17:36:07"
    },
    "angams": {
      "tithi": {
        "current_number": 10,
        "current_name": "Sukla paksa dasami",
        "current_ends_at": "21:29:42"
      }
    },
    "month_year": {
      "masa_number": 9,
      "masa_name": "Margasirsa",
      "is_adhika_masa": false
    }
  }
}
```

## 3. `POST /v2/panchanga`

Provider-style Panchanga endpoint with ISO timestamps and interval arrays.

Request body:

```json
{
  "latitude": 12.9716,
  "longitude": 77.5946,
  "datetime": "2026-02-14T12:00:00.000Z",
  "aayanamasa": 1,
  "language": "en",
  "output_timezone": "Asia/Kolkata"
}
```

Supported `aayanamasa` values:

- `1`: Lahiri
- `3`: Krishnamurti
- `5`: Raman

High-level response shape:

```json
{
  "status": "ok",
  "data": {
    "vaara": "Saturday",
    "nakshatra": [
      {
        "id": 20,
        "name": "Purva Ashadha",
        "start": "2026-02-14T05:16:00+05:30",
        "end": "2026-02-15T04:46:00+05:30"
      }
    ],
    "tithi": [
      {
        "id": 42,
        "index": 0,
        "name": "Dwadashi",
        "paksha": "Krishna Paksha",
        "start": "2026-02-13T18:00:00+05:30",
        "end": "2026-02-14T17:20:00+05:30"
      }
    ],
    "sunrise": "2026-02-14T06:36:00+05:30",
    "sunset": "2026-02-14T18:22:00+05:30",
    "auspicious_period": [],
    "inauspicious_period": []
  }
}
```

For the full provider contract, see `docs/drik_service_integration_contract.md`.

## 4. `GET /next-maasikam`

Computes one or more monthly sraddha observance dates from the exact death tithi. The future date is selected by target tithi overlap with Aparahna at the performance location.

Additional parameters:

| Parameter | Type | Required | Notes |
| --- | --- | --- | --- |
| `search_from_date` | string | no | `YYYY-MM-DD`. Search starts after this date. If omitted, the service starts after the immediate event period. |
| `count` | int | no | Default `1`, range `1..24`. |
| `direction` | string | no | `forward` default, or `backward`. |
| `tithi_selection_rule` | string | no | Currently `aparahna`. |

Example:

```bash
curl "http://13.234.17.15:8000/next-maasikam?death_datetime=2024-01-15T15:30:00%2B05:30&event_lat=17.3850&event_lon=78.4867&event_tz_offset_hours=5.5&performance_lat=17.3850&performance_lon=78.4867&performance_tz_offset_hours=5.5&search_from_date=2024-02-01&count=1"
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
      "lat": 17.385,
      "lon": 78.4867,
      "tz_offset_hours": 5.5
    },
    "search_from_date": "2024-02-01",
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
      "date": "2024-02-13",
      "rule": "aparahna_tithi_overlap",
      "sunrise": "2024-02-13T06:45:29+05:30",
      "sunset": "2024-02-13T18:10:07+05:30",
      "aparahna_start": "2024-02-13T13:36:16+05:30",
      "aparahna_end": "2024-02-13T15:53:11+05:30",
      "tithi_interval_start": "2024-02-13T07:30:00+05:30",
      "tithi_interval_end": "2024-02-14T05:00:00+05:30",
      "overlap_minutes": 136.92,
      "requires_pandit_confirmation": false,
      "warnings": []
    }
  ],
  "requires_pandit_confirmation": false,
  "warnings": []
}
```

If the target tithi does not overlap Aparahna, the service applies a fallback to the civil day with greatest target-tithi interval before sunset and marks `requires_pandit_confirmation: true`.

## 5. `GET /next-samvatsareekam`

Computes the annual sraddha observance date from exact death tithi and lunar masa. The future date is selected by same masa and same tithi overlap with Aparahna at the performance location.

Additional parameters:

| Parameter | Type | Required | Notes |
| --- | --- | --- | --- |
| `target_year` | int | no | Search within this Gregorian year. |
| `search_from_date` | string | no | `YYYY-MM-DD`. Search starts after this date. |
| `direction` | string | no | `forward` default, or `backward`. |
| `tithi_selection_rule` | string | no | Currently `aparahna`. |

Example:

```bash
curl "http://13.234.17.15:8000/next-samvatsareekam?death_datetime=2024-01-15T15:30:00%2B05:30&event_lat=17.3850&event_lon=78.4867&event_tz_offset_hours=5.5&performance_lat=17.3850&performance_lon=78.4867&performance_tz_offset_hours=5.5&search_from_date=2024-12-01"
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

Adhika/Nija masa behavior is configurable through `adhika_masa_rule`. Default behavior:

- If death occurred in a normal masa, bypass adhika masa and use nija/normal masa.
- If death occurred in adhika masa, match adhika masa when available.
- If the selected rule is `tradition_specific`, responses are marked for Pandit confirmation.

## 6. `GET /next-janmadinam`

Computes the next lunar birthday by tithi, nakshatra, or both. Janmadinam uses the sunrise rule, not Aparahna.

Parameters:

| Parameter | Type | Required | Notes |
| --- | --- | --- | --- |
| `birth_datetime` | string | yes | ISO 8601 exact birth datetime. Include offset, or provide `event_tz_offset_hours`. |
| `event_lat` | float | yes | Birth location latitude. |
| `event_lon` | float | yes | Birth location longitude. |
| `event_tz_offset_hours` | float | required if datetime is naive | Fixed UTC offset for birth datetime and metadata. |
| `performance_lat` | float | yes | Location where the birthday observance is calculated. |
| `performance_lon` | float | yes | Location where the birthday observance is calculated. |
| `performance_tz_offset_hours` | float | yes | Fixed UTC offset for future sunrise calculations. |
| `target_year` | int | no | Search within this Gregorian year. |
| `search_from_date` | string | no | `YYYY-MM-DD`. |
| `mode` | string | no | `nakshatra` default, `tithi`, or `both`. |
| `duplicate_sunrise_rule` | string | no | `first` default, `second`, or `maximum_duration`. |

Example, nakshatra mode:

```bash
curl "http://13.234.17.15:8000/next-janmadinam?birth_datetime=2020-05-14T15:30:00%2B05:30&event_lat=17.3850&event_lon=78.4867&event_tz_offset_hours=5.5&performance_lat=17.3850&performance_lon=78.4867&performance_tz_offset_hours=5.5&target_year=2026&mode=nakshatra"
```

Example, both modes:

```bash
curl "http://13.234.17.15:8000/next-janmadinam?birth_datetime=2020-05-14T15:30:00%2B05:30&event_lat=17.3850&event_lon=78.4867&event_tz_offset_hours=5.5&performance_lat=17.3850&performance_lon=78.4867&performance_tz_offset_hours=5.5&target_year=2026&mode=both"
```

Single-mode response shape:

```json
{
  "event": "janmadinam",
  "mode": "nakshatra",
  "reference": {
    "birth_tithi_number": 23,
    "birth_tithi_name": "Krishna Ashtami",
    "birth_nakshatra_number": 23,
    "birth_nakshatra_name": "Dhanishtha",
    "masa_name": "Vaishakha"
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

For `mode=both`, `observance` contains separate `tithi` and `nakshatra` objects.

## Validation Notes

- Timezone-aware ISO datetimes are preferred.
- If `death_datetime` or `birth_datetime` is timezone-naive, `event_tz_offset_hours` is required.
- `performance_tz_offset_hours` is always required for observance searches.
- Invalid Gregorian dates or invalid `search_from_date` values return validation errors.
- Some endpoint validation errors use FastAPI's standard HTTP `422` response shape.

## Caveats

This API exposes calculation metadata so a human reviewer can understand the selected date. It is not a final religious ruling. Where rules vary by sampradaya, use configurable options and review responses that set `requires_pandit_confirmation: true`.
