# Drik-Service Integration Contract

This document defines the request and response contract expected by this project when calling `drik-service` as a Panchang provider. The goal is to let `drik-service` act as a provider-compatible alternative to the current Prokerala-backed integration, with explicit notes where behavior may differ.

## Purpose

This project calls an external Panchang provider to fetch daily Panchang data for a given location and datetime, then caches the normalized provider response in MongoDB. `drik-service` should expose a contract that is stable, machine-readable, and compatible with the provider abstraction already used in this repo.

The integration target is the new endpoint:

- `POST /v2/panchanga`

This endpoint should be treated as the canonical provider-facing API.

Observance endpoints such as `/next-maasikam`, `/next-samvatsareekam`, and `/next-janmadinam` are documented separately in `docs/observance_api_contract.md`.

## Request Contract

The caller sends a JSON body.

Required fields:

- `latitude: number`
- `longitude: number`
- `datetime: string`
- `aayanamasa: number`

Optional fields:

- `language: string`
- `output_timezone: string`
- `options: object`

Accepted request body:

```json
{
  "latitude": 12.9716,
  "longitude": 77.5946,
  "datetime": "2025-11-13T12:00:00.000Z",
  "aayanamasa": 1,
  "language": "en",
  "output_timezone": "Asia/Kolkata",
  "options": {
    "la": "en",
    "output_timezone": "Asia/Kolkata"
  }
}
```

## Field Semantics

- `latitude`
  Decimal latitude.
  Example: `12.9716`

- `longitude`
  Decimal longitude.
  Example: `77.5946`

- `datetime`
  ISO-8601 timestamp.
  A timezone designator or explicit offset should be present.
  UTC timestamps like `2025-11-13T12:00:00.000Z` are valid.

- `aayanamasa`
  Numeric ayanamsa selector.
  Current public mapping:
  - `1 = lahiri`
  - `3 = krishnamurti`
  - `5 = raman`

- `language`
  Optional presentation hint.
  Currently supported value in `v2` is `en`.
  `vaara` and other names are currently returned in English in `v2`.
  Unsupported language values are accepted for compatibility but ignored; the response remains in English.

- `output_timezone`
  Optional IANA timezone identifier.
  Example: `Asia/Kolkata`
  When provided, response timestamps should be emitted with that timezone offset.

- `options`
  Compatibility container for existing caller behavior.
  Supported compatibility fields:
  `options.la`
  `options.output_timezone`

## Compatibility Rules

The caller may send either:

- top-level `language` and `output_timezone`, or
- `options.la` and `options.output_timezone`

`drik-service` should support both.

If both top-level and `options` values are present, precedence is:

- top-level values win
- `options` is treated as backward-compatibility input only

## Validation Rules

The service should reject invalid requests with HTTP `400` and a stable error body when:

- `latitude` is missing or not numeric
- `longitude` is missing or not numeric
- `datetime` is missing or not a valid ISO-8601 timestamp
- `aayanamasa` is missing or outside the supported set
- `output_timezone` is invalid, when supplied

## Success Response Contract

The service returns a provider-style success wrapper:

```json
{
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
          "vedic_name": "Ketu"
        },
        "start": "2025-11-12T18:35:30+05:30",
        "end": "2025-11-13T19:38:16+05:30"
      }
    ],
    "tithi": [
      {
        "id": 39,
        "index": 0,
        "name": "Navami",
        "paksha": "Krishna Paksha",
        "start": "2025-11-12T22:58:56+05:30",
        "end": "2025-11-13T23:34:33+05:30"
      }
    ],
    "karana": [
      {
        "id": 3,
        "index": 0,
        "name": "Taitila",
        "start": "2025-11-12T22:58:56+05:30",
        "end": "2025-11-13T11:11:17+05:30"
      }
    ],
    "yoga": [
      {
        "id": 25,
        "name": "Brahma",
        "start": "2025-11-12T08:02:21+05:30",
        "end": "2025-11-13T06:57:44+05:30"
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
            "end": "2025-11-13T12:46:00+05:30"
          }
        ]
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
            "end": "2025-11-13T15:00:00+05:30"
          }
        ]
      }
    ]
  }
}
```

## Top-Level Success Fields

- `status: "ok"`
- `data: object`

`status` should be a literal success indicator. `data` should contain the actual Panchang payload.

## Expected `data` Shape

The following fields are expected under `data`:

- `vaara: string`
- `nakshatra: array`
- `tithi: array`
- `karana: array`
- `yoga: array`
- `sunrise: string`
- `sunset: string`
- `moonrise: string`
- `moonset: string`
- `auspicious_period: array`
- `inauspicious_period: array`

These fields should always be present in a successful response. If no values exist for a collection, return `[]` rather than omitting the field.

## ID Policy

This contract defines `id` semantics for `nakshatra`, `tithi`, `karana`, and `yoga`. These IDs are part of the public provider contract and are no longer illustrative.

### Nakshatra ID Policy

- `nakshatra.id` uses the canonical 1-based nakshatra numbering
- valid range: `1..27`
- examples:
  - `1 = Ashwini`
  - `9 = Ashlesha`
  - `10 = Magha`
  - `27 = Revati`

### Tithi ID Policy

- `tithi.id` uses a provider-stable Panchang ID space covering all 30 tithis
- valid range: `1..15` and `31..45`
- public mapping:
  - `1..15` map to `Shukla Paksha` tithis `Prathama` through `Purnima`
  - `31..45` map to `Krishna Paksha` tithis `Prathama` through `Amavasya`
- examples:
  - `1 = Shukla Prathama`
  - `9 = Shukla Navami`
  - `15 = Purnima`
  - `31 = Krishna Prathama`
  - `39 = Krishna Navami`
  - `45 = Amavasya`

This means the Krishna Paksha ID formula is:

```text
krishna_id = 30 + tithi_number_within_paksha
```

### Karana ID Policy

- `karana.id` uses a provider-stable canonical ID space for the 11 karana types
- public mapping:
  - `1 = Bava`
  - `2 = Balava`
  - `3 = Taitila`
  - `4 = Garaja`
  - `5 = Vanija`
  - `6 = Vishti`
  - `7 = Shakuni`
  - `8 = Chatushpada`
  - `9 = Naga`
  - `10 = Kimstughna`
  - `11 = Kaulava`

The provider may compute these from engine-native numbering internally, but the public response should use the mapping above.

### Yoga ID Policy

- `yoga.id` uses the canonical 1-based yoga numbering
- valid range: `1..27`
- examples:
  - `1 = Vishkambha`
  - `16 = Siddhi`
  - `25 = Brahma`
  - `27 = Vaidhriti`

### ID Stability Rule

- the same semantic entity must always carry the same public `id`
- public `id` values must not vary by date, timezone, language, or ayanamsa
- if internal engine numbering differs, the API layer must translate to the public contract numbering before serialization

## Normalized Anga Arrays

`nakshatra`, `tithi`, `karana`, and `yoga` should be arrays of interval entries, not mixed `current_*` / `leap_*` objects.

`index` is part of the public contract for `tithi[]` and `karana[]`.

- `index` is zero-based
- `index` indicates occurrence order within the requested response payload
- `index` is stable only within a single response and must not be treated as a cross-request identifier
- `id` remains the stable semantic identifier; `index` is only an occurrence-position field

Expected shapes:

`nakshatra[]`

```json
{
  "id": 10,
  "name": "Magha",
  "lord": {
    "id": 102,
    "name": "Ketu",
    "vedic_name": "Ketu"
  },
  "start": "2025-11-12T18:35:30+05:30",
  "end": "2025-11-13T19:38:16+05:30"
}
```

`tithi[]`

```json
{
  "id": 39,
  "index": 0,
  "name": "Navami",
  "paksha": "Krishna Paksha",
  "start": "2025-11-12T22:58:56+05:30",
  "end": "2025-11-13T23:34:33+05:30"
}
```

`karana[]`

```json
{
  "id": 3,
  "index": 0,
  "name": "Taitila",
  "start": "2025-11-12T22:58:56+05:30",
  "end": "2025-11-13T11:11:17+05:30"
}
```

`yoga[]`

```json
{
  "id": 25,
  "name": "Brahma",
  "start": "2025-11-12T08:02:21+05:30",
  "end": "2025-11-13T06:57:44+05:30"
}
```

## Muhurat Period Arrays

`auspicious_period[]` and `inauspicious_period[]` should be arrays of named period objects.

Muhurat period `id` values are part of the public contract.

- for named periods such as `Abhijit Muhurat`, `Rahu Kalam`, and `Varjyam`, the `id` is a provider-stable identifier for the period type
- for `Choghadiya`, the `id` is a provider-stable slot-position identifier within the day/night sequence
- muhurat `id` values are not generic occurrence counters

Expected shape:

```json
{
  "id": 1,
  "name": "Abhijit Muhurat",
  "type": "Auspicious",
  "period": [
    {
      "start": "2025-11-13T11:58:00+05:30",
      "end": "2025-11-13T12:46:00+05:30"
    }
  ]
}
```

Expected public names may include:

- `Abhijit Muhurat`
- `Brahma Muhurta`
- `Pratah Sandhya`
- `Nishita Muhurta`
- `Vijaya Muhurta`
- `Amrit Kalam`
- `Rahu Kalam`
- `Yamaganda Kalam`
- `Gulika Kalam`
- `Durmuhurtam`
- `Varjyam`
- day/night `Choghadiya`

### Muhurat ID Policy

The following public IDs are reserved:

- `1 = Abhijit Muhurat`
- `2 = Brahma Muhurta`
- `3 = Pratah Sandhya`
- `4 = Nishita Muhurta`
- `5 = Vijaya Muhurta`
- `6 = Amrit Kalam`
- `101 = Rahu Kalam`
- `102 = Yamaganda Kalam`
- `103 = Gulika Kalam`
- `104 = Durmuhurtam`
- `105 = Varjyam`

For Choghadiya:

- `200..207` are reserved for day Choghadiya slots in order
- `208..215` are reserved for night Choghadiya slots in order
- the label in `name` determines the specific Choghadiya type for that slot

This means `Choghadiya` IDs identify slot position, not just label type. Two different slots may carry the same label, but they must retain distinct slot IDs.

Muhurat IDs must remain stable across dates, timezones, languages, and ayanamsa selections.

## Timestamp Rules

All time-bearing fields in the success response must be full ISO-8601 timestamps with offsets.

This applies to:

- `sunrise`
- `sunset`
- `moonrise`
- `moonset`
- every `start`
- every `end`
- every muhurat `period[].start`
- every muhurat `period[].end`

Do not return local-time-only strings like `06:21:00`.

Contract behavior:

- if `output_timezone` is provided, emit timestamps in that timezone’s offset
- if `output_timezone` is omitted, emit timestamps using the offset present in the input `datetime`
- callers should provide `output_timezone` whenever they require civil-time output for the requested location
- omission means “echo the input offset”; the service does not infer timezone from coordinates

## Error Contract

For validation or request-shape errors, return HTTP `400` with:

```json
{
  "status": "error",
  "message": "Validation failed",
  "validation": [
    {
      "field": "datetime",
      "message": "Invalid ISO-8601 timestamp"
    }
  ]
}
```

Expected error fields:

- `status: "error"`
- `message: string`
- `validation: array`

Validation item shape:

```json
{
  "field": "aayanamasa",
  "message": "Unsupported value. Expected one of: 1, 3, 5"
}
```

For server-side failures, the same error wrapper should be used with an appropriate status code:

```json
{
  "status": "error",
  "message": "Internal server error"
}
```

## Behavioral Notes

`drik-service` now matches the provider-style contract closely enough for integration, but one known limitation should be documented:

- the underlying engine does not yet expose a fully intervalized public model for every anga across the full civil day
- `v2` currently normalizes these intervals from current and previous day raw engine outputs
- this is acceptable for the provider contract, but exact multi-interval parity with Prokerala is not yet guaranteed, especially for `karana`

This should be treated as a documented behavioral limitation, not a silent implementation detail.

## How This Project Will Use The Response

This project stores the provider response inside a larger cached wrapper. `drik-service` should assume that only its own provider payload is authoritative for the integration contract.

The consumer will wrap the provider response roughly like this:

```json
{
  "service": "drik-service",
  "requestedDatetime": "2025-11-13T12:00:00.000Z",
  "date": "2025-11-13",
  "geohash": "tdr1",
  "requestOptions": {
    "la": "en",
    "output_timezone": "Asia/Kolkata"
  },
  "response": {
    "status": "ok",
    "data": {
      "...": "provider payload"
    }
  }
}
```

That wrapper is internal to this repo and not part of the provider contract.

## Acceptance Criteria

`drik-service` is considered integration-ready when:

- `POST /v2/panchanga` accepts the request body described above
- `aayanamasa` supports `1`, `3`, and `5`
- timestamps are ISO-8601 with offsets
- `status` and `data` are returned on success
- `nakshatra`, `tithi`, `karana`, and `yoga` are arrays of interval entries
- `auspicious_period` and `inauspicious_period` are present
- validation errors use the stable error wrapper
- timezone behavior is documented and stable
- the known interval-generation limitation is explicitly documented

## Next Steps

Before freezing this as an external public contract, `drik-service` should still add:

- auth, if this will be called outside a trusted private network
- OpenAPI examples or JSON Schema for `/v2/panchanga`
- a short compatibility note documenting known differences from Prokerala behavior
