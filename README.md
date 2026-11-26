# Bus Pass Expiry Tracker

A Python + Streamlit application based on the supplied GreenFuture Hack Project #53 brief.

## Features
- Dashboard with total, active, expiring-soon and expired pass counts
- Add bus pass records with validation
- Automatic expiry status calculation
- Search and status filtering
- Delete records
- Bulk CSV import with row-level error reporting
- Local JSON and CSV persistence
- Summary metrics and Markdown, CSV and JSON exports
- Charts for status and pass category

## Requirements
- Python 3.10 or newer

## Run the application
1. Extract the ZIP file.
2. Open a terminal in the project folder.
3. (Optional) Create and activate a virtual environment.
4. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

5. Start Streamlit:

   ```bash
   streamlit run app.py
   ```

The app opens in your browser. Records are saved in `bus_passes.json` and `bus_passes.csv` in the project folder.

## CSV import format
Required columns: `pass_id, holder_name, route, category, issue_date, expiry_date`

Optional columns: `fare, phone, notes`

Dates must use `YYYY-MM-DD`.
