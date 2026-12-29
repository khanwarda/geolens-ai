# GeoLens AI · Live bilingual evaluation

Phase 6 · gemini-3.1-flash-lite · 2026-12-28 UTC

## Results by question language

| Language | Passed / attempted | Accuracy | Numbers correct | Language consistent | Median SDK time | Reported tokens |
|---|---:|---:|---:|---:|---:|---:|
| English | 7/9 | 77.78% | 7/9 | 7/9 | 854.86 ms | 2,900 |
| Roman Urdu | 8/9 | 88.89% | 8/9 | 8/9 | 1,165.82 ms | 3,357 |
| Overall | 15/18 | 83.33% | 15/18 | 15/18 | 899.42 ms | 6,257 |

Of 18 planned questions, 0 were not run. API errors recorded: 3. Input tokens: 4,923. Output tokens: 1,334. Token counts sum only reported Gemini usage. Missing token counts are unknown, not zero. Timings include unsuccessful calls. Mean SDK latency was 3,554.93 ms and mean end-to-end case time was 3,608.85 ms, excluding pauses.

## Method

- The prior smoke test passed and was not repeated. Its tokens and latency are excluded. Each attempted golden question was sent once. The run resumed at the next pending case after interruptions. Cases 4 and 5 returned HTTP 504. Case 17 ended in a connection error. The shortest measured pause between a response and the next request was 5.030 seconds.
- Gemini extracted structured intent. Python calculated temperatures and formatted the answers using saved [June ERA5 data](../data/era5_2024-06.json) and [April and September records](era5_reference.json) from [Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api). Dates are local to Asia/Karachi. Temperatures are at 2 m in °C. Thresholds are strictly greater than the specified value.
- Each expected value, date and leader was fixed in the [golden cases](golden.json). Expected phrasing uses the earlier [offline replay](offline_results.json). Actual text is the application answer produced from the live intent. Gemini received the question, instructions and schema only.
- A pass requires the expected intent fields, language tag and matching template language, numerical values, dates and comparison leaders. Language consistency checks the tag and heading. It does not rate fluency. A dash means unavailable or not applicable. Ungraded outputs do not count as correct.
- The set covers nine paired questions across three cities. Results describe this set only. Fixed templates and common reference data limit independence. This measures query handling, not forecast accuracy or the quality of ERA5 estimates.

## Case records

SDK time measures the blocking Gemini generation call. Case time also includes setup, validation, calculation and rendering. All times are milliseconds. See the [live JSON](live_phase6.json) for timestamps and parsed fields.

### 01 · English · PASS

What was the average temperature in Karachi in June 2024?

| Expected answer | Actual answer |
|---|---|
| Average temperature · 2024-06-01 to 2024-06-30<br>Karachi — 32.00 °C | Average temperature · 2024-06-01 to 2024-06-30<br>Karachi — 32.00 °C |

| Numbers correct | Language consistent | SDK ms | Case ms | Input | Output | Total | Failure reason |
|---|---|---:|---:|---:|---:|---:|---|
| Yes | Yes | 767.38 | 900.05 | 325 | 73 | 398 | — |

### 02 · Roman Urdu · PASS

June 2024 mein Karachi ka ausat darja hararat kya tha?

| Expected answer | Actual answer |
|---|---|
| Ausat temperature · 2024-06-01 se 2024-06-30<br>Karachi — 32.00 °C | Ausat temperature · 2024-06-01 se 2024-06-30<br>Karachi — 32.00 °C |

| Numbers correct | Language consistent | SDK ms | Case ms | Input | Output | Total | Failure reason |
|---|---|---:|---:|---:|---:|---:|---|
| Yes | Yes | 722.09 | 765.85 | 328 | 75 | 403 | — |

### 03 · English · PASS

What was Lahore's highest temperature in April 2024?

| Expected answer | Actual answer |
|---|---|
| Highest temperature · 2024-04-01 to 2024-04-30<br>Lahore — 37.20 °C | Highest temperature · 2024-04-01 to 2024-04-30<br>Lahore — 37.20 °C |

| Numbers correct | Language consistent | SDK ms | Case ms | Input | Output | Total | Failure reason |
|---|---|---:|---:|---:|---:|---:|---|
| Yes | Yes | 793.88 | 826.64 | 325 | 91 | 416 | — |

### 04 · Roman Urdu · ERROR

April 2024 mein Lahore mein sab se zyada temperature kitna tha?

| Expected answer | Actual answer |
|---|---|
| Sab se zyada temperature · 2024-04-01 se 2024-04-30<br>Lahore — 37.20 °C | — |

| Numbers correct | Language consistent | SDK ms | Case ms | Input | Output | Total | Failure reason |
|---|---|---:|---:|---:|---:|---:|---|
| — | — | 14,908.86 | 14,928.23 | — | — | — | HTTP 504 · Gateway timeout |

### 05 · English · ERROR

What was the minimum temperature in Islamabad in September 2024?

| Expected answer | Actual answer |
|---|---|
| Lowest temperature · 2024-09-01 to 2024-09-30<br>Islamabad — 23.00 °C | — |

| Numbers correct | Language consistent | SDK ms | Case ms | Input | Output | Total | Failure reason |
|---|---|---:|---:|---:|---:|---:|---|
| — | — | 14,552.12 | 14,641.14 | — | — | — | HTTP 504 · Gateway timeout |

### 06 · Roman Urdu · PASS

September 2024 mein Islamabad ka sab se kam darja hararat kya tha?

| Expected answer | Actual answer |
|---|---|
| Sab se kam temperature · 2024-09-01 se 2024-09-30<br>Islamabad — 23.00 °C | Sab se kam temperature · 2024-09-01 se 2024-09-30<br>Islamabad — 23.00 °C |

| Numbers correct | Language consistent | SDK ms | Case ms | Input | Output | Total | Failure reason |
|---|---|---:|---:|---:|---:|---:|---|
| Yes | Yes | 1,202.88 | 1,253.62 | 329 | 93 | 422 | — |

### 07 · English · PASS

Which dates were coldest in Karachi in June 2024?

| Expected answer | Actual answer |
|---|---|
| Coldest dates · 2024-06-01 to 2024-06-30<br>Karachi — 28.40 °C (2024-06-07, 2024-06-08) | Coldest dates · 2024-06-01 to 2024-06-30<br>Karachi — 28.40 °C (2024-06-07, 2024-06-08) |

| Numbers correct | Language consistent | SDK ms | Case ms | Input | Output | Total | Failure reason |
|---|---|---:|---:|---:|---:|---:|---|
| Yes | Yes | 854.86 | 884.41 | 324 | 92 | 416 | — |

### 08 · Roman Urdu · PASS

June 2024 mein Karachi ke sab se thanday din kaun se thay?

| Expected answer | Actual answer |
|---|---|
| Sab se thanday din · 2024-06-01 se 2024-06-30<br>Karachi — 28.40 °C (2024-06-07, 2024-06-08) | Sab se thanday din · 2024-06-01 se 2024-06-30<br>Karachi — 28.40 °C (2024-06-07, 2024-06-08) |

| Numbers correct | Language consistent | SDK ms | Case ms | Input | Output | Total | Failure reason |
|---|---|---:|---:|---:|---:|---:|---|
| Yes | Yes | 1,270.79 | 1,306.57 | 328 | 94 | 422 | — |

### 09 · English · PASS

When was Islamabad's hottest day in June 2024?

| Expected answer | Actual answer |
|---|---|
| Hottest dates · 2024-06-01 to 2024-06-30<br>Islamabad — 43.30 °C (2024-06-17) | Hottest dates · 2024-06-01 to 2024-06-30<br>Islamabad — 43.30 °C (2024-06-17) |

| Numbers correct | Language consistent | SDK ms | Case ms | Input | Output | Total | Failure reason |
|---|---|---:|---:|---:|---:|---:|---|
| Yes | Yes | 738.66 | 774.28 | 325 | 92 | 417 | — |

### 10 · Roman Urdu · PASS

Islamabad mein June 2024 ka sab se garam din kab tha?

| Expected answer | Actual answer |
|---|---|
| Sab se garam din · 2024-06-01 se 2024-06-30<br>Islamabad — 43.30 °C (2024-06-17) | Sab se garam din · 2024-06-01 se 2024-06-30<br>Islamabad — 43.30 °C (2024-06-17) |

| Numbers correct | Language consistent | SDK ms | Case ms | Input | Output | Total | Failure reason |
|---|---|---:|---:|---:|---:|---:|---|
| Yes | Yes | 1,165.82 | 1,241.5 | 327 | 76 | 403 | — |

### 11 · English · PASS

How many days in Lahore exceeded 40°C in June 2024?

| Expected answer | Actual answer |
|---|---|
| Days with daily high above 40 °C · 2024-06-01 to 2024-06-30<br>Lahore — 20 days | Days with daily high above 40 °C · 2024-06-01 to 2024-06-30<br>Lahore — 20 days |

| Numbers correct | Language consistent | SDK ms | Case ms | Input | Output | Total | Failure reason |
|---|---|---:|---:|---:|---:|---:|---|
| Yes | Yes | 5,498.9 | 5,538.91 | 329 | 97 | 426 | — |

### 12 · Roman Urdu · PASS

June 2024 mein Lahore mein kitne din 40°C se zyada garmi thi?

| Expected answer | Actual answer |
|---|---|
| Jin dinon mein rozana maximum 40 °C se zyada tha · 2024-06-01 se 2024-06-30<br>Lahore — 20 din | Jin dinon mein rozana maximum 40 °C se zyada tha · 2024-06-01 se 2024-06-30<br>Lahore — 20 din |

| Numbers correct | Language consistent | SDK ms | Case ms | Input | Output | Total | Failure reason |
|---|---|---:|---:|---:|---:|---:|---|
| Yes | Yes | 2,246.39 | 2,283.27 | 334 | 102 | 436 | — |

### 13 · English · PASS

Compare the average temperature of Karachi, Lahore and Islamabad in June 2024.

| Expected answer | Actual answer |
|---|---|
| Average temperature · 2024-06-01 to 2024-06-30<br>Karachi — 32.00 °C<br>Lahore — 34.81 °C<br>Islamabad — 32.81 °C<br>Highest — Lahore | Average temperature · 2024-06-01 to 2024-06-30<br>Karachi — 32.00 °C<br>Lahore — 34.81 °C<br>Islamabad — 32.81 °C<br>Highest — Lahore |

| Numbers correct | Language consistent | SDK ms | Case ms | Input | Output | Total | Failure reason |
|---|---|---:|---:|---:|---:|---:|---|
| Yes | Yes | 807.36 | 875.77 | 328 | 99 | 427 | — |

### 14 · Roman Urdu · PASS

June 2024 mein Karachi, Lahore aur Islamabad ka ausat temperature compare karein.

| Expected answer | Actual answer |
|---|---|
| Ausat temperature · 2024-06-01 se 2024-06-30<br>Karachi — 32.00 °C<br>Lahore — 34.81 °C<br>Islamabad — 32.81 °C<br>Sab se zyada — Lahore | Ausat temperature · 2024-06-01 se 2024-06-30<br>Karachi — 32.00 °C<br>Lahore — 34.81 °C<br>Islamabad — 32.81 °C<br>Sab se zyada — Lahore |

| Numbers correct | Language consistent | SDK ms | Case ms | Input | Output | Total | Failure reason |
|---|---|---:|---:|---:|---:|---:|---|
| Yes | Yes | 895.72 | 942.23 | 330 | 102 | 432 | — |

### 15 · English · PASS

What was the mean temperature in Lahore on 1 June 2024?

| Expected answer | Actual answer |
|---|---|
| Average temperature · 2024-06-01<br>Lahore — 35.90 °C | Average temperature · 2024-06-01<br>Lahore — 35.90 °C |

| Numbers correct | Language consistent | SDK ms | Case ms | Input | Output | Total | Failure reason |
|---|---|---:|---:|---:|---:|---:|---|
| Yes | Yes | 903.12 | 961.98 | 327 | 73 | 400 | — |

### 16 · Roman Urdu · PASS

1 June 2024 ko Lahore mein ausat temperature kitna tha?

| Expected answer | Actual answer |
|---|---|
| Ausat temperature · 2024-06-01<br>Lahore — 35.90 °C | Ausat temperature · 2024-06-01<br>Lahore — 35.90 °C |

| Numbers correct | Language consistent | SDK ms | Case ms | Input | Output | Total | Failure reason |
|---|---|---:|---:|---:|---:|---:|---|
| Yes | Yes | 818.16 | 873.06 | 327 | 93 | 420 | — |

### 17 · English · ERROR

How many days had a daily mean above 32°C in Karachi in June 2024?

| Expected answer | Actual answer |
|---|---|
| Days with daily mean above 32 °C · 2024-06-01 to 2024-06-30<br>Karachi — 11 days | — |

| Numbers correct | Language consistent | SDK ms | Case ms | Input | Output | Total | Failure reason |
|---|---|---:|---:|---:|---:|---:|---|
| — | — | 15,040.34 | 15,060.09 | — | — | — | Connection error (no response) |

### 18 · Roman Urdu · PASS

June 2024 mein Karachi ka rozana ausat temperature kitne din 32°C se zyada tha?

| Expected answer | Actual answer |
|---|---|
| Jin dinon mein rozana ausat 32 °C se zyada tha · 2024-06-01 se 2024-06-30<br>Karachi — 11 din | Jin dinon mein rozana ausat 32 °C se zyada tha · 2024-06-01 se 2024-06-30<br>Karachi — 11 din |

| Numbers correct | Language consistent | SDK ms | Case ms | Input | Output | Total | Failure reason |
|---|---|---:|---:|---:|---:|---:|---|
| Yes | Yes | 801.34 | 901.63 | 337 | 82 | 419 | — |
