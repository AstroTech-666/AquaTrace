from __future__ import annotations

from io import BytesIO
from typing import Iterable

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="AquaTrace | Wastewater Signals",
    page_icon="💧",
    layout="wide",
)

# PHESD-inspired, flexible field mapping. These are aliases, not claims that
# every PHESD release uses the same exact headers.
ALIASES = {
    "date": ["date", "sample_date", "sampling_date", "collection_date", "sampled_on"],
    "location": ["location", "site", "site_name", "sampling_site", "plant", "facility"],
    "city": ["city", "municipality", "community"],
    "target": ["target", "pathogen", "analyte", "organism", "parameter", "virus"],
    "value": ["value", "concentration", "result", "measurement", "copies_per_litre",
              "copies_l", "gene_copies_l", "quantity"],
    "unit": ["unit", "units", "measurement_unit"],
}

def clean_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [
        str(c).strip().lower().replace(" ", "_").replace("-", "_")
        for c in df.columns
    ]
    rename = {}
    for canonical, names in ALIASES.items():
        for name in names:
            if name in df.columns:
                rename[name] = canonical
                break
    return df.rename(columns=rename)

def normalize(df: pd.DataFrame) -> pd.DataFrame:
    df = clean_columns(df)
    if "date" not in df.columns:
        raise ValueError("A date column is required (for example: date or sample_date).")
    if "value" not in df.columns:
        raise ValueError(
            "A measurement column is required (for example: value, concentration, or result)."
        )

    if "location" not in df.columns:
        if "city" in df.columns:
            df["location"] = df["city"]
        else:
            df["location"] = "Unspecified location"
    if "target" not in df.columns:
        df["target"] = "Unspecified target"
    if "unit" not in df.columns:
        df["unit"] = ""

    df["date"] = pd.to_datetime(df["date"], errors="coerce", utc=True).dt.tz_convert(None)
    df["value"] = pd.to_numeric(
        df["value"].astype(str).str.replace(",", "", regex=False), errors="coerce"
    )
    df = df.dropna(subset=["date", "value"]).copy()
    df["location"] = df["location"].fillna("Unspecified location").astype(str)
    df["target"] = df["target"].fillna("Unspecified target").astype(str)
    df["unit"] = df["unit"].fillna("").astype(str)
    return df.sort_values("date")

def read_csv(upload) -> pd.DataFrame:
    return pd.read_csv(upload)

st.title("AquaTrace")
st.caption("An open, PHESD-inspired viewer for aggregated wastewater surveillance data.")
st.info(
    "Research prototype: wastewater measurements are environmental signals, not "
    "individual diagnoses. This dashboard does not predict infections or provide "
    "medical advice. Results depend on the source, sampling method, and reporting unit."
)

with st.sidebar:
    st.header("Data source")
    st.write("Upload an aggregated CSV dataset to explore it.")
    uploaded = st.file_uploader("Upload CSV", type=["csv"])
    st.divider()
    st.markdown("**Expected fields**")
    st.code("date, value, location, target, unit", language="text")
    st.caption(
        "The app also recognizes common alternatives such as sample_date, "
        "concentration, site, pathogen, and measurement_unit."
    )

if uploaded is None:
    st.subheader("Get started")
    st.write(
        "Upload a public, aggregated wastewater dataset in CSV format. "
        "AquaTrace will standardize common column names, let you filter the records, "
        "plot measurements over time, and download the filtered data."
    )
    st.markdown("### CSV example format")
    example = pd.DataFrame({
        "date": ["2025-01-01", "2025-01-08", "2025-01-15"],
        "location": ["Example site A", "Example site A", "Example site A"],
        "target": ["SARS-CoV-2", "SARS-CoV-2", "SARS-CoV-2"],
        "value": [1200, 1850, 1430],
        "unit": ["copies/L", "copies/L", "copies/L"],
    })
    st.dataframe(example, use_container_width=True, hide_index=True)
    st.warning(
        "These rows are illustrative placeholders, not real surveillance observations. "
        "Do not present them as measured data."
    )
    st.stop()

try:
    raw = read_csv(uploaded)
    data = normalize(raw)
except Exception as exc:
    st.error(f"Could not read this dataset: {exc}")
    st.stop()

if data.empty:
    st.error("No usable rows found. Check that date and measurement columns contain valid values.")
    st.stop()

st.success(f"Loaded {len(data):,} valid records from {uploaded.name}.")

with st.sidebar:
    locations = sorted(data["location"].dropna().unique().tolist())
    targets = sorted(data["target"].dropna().unique().tolist())
    chosen_locations = st.multiselect("Locations", locations, default=locations)
    chosen_targets = st.multiselect("Targets", targets, default=targets)
    min_date = data["date"].min().date()
    max_date = data["date"].max().date()
    date_range = st.date_input("Date range", value=(min_date, max_date),
                               min_value=min_date, max_value=max_date)

filtered = data[
    data["location"].isin(chosen_locations) & data["target"].isin(chosen_targets)
].copy()

if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
    start, end = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
    filtered = filtered[filtered["date"].between(start, end + pd.Timedelta(days=1) - pd.Timedelta(seconds=1))]

if filtered.empty:
    st.warning("No records match the selected filters.")
    st.stop()

c1, c2, c3 = st.columns(3)
c1.metric("Records", f"{len(filtered):,}")
c2.metric("Locations", f"{filtered['location'].nunique():,}")
c3.metric("Targets", f"{filtered['target'].nunique():,}")

st.subheader("Measurements over time")
unit_values = [u for u in filtered["unit"].dropna().unique() if str(u).strip()]
unit_note = ", ".join(map(str, unit_values[:3])) if unit_values else "Units not supplied"
st.caption(f"Reported measurement units: {unit_note}. Values from different units should not be compared directly.")

fig = px.line(
    filtered.sort_values("date"),
    x="date",
    y="value",
    color="location",
    line_group="location",
    markers=True,
    hover_data=["target", "unit"],
    labels={"date": "Sample date", "value": "Reported measurement", "location": "Location"},
)
fig.update_layout(legend_title_text="Location", hovermode="x unified")
st.plotly_chart(fig, use_container_width=True)

st.subheader("Dataset")
st.dataframe(filtered, use_container_width=True, hide_index=True)

csv_bytes = filtered.to_csv(index=False).encode("utf-8")
st.download_button(
    "Download filtered data (CSV)",
    data=csv_bytes,
    file_name="aquatrace_filtered_surveillance_data.csv",
    mime="text/csv",
)

with st.expander("Data quality and interpretation"):
    st.markdown(
        """
        - Records without a valid date or numeric measurement are excluded.
        - The app preserves reported values and units; it does not normalize across
          laboratory methods or sampling protocols.
        - Missing locations or targets are labelled as unspecified.
        - A visible trend is not, by itself, evidence of an outbreak.
        - For scientific use, retain source citations, collection metadata, assay
          details, normalization method, and quality-control notes with the dataset.
        """
    )

st.markdown("---")
st.caption(
    "AquaTrace is an independent prototype inspired by open environmental "
    "surveillance data practices, including PHESD. It is not affiliated with "
    "or endorsed by the PHESD maintainers."
)
