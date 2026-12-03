"""CSV Data Cleaning Toolkit - Streamlit web app.

Upload a CSV/Excel file, get a data quality report, choose cleaning options,
and download the cleaned file.
"""

import io

import pandas as pd
import streamlit as st

ENCODINGS = ("utf-8-sig", "utf-8", "cp1256", "latin-1")  # cp1256 = Persian/Arabic Windows


# ---------------------------------------------------------------- loading
def load_file(uploaded) -> pd.DataFrame:
    """Read an uploaded CSV or Excel file into a DataFrame."""
    name = uploaded.name.lower()
    if name.endswith((".xlsx", ".xls")):
        return pd.read_excel(uploaded)

    raw = uploaded.getvalue()
    last_error = None
    for enc in ENCODINGS:
        try:
            return pd.read_csv(io.StringIO(raw.decode(enc)))
        except (UnicodeDecodeError, pd.errors.ParserError) as exc:
            last_error = exc
    raise ValueError(f"Could not read the file: {last_error}")


def sample_df() -> pd.DataFrame:
    """A small messy dataset for demo purposes."""
    return pd.DataFrame(
        {
            "Customer Name": ["Ali ", "Sara", "Sara", " Reza", None, "Maryam"],
            "Age": [34, 28, 28, None, 45, 31],
            "City": ["Tehran", "Shiraz", "Shiraz", "Tehran", "", "Isfahan"],
            "Monthly Fee": [120.5, 99.0, 99.0, None, 150.0, 110.0],
        }
    )


# ---------------------------------------------------------------- reporting
def missing_mask(df: pd.DataFrame) -> pd.DataFrame:
    """True where a cell is NaN or a blank string."""
    blank = df.apply(lambda s: s.map(lambda v: isinstance(v, str) and v.strip() == ""))
    return df.isna() | blank


def summary(df: pd.DataFrame) -> dict:
    return {
        "Rows": len(df),
        "Columns": df.shape[1],
        "Missing cells": int(missing_mask(df).sum().sum()),
        "Duplicate rows": int(df.duplicated().sum()),
    }


def quality_report(df: pd.DataFrame) -> pd.DataFrame:
    """Per-column quality report."""
    mask = missing_mask(df)
    report = pd.DataFrame(
        {
            "column": df.columns.astype(str),
            "dtype": df.dtypes.astype(str).values,
            "missing": mask.sum().values,
            "missing_%": (mask.mean() * 100).round(2).values,
            "unique_values": df.nunique(dropna=True).values,
        }
    )
    return report


# ---------------------------------------------------------------- cleaning
def clean(df: pd.DataFrame, opts: dict) -> tuple[pd.DataFrame, list[str]]:
    """Apply the chosen cleaning steps. Returns (cleaned_df, log)."""
    df = df.copy()
    log: list[str] = []

    if opts["std_cols"]:
        df.columns = (
            df.columns.astype(str)
            .str.strip()
            .str.lower()
            .str.replace(r"\s+", "_", regex=True)
        )
        log.append("Standardized column names (lowercase, underscores).")

    if opts["strip_ws"]:
        text_cols = df.select_dtypes(include=["object", "string"]).columns
        for col in text_cols:
            df[col] = df[col].map(lambda v: v.strip() if isinstance(v, str) else v)
            df[col] = df[col].replace("", pd.NA)
        log.append("Trimmed whitespace and turned empty strings into missing values.")

    if opts["drop_cols_threshold"] < 100:
        limit = opts["drop_cols_threshold"] / 100
        to_drop = [c for c in df.columns if df[c].isna().mean() > limit]
        if to_drop:
            df = df.drop(columns=to_drop)
            log.append(
                f"Dropped {len(to_drop)} column(s) with more than "
                f"{opts['drop_cols_threshold']}% missing: {', '.join(map(str, to_drop))}."
            )

    if opts["drop_dupes"]:
        before = len(df)
        df = df.drop_duplicates()
        log.append(f"Removed {before - len(df)} duplicate row(s).")

    strategy = opts["missing"]
    if strategy == "Drop rows with missing values":
        before = len(df)
        df = df.dropna()
        log.append(f"Dropped {before - len(df)} row(s) containing missing values.")
    elif strategy == "Fill missing values":
        for col in df.columns:
            if not df[col].isna().any():
                continue
            if pd.api.types.is_numeric_dtype(df[col]):
                method = opts["numeric_fill"]
                if method == "Median":
                    value = df[col].median()
                elif method == "Mean":
                    value = df[col].mean()
                else:
                    value = 0
                df[col] = df[col].fillna(value)
            else:
                mode = df[col].mode(dropna=True)
                df[col] = df[col].fillna(mode.iloc[0] if not mode.empty else "Unknown")
        log.append(
            f"Filled missing values (numeric: {opts['numeric_fill'].lower()}, "
            "text: most frequent value)."
        )

    if not log:
        log.append("No cleaning steps selected.")
    return df, log


def to_csv_bytes(df: pd.DataFrame) -> bytes:
    # utf-8-sig so Excel displays Persian/Arabic text correctly
    return df.to_csv(index=False).encode("utf-8-sig")


# ---------------------------------------------------------------- UI
def main() -> None:
    st.set_page_config(page_title="CSV Data Cleaning Toolkit", page_icon="🧹", layout="wide")
    st.title("🧹 CSV Data Cleaning Toolkit")
    st.caption("Upload a CSV or Excel file, check its quality, clean it, and download the result.")

    with st.sidebar:
        st.header("1. Data")
        uploaded = st.file_uploader("Upload CSV or Excel", type=["csv", "xlsx", "xls"])
        use_sample = st.checkbox("Use sample data instead")

        st.header("2. Cleaning options")
        opts = {
            "std_cols": st.checkbox("Standardize column names", value=True),
            "strip_ws": st.checkbox("Trim whitespace / empty strings to missing", value=True),
            "drop_dupes": st.checkbox("Remove duplicate rows", value=True),
            "drop_cols_threshold": st.slider(
                "Drop columns with more than X% missing (100 = keep all)", 0, 100, 100
            ),
            "missing": st.radio(
                "Missing values",
                ["Leave as is", "Drop rows with missing values", "Fill missing values"],
            ),
            "numeric_fill": "Median",
        }
        if opts["missing"] == "Fill missing values":
            opts["numeric_fill"] = st.selectbox("Fill numeric columns with", ["Median", "Mean", "Zero"])

    if uploaded is None and not use_sample:
        st.info("Upload a file from the sidebar, or tick **Use sample data** to try the app.")
        return

    try:
        df = sample_df() if use_sample else load_file(uploaded)
    except Exception as exc:  # noqa: BLE001 - show any read problem to the user
        st.error(f"Could not read the file: {exc}")
        return

    if df.empty:
        st.warning("The file has no data.")
        return

    cleaned, log = clean(df, opts)

    before, after = summary(df), summary(cleaned)
    cols = st.columns(len(before))
    for col, key in zip(cols, before):
        col.metric(key, after[key], delta=after[key] - before[key], delta_color="off")

    tab_orig, tab_report, tab_clean = st.tabs(["Original data", "Quality report", "Cleaned data"])

    with tab_orig:
        st.dataframe(df, use_container_width=True)

    with tab_report:
        st.subheader("Original file")
        report = quality_report(df)
        st.dataframe(report, use_container_width=True, hide_index=True)
        st.subheader("After cleaning")
        st.dataframe(quality_report(cleaned), use_container_width=True, hide_index=True)
        st.download_button(
            "Download quality report (CSV)",
            data=to_csv_bytes(report),
            file_name="quality_report.csv",
            mime="text/csv",
        )

    with tab_clean:
        st.subheader("What was done")
        for line in log:
            st.write(f"- {line}")
        st.dataframe(cleaned, use_container_width=True)
        st.download_button(
            "Download cleaned CSV",
            data=to_csv_bytes(cleaned),
            file_name="cleaned_data.csv",
            mime="text/csv",
        )


if __name__ == "__main__":
    main()
