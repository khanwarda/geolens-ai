# geolens-ai
AI-powered bilingual weather data analysis assistant

## Phase 1

GeoLens AI se Karachi, Lahore aur Islamabad ke purane temperature ka jaiza lein.
Manual dashboard bina key ke chalta hai. English aur Roman Urdu ke liye
Ask GeoLens ko Gemini ki zaroorat hai. [Phase 7 readiness report](PHASE7_READINESS.md)
aur [project checkpoint](PROJECT_STATUS.md) mein current status dekhein.

### Local setup

Python 3.12 aur Git ke saath project folder mein yeh commands chalayein.
Pehli command sirf naya environment banane ke liye hai.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pip check
python -m pytest -q
python -m streamlit run app.py
```

Offline tests ke liye key ki zaroorat nahi. .env.example sirf namoona hai.
Asli key kabhi Git mein save na karein.

## Phase 2 — June 2024 ka temperature

[Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api)
se ECMWF ERA5 ka data liya gaya hai. ERA5 purani observations aur weather model
ko mila kar ilaqay ka temperature estimate karta hai. Yeh kisi aik station ki
seedhi reading nahi hai. [Open-Meteo](https://open-meteo.com/) data
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) ke tehat hai.

[Open-Meteo Geocoding](https://open-meteo.com/en/docs/geocoding-api) mein
GeoNames se shehar verify kiye. Endpoint `https://geocoding-api.open-meteo.com/v1/search`
par `name` mein shehar ka naam, `count=1` aur `countryCode=PK` bheje.
Neeche har joray mein pehle latitude aur phir longitude hai. ERA5 ka grid
point woh jagah hai jis ke liye API ne model ka data diya.

| Shehar | GeoNames ID | Shehar ke coordinates | ERA5 grid point |
|---|---|---|---|
| Karachi | 1174872 | 24.8608, 67.0104 | 25.0, 67.0 |
| Lahore | 1172451 | 31.558, 74.35071 | 31.5, 74.25 |
| Islamabad | 1176615 | 33.72148, 73.04329 | 33.75, 73.0 |

### Dobara data lena

Har shehar ke coordinates ke saath `GET https://archive-api.open-meteo.com/v1/archive`
par yeh parameters bheje. Start aur end dono din shamil hain.

| Parameter | Value |
|---|---|
| latitude, longitude | Upar diye gaye shehar ke coordinates |
| models | era5 |
| start_date, end_date | 2024-06-01, 2024-06-30 |
| daily | temperature_2m_mean,temperature_2m_min,temperature_2m_max |
| temperature_unit | celsius |
| timezone | Asia/Karachi |

`daily` mein zameen se 2 meter upar hawa ka rozana ausat, sab se kam aur
sab se zyada temperature milta hai. Grid selection aur elevation ke liye
Open-Meteo ki default settings istemal hui hain.

- [Saved record](data/era5_2024-06.json) mein har shehar ki location, dono URLs,
  parameters, data lene ka UTC waqt aur API ka poora JSON jawab hai.
- `python -m pytest -q` saved data se offline checks chalata hai.
- `python -m scripts.verify_weather` internet se locations aur temperatures dobara
  leta hai. Teeno shehar pass hon to yeh saved record replace karega. Purane
  record ko rakhna ho to pehle uski copy bana lein.
- `src.weather_service.fetch_temperatures(city, start, end)` mein Python ki
  `date` values dein. Jawab par `.to_frame()` se Pandas table milegi.

Connection ke liye 5 seconds aur data parhne ke dauran har wait ke liye 20 seconds
ki limit hai. Program chalte waqt 32 tak kamyab requests ke jawab memory mein
rehte hain. `clear_cache()` se inhein hata sakte hain. Ghalat timezone, unit,
missing ya duplicate tareekh, khaali value ya min ≤ mean ≤ max ki khilaf warzi
par service error deti hai. Koi value andazay se nahi bhari jati.

## Phase 3 — Temperature ka hisaab

[Calculations](src/calculations.py) mein aik shehar ke liye `analyze_temperatures`
aur do ya zyada shehron ke liye `compare_cities` istemal karein. Dono ko
Phase 2 ki `record.to_frame()` wali Pandas table, shuru aur aakhri din
(Python `date`) aur `threshold_c` chahiye. Comparison mein har shehar ki
table us ke naam ke saath dictionary mein dein.

### Hisaab ke rules

- Din Asia/Karachi ke mutabiq hain. Shuru aur aakhri din dono shamil hain.
  Har din ka wazan barabar hai. Temperature aur threshold Celsius (°C) mein hain.
- Ausat ke liye rozana mean ka jor dinon ki tadaad se divide hota hai.
  Synthetic misaal mein 12, 15 aur 18 ka ausat (12 + 15 + 18) / 3 = 15°C hai.
- Garam tareekh daily maximum ki sab se bari value se milti hai. Thandi
  tareekh daily minimum ki sab se chhoti value se milti hai. Barabari par
  tamam tareekhein pehle din se aakhri din tak dikhayi jati hain.
- `threshold_c=40` par aam tor par `metric="max"` use hota hai. Sirf 40°C
  se **zyada** wale din gine jate hain. Bilkul 40°C wala din shamil nahi.
  `metric="mean"` ya `"min"` se sirf is ginti ka paimana badalta hai.
- Shehron ke liye sab se bara ausat, sab se bara maximum, sab se chhota
  minimum aur threshold se upar sab se zyada din alag alag compare hote
  hain. Barabari par sab naam A se Z tak aate hain.
- Pehle hisaab aur muqabla hota hai. Phir `display_c` do decimal tak
  dikhata hai. Bilkul aadhe par zero se door round hota hai, jaise
  1.005 se 1.01 aur -1.005 se -1.01. Din poore adad mein aate hain.
- Har shehar ke liye wohi tamam tareekhein lazmi hain. Khaali table,
  missing ya duplicate din, extra din, missing ya ghair adadi temperature,
  NaN, infinity ya min ≤ mean ≤ max mein ghalti par `ValueError` aata hai.
  Pura comparison rukta hai. Koi din chhora ya zero se bhara nahi jata.

### Saved data par offline jaanch

Project folder mein virtual environment activate karke yeh commands chalayein.

```bash
python -m scripts.verify_calculations
python -m pytest -q
```

Pehli command [saved ERA5 record](data/era5_2024-06.json) se 1–30 June 2024
ka hisaab dobara karti hai. Yeh API ko call ya record ko tabdeel nahi karti.

| Shehar | Ausat °C | Sab se zyada °C (June) | Sab se kam °C (June) | Max > 40°C ke din |
|---|---:|---|---|---:|
| Karachi | 32.00 | 39.30 (1) | 28.40 (7, 8) | 0 |
| Lahore | 34.81 | 44.40 (1) | 23.70 (6) | 20 |
| Islamabad | 32.81 | 43.30 (17) | 21.80 (7) | 16 |

[Historical test](tests/test_era5_calculations.py) saved record par chalta hai.
[Synthetic tests](tests/test_calculations.py) mein sirf haath se hisaab
check karne ke liye banaye hue chhote examples hain. Unka shehron ki
historical report mein koi hissa nahi.

## Phase 4 — Streamlit dashboard

Virtual environment activate karne ke baad project folder mein yeh command chalayein.

```bash
python -m streamlit run app.py
```

- **Focus city** se Karachi, Lahore ya Islamabad chunain. Cards, rozana chart,
  map par nishan aur table us shehar ke mutabiq badalte hain. City comparison
  mein wohi tareekhein teeno shehron par lagti hain.
- **Start date** aur **End date** dono shamil hain. **Reset** Karachi aur
  1–30 June 2024 wapas lata hai. Kisi aik din ke liye dono tareekhein aik rakhein.
- **Saved data · ERA5** ka matlab hai ke poori range June 2024 mein hai.
  Is surat mein [local file](data/era5_2024-06.json) se data check karke nikalta hai.
- **Live API · ERA5 archive** mein kisi bhi din ka June 2024 se bahar hona
  poori range ko Open-Meteo archive par bhejta hai. Yeh purane mausam ka data
  hai. Kamyab requests ki copies memory mein rehti hain. Agar data adhoora
  ho to dashboard comparison rok deta hai. Retry ya Reset istemal karein.
- Trend par cursor le ja kar us din ke temperatures dekhein. Legend mein
  kisi line ke naam par click karke usay chhupa ya dobara dikha sakte hain.
  Rang ke saath mukhtalif line styles aur rozana readings ki table bhi di hai.
- [Local map](assets/region.svg) ke liye [Natural Earth 1:110m Admin 0,
  v5.1.2](https://github.com/nvkelso/natural-earth-vector/blob/v5.1.2/geojson/ne_110m_admin_0_countries.geojson)
  ki public domain boundaries istemal hui hain. Nishan verified city coordinates
  par hain. Map ko internet ya API key nahi chahiye.

[Offline interface tests](tests/test_dashboard.py) ke liye
`python -m pytest -q tests/test_dashboard.py` chalayein.

## Phase 5 — Ask GeoLens

Dashboard mein **Ask GeoLens** kholein. English ya Roman Urdu mein aik sawal
poochhein. Shehar ka poora naam, saal, muddat aur paimana likhein. Misalein
neeche hain.

- What was Karachi’s average temperature in June 2024?
- June 2024 mein Lahore mein kitne din 40°C se zyada garmi thi?
- Karachi aur Islamabad ka June 2024 ka ausat temperature compare karein.

Sawal ke filters dashboard se alag hain. [Gemini](src/gemini_service.py) ko sirf
sawal, parsing ki hidayaat aur [JSON schema](src/schemas.py) milte hain.
Tasdeeq ke baad [Python](src/answers.py) daily mean ka ausat, maximum, minimum,
garam ya thandi tareekhein, ya had se upar din calculate karta hai. Aik se
zyada shehron ka muqabla aik hi muddat par hota hai. Had ke liye aam tor par
daily maximum use hota hai. Mean ya minimum chahiye ho to sawal mein batayein.
Sirf had se **zyada** din gine jate hain. Jawab ka matn aur numbers local hain.
Model ki taraf se diya hua code, function ya numerical jawab nahi chalta.

### Settings aur quota

- Gemini ke baghair manual dashboard kaam karta hai. App sirf environment
  variables ya Streamlit Secrets se GEMINI_API_KEY aur optional GEMINI_MODEL
  parhti hai. Local .env file khud se load nahi hoti. Chat aur sawal mein
  credentials ya private data na likhein.
- Default model gemini-3.1-flash-lite hai. [Google ki pricing](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.1-flash-lite)
  mein free tier listed hai. Account ki access, billing aur quota Google par
  depend karte hain. App paid model par khud switch nahi karti. Agar project
  par billing enabled hai to request par charges lag sakte hain.
- Har Gemini attempt ki timeout setting 15 seconds hai. Temporary connection
  error ya HTTP 504 par 5 aur phir 10 seconds baad dobara koshish ho sakti hai.
  Aik sawal par zyada se zyada 3 attempts hain. Filters badalne se Gemini
  ko dobara sawal nahi jata.
- Pydantic fields aur rules check karta hai. Model sawal ki tafseer mein
  ghalti kar sakta hai. Jawab mein shehar, muddat aur paimana check karein.

### Offline aur live evaluation

`python -m pytest -q` mein SDK aur archive ki network calls mock hoti hain.
[Golden set](evals/golden.json) mein 9 English aur 9 Roman Urdu sawal hain.
Har sawal ke liye expected intent, numerical values aur jahan zaroori ho
tareekhein aur comparison ke natayij diye hain. June ka data dashboard ki
saved file se hai. Lahore April 2024 aur Islamabad September 2024 ke liye
[alag ERA5 record](evals/era5_reference.json) mein original Open-Meteo
responses aur retrieval parameters hain. Offline replay model ki accuracy
nahi naapta.

## Phase 6 — Cloud secret aur Gemini ki jaanch

1. [Google AI Studio](https://aistudio.google.com/api-keys) mein project ka
   tier dekhein. [Rate limits](https://aistudio.google.com/rate-limit) par
   usi project ke liye `gemini-3.1-flash-lite` ki active limits dekhein.
   Din ki baqi requests, RPM (requests per minute) aur TPM (input tokens
   per minute) alag hain. Project ki doosri apps bhi quota istemal kar sakti hain.
   Public pricing se kisi account ki billing ya baqi quota sabit nahi hota.
2. Cloud desktop app mein is chat ke **Edit Environment** mein **Network secrets**
   kholein. Vault mein Gemini key ka secure entry select ya create karein.
   Secret aur environment variable ka naam `GEMINI_API_KEY` rakhein.
   Allowed domain sirf `generativelanguage.googleapis.com` ho. **Apply to this chat**
   chunein. Raw key chat, terminal, logs, repo ya report mein na rakhein.
   SDK HTTPS request mein `x-goog-api-key` header use karta hai. Cloud proxy
   matching destination par secret lagata hai. Agar proxy ke saath
   incompatibility confirm ho to Vault se secure environment variable bind karein.
3. Naye process mein binding check karein. Key ki value display na karein.
   SDK ka live smoke test hi model ki asal access check karta hai.
   HTTP 200 bhi apne aap mein free billing ka proof nahi hai.

### Alag reports

- `python -m scripts.evaluate_gemini --offline` saved ERA5 par expected intents
  ka replay karta hai aur naya result `evals/offline_replay.json` mein rakhta hai.
  [Original offline report](evals/offline_results.json) mein
  numerical results aur template ki zaban check hoti hai. Is se Gemini ki
  samajhne ki salahiyat measure nahi hoti.
- [Live runner](scripts/evaluate_gemini.py) ke flags dekhne ke liye
  `python -m scripts.evaluate_gemini --help` use karein. Live mode ke liye
  `--live`, `--free-tier-confirmed`, `--remaining`, `--rpm` aur `--tpm` chahiye.
  Sirf AI Studio mein verify ki hui limits use karein. Runner har request
  ke liye 2,000 input tokens ka ehtiyati andaza use karta hai. Actual quota
  Google lagata hai. Phase 6 ke runner mein retries band hain.
- Pehli request alag smoke case hai. Karachi ka 1 June 2024 ka daily mean
  saved data ke mutabiq 33.20°C hai. Smoke pass hone par 18 golden cases
  tartib se chalte hain. Puri run ke liye kul 19 requests chahiye.
  Quota ya authentication error par run rukta hai. HTTP 502, 503 ya 504
  par error record hota hai aur agli query chalti hai. Har request ke baad
  kam az kam 5 seconds ka waqfa hai.
- Nayi live run ki alag `evals/live_<UTC>.json` report hoti hai.
  `--resume` sirf `evals/live_phase6.json` ke pending cases chalata hai. Is mein
  expected aur validated actual intent, Python se nikla jawab, numerical
  match, language tag aur template ka match, aur sanitized error code hain.
  Ghalat shehar ya muddat par data fetch nahi hota. Aisi surat mein
  numerical score `null` hai. Raw API response ya headers save nahi hote.

### Phase 6 ke live natayij

Model `gemini-3.1-flash-lite` ne 9 sawalon ke English aur Roman Urdu versions
alag alag samjhe. Pehle ka smoke test dobara nahi chalaya aur usay is score
mein shamil nahi kiya. Har sawal aik baar bheja gaya.

| Zaban | Pass | Accuracy | Sahi numbers | Zaban match | API errors |
|---|---:|---:|---:|---:|---:|
| English | 7/9 | 77.78% | 7/9 | 7/9 | 2 |
| Roman Urdu | 8/9 | 88.89% | 8/9 | 8/9 | 1 |
| Overall | 15/18 | 83.33% | 15/18 | 15/18 | 3 |

Cases 4 aur 5 par HTTP 504 timeout mila aur case 17 par connection error aaya.
Teeno ko score mein shamil kiya gaya hai. Jawab na milne par number aur zaban
verify nahi ho sakte. 15 jawabon ka matn expected template se poora
match hua. Gemini ne sawal ko JSON mein badla. Python ne saved Open-Meteo
ERA5 data par hisaab kiya. Zaban ki jaanch mein language tag aur jawab ki
heading check hui. Yeh chhota test set aam guftagu ya mausam ki peshgoi
ki accuracy nahi naapta.

Requests ke darmiyan sab se chhota waqfa 5.030 seconds tha. API ka median
waqt 899.42 ms tha. Gemini ne 6,257 tokens report kiye.
Jahan usage nahi mili, wahan kharch maloom nahi hai.

- [Academic portfolio PDF](evals/GeoLens-Phase-6.pdf)
- [Har sawal ka expected aur actual jawab](evals/phase6_report.md)
- [Live JSON, timings aur numerical details](evals/live_phase6.json)
- [Offline replay](evals/offline_results.json) alag hai. Is mein model ke jawab simulate hue.

## Phase 7 — Reliability aur deployment ki tayyari

**Original Phase 6 result 15/18 (83.33%) hi hai.** Alag [live follow-up](evals/phase7_followup.json)
mein sirf pehle fail hone wale cases 4, 5 aur 17 chale. Teenon pehli koshish
mein pass hue. Is se yeh sabit nahi hota ke retries ne accuracy barhai.
Retry behavior simulated network failures se verify hua. Original files verify
karne ke liye project root mein `sha256sum -c evals/phase6.sha256` chalayein.

### Streamlit Community Cloud

- GitHub par project files available hone ke baad main file `app.py` aur
  Python **3.12** select karein. App ke liye root ka `requirements.txt` kaafi
  hai. Tests ke liye `requirements-dev.txt` hai. Is checkpoint par GitHub
  push aur hosted deployment nahi hue.
- `src/`, `assets/`, `data/era5_2024-06.json` aur `.streamlit/config.toml`
  app ke saath rakhein. Sirf manual mode ke liye koi Gemini secret zaroori nahi.
- Community Cloud mein **Advanced settings → Secrets** mein root-level
  `GEMINI_API_KEY` aur agar zaroorat ho to `GEMINI_MODEL` set hota hai.
  Codex ka scoped HTTP secret wahan khud transfer nahi hota. Asli key Git,
  README, app input, logs ya chat mein na rakhein.
- [Python aur app settings](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)
  · [Dependencies](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies)
  · [Secrets](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management)

### Asal hudood

- Sirf Karachi, Lahore aur Islamabad ke historical temperatures, °C aur
  Asia/Karachi ke din support hote hain. Sawal mein poora shehar, saal,
  muddat aur aik supported operation chahiye. Forecast aur barish shamil nahi.
- ERA5 grid ke andazay hain. Station ki seedhi reading se farq ho sakta hai.
  Dashboard mein June 2024 ke bahar Open-Meteo access chahiye. Naye ya
  adhoore records par calculation ruk sakti hai. Evaluation ke liye April
  aur September ke fixed records alag hain.
- Gemini ko sawal bheja jata hai. Private ya sensitive maloomat na likhein.
  Gemini kabhi sawal ka matlab ghalat samajh sakta hai. In 18 cases se har
  mumkin English ya Roman Urdu sawal ki accuracy nahi maloom hoti.
- Authentication, quota, ghalat JSON aur validation errors par retry nahi
  hoti. Gemini unavailable ho to manual controls istemal kar sakte hain.
  Gemini ke process mein requests kam az kam 5 seconds ke faasle par
  shuru hoti hain. Har attempt quota mein gin sakta hai. Process 24 ghanton
  mein 500 attempts tak rakhta hai. Yeh counter restart par reset hota hai.
  Doosre processes, users ke apne tools aur project ki total usage Google
  control karta hai. Public traffic mein shared quota khatam ho sakta hai.
