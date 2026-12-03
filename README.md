# 🧹 CSV Data Cleaning Toolkit

A simple web app that checks the quality of a CSV/Excel file and cleans it in a few clicks.

**Live demo:** _add your Streamlit link here_

## Features
- Upload CSV or Excel (`.csv`, `.xlsx`, `.xls`), including files with Persian/Arabic text
- Data quality report: missing values, data types, unique values per column, duplicate rows
- Cleaning options:
  - Standardize column names
  - Trim whitespace and treat empty strings as missing
  - Remove duplicate rows
  - Drop columns with too many missing values
  - Drop or fill missing values (median / mean / zero for numbers, most frequent value for text)
- Before/after comparison and a log of what was changed
- Download the cleaned file and the quality report

## Screenshots
_Add 1–2 screenshots here (upload screen and quality report)._

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy for free
1. Push this repo to GitHub.
2. Go to [share.streamlit.io](https://share.streamlit.io), sign in with GitHub, and choose this repo with `app.py` as the main file.
3. Copy the app link into the **Live demo** line above.

## Tech
Python · pandas · Streamlit
