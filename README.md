# ANKORA Graph
Student Performance Analytics & Smart Result Generation for S.N. CBSE School, Birpur.
Developed by Aniket Sharma.

## Architecture
```
app.py                  entry point and step router
ui/common.py            state, theme, navigation
ui/setup_pages.py       welcome, student, examinations
ui/marks_page.py        subjects, marks, Excel/JSON
ui/result_pages.py      graph, insights, PDF
ankora/models.py        Pydantic data model and validation
ankora/analytics.py     all calculations
ankora/excel_io.py      Excel import and export
ankora/charts.py        Plotly screen graph, Matplotlib PNG/PDF graph
ankora/ai.py            Groq call and rule-based fallback
ankora/pdf_report.py    A4 PDFs
sample_data/            fictional student (JSON and Excel)
tests/test_core.py      tests for calculations, files and PDF
```

## Run locally
Python 3.10 or newer.
```
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # Linux or macOS
pip install -r requirements.txt
copy .env.example .env          # Linux or macOS: cp
streamlit run app.py
```
Put your Groq key in `.env`. Without a key the app still works, using rule-based insights.

To open it on a phone on the same Wi-Fi, use the "Network URL" that Streamlit prints.

Try it: on the Welcome screen, restore `sample_data/sample_student.json`.

## Deploy on Streamlit Community Cloud
1. Push this folder to a GitHub repository (`.env` and `secrets.toml` are ignored).
2. At share.streamlit.io, create an app from the repository with `app.py` as the main file.
3. In the app's Secrets settings, add `GROQ_API_KEY = "..."`.

A public app using your key lets any visitor spend your Groq quota. Restrict viewers for school use.
Student data is processed on the server running the app, so get the school's permission before
entering real records on a cloud host.

## Tests
```
pip install pytest
pytest -q
```

## Rules used
- Percentages: marks / maximum for that subject and examination.
- Absent: left out of the graph and subject trends; counted as zero in totals unless you switch it off.
- NA: left out of everything. Blank: left out, and the PDF is marked PROVISIONAL.
- Improving or declining: a change of 5 points or more, first recorded to latest.
- Next target: latest percentage + 5, capped at 100.
- Grade bands are an example. Change them in `ui/common.py` to match school policy.

## Limits
- One student at a time. Data lives in the browser session, so download a backup before closing.
- Photos and logos are not stored in backups.
- Enter names in English: Hindi (Devanagari) text does not render correctly in the PDF.
- Internet research for study resources (optional in the spec) is not included.
- The on-screen graph loads Plotly.js from a CDN, so it needs internet.
