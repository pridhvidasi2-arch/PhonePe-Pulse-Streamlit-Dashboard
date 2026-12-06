# PhonePe Pulse Data Analytics Dashboard (Streamlit)

## Project contents
- `app.py` — Streamlit dashboard application
- `data/` — six prepared PhonePe Pulse CSV files
- `requirements.txt` — Python packages

## Run locally (Windows)
1. Install Python 3.10 or newer.
2. Open this project folder in VS Code.
3. Open the VS Code terminal.
4. Install dependencies:

   ```bash
   python -m pip install -r requirements.txt
   ```

5. Start the dashboard:

   ```bash
   python -m streamlit run app.py
   ```

6. Streamlit will open the dashboard in your browser, usually at `http://localhost:8501`.

## Dashboard features
- Ten sidebar dropdown controls for year, quarter, state/UT, dashboard section, transaction measure, user measure, map measure, top-N count, trend metric, and category breakdown.
- Four KPIs.
- Year-wise trend and year-over-year change.
- State and district transaction analysis.
- Transaction category distribution.
- Mobile brand and registered-user analysis.
- State-level geographical bubble map.
- Dynamic business insights.
- Filtered transaction table and CSV download.

## Data note
The supplied CSV files cover 2018–2022. The geographical visualisation is a state-level bubble map using approximate state-centre coordinates because the supplied CSVs contain state/district names but no latitude/longitude or boundary geometry. It is not a district-boundary choropleth.
