"""Excel analytics dashboard: upload a workbook, filter it, chart it."""
from io import BytesIO

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Excel Analytics Dashboard", page_icon="📊", layout="wide")


@st.cache_data(max_entries=5)
def load_workbook(data: bytes) -> dict:
    """Read every sheet of an .xlsx file into a dictionary of tables."""
    return pd.read_excel(BytesIO(data), sheet_name=None)


def sample_data() -> pd.DataFrame:
    """Demo rows shown until a file is uploaded."""
    return pd.DataFrame({
        "Date": pd.date_range("2026-01-01", periods=12, freq="MS"),
        "Region": ["North", "South", "East", "West"] * 3,
        "Product": ["Pens", "Paper", "Folders"] * 4,
        "Units": [120, 95, 140, 80, 160, 130, 110, 150, 170, 125, 190, 210],
        "Revenue": [2400, 1900, 2800, 1600, 3200, 2600, 2200, 3000, 3400, 2500, 3800, 4200],
    })


st.title("Excel analytics dashboard")

# 1. Load data
uploaded = st.sidebar.file_uploader("Upload an Excel file (.xlsx)", type="xlsx")
if uploaded:
    try:
        sheets = load_workbook(uploaded.getvalue())
    except Exception as error:
        st.error(f"Could not read this file. Save it again as .xlsx and retry. Details: {error}")
        st.stop()
    sheet = st.sidebar.selectbox("Sheet", list(sheets))
    df = sheets[sheet]
    source = f"{uploaded.name}-{sheet}"
else:
    st.info("Showing sample data. Upload your own file from the sidebar.")
    df = sample_data()
    source = "sample"

df = df.dropna(how="all").dropna(axis=1, how="all")
df.columns = df.columns.astype(str)
if df.empty:
    st.warning("This sheet has no data. Choose another sheet or file.")
    st.stop()

numbers = df.select_dtypes("number").columns.tolist()
dates = df.select_dtypes("datetime").columns.tolist()
categories = [c for c in df.columns if c not in numbers + dates]

# 2. Filters
st.sidebar.subheader("Filters")
for column in categories:
    values = df[column].dropna().astype(str)
    if values.nunique() <= 50:
        chosen = st.sidebar.multiselect(column, sorted(values.unique()), key=f"{source}-{column}")
        if chosen:
            df = df[df[column].astype(str).isin(chosen)]

if df.empty:
    st.warning("No rows match these filters. Remove a filter to see data.")
    st.stop()

# 3. Summary
left, right = st.columns(2)
left.metric("Rows", f"{len(df):,}")
right.metric("Columns", len(df.columns))

if numbers:
    value = st.selectbox("Number to analyze", numbers)
    total, average, highest = st.columns(3)
    total.metric("Total", f"{df[value].sum():,.2f}")
    average.metric("Average", f"{df[value].mean():,.2f}")
    highest.metric("Highest", f"{df[value].max():,.2f}")

    # 4. Charts
    if categories:
        group = st.selectbox("Group by", categories)
        method = st.radio("Calculation", ["Sum", "Average", "Count"], horizontal=True)
        how = {"Sum": "sum", "Average": "mean", "Count": "count"}[method]
        summary = df.groupby(df[group].astype(str))[value].agg(how)
        summary = summary.rename_axis("Group").reset_index(name="Result")
        st.subheader(f"{method} of {value} by {group}")
        st.bar_chart(summary, x="Group", y="Result", x_label=group, y_label=method)

    if dates:
        date = st.selectbox("Date column", dates)
        trend = df.dropna(subset=[date]).groupby(date)[value].sum()
        trend = trend.rename_axis("Date").reset_index(name="Total")
        st.subheader(f"{value} over time")
        st.line_chart(trend, x="Date", y="Total", x_label=date, y_label=value)
else:
    st.info("No numeric columns found, so only the table is shown.")

# 5. Data and download
st.subheader("Data")
st.dataframe(df, hide_index=True)
st.download_button(
    "Download filtered data (CSV)",
    df.to_csv(index=False).encode("utf-8-sig"),
    file_name="filtered_data.csv",
    mime="text/csv",
)
