from __future__ import annotations

from io import BytesIO
import pandas as pd
import plotly.express as px
import streamlit as st

PHESD_CSV_URL = (
    "https://raw.githubusercontent.com/Delatolla-lab/PHESD/"
    "main/Wastewater/Ottawa/Data/wastewater_virus.csv"
)
PHESD_REPO_URL = "https://github.com/Delatolla-lab/PHESD"
PHESD_RELEASE_URL = "https://github.com/Delatolla-lab/PHESD/releases"

st.set_page_config(
    page_title="AquaTrace | PHESD Explorer",
    page_icon="💧",
    layout="wide",
)

@st.cache_data(ttl=3600, show_spinner="Fetching the latest available PHESD CSV...")
def load_phesd_data() -> pd.DataFrame:
    """Load the public Ottawa wastewater dataset directly from PHESD."""
    df = pd.read_csv(PHESD_CSV_URL)
    df.columns = [str(c).strip() for c in df.columns]
    if "sampleDate" not in df.columns:
        raise ValueError("The PHESD file did not contain the expected sampleDate field.")
    df["sampleDate"] = pd.to_datetime(df["sampleDate"], errors="coerce")
    df = df.dropna(subset=["sampleDate"]).copy()
    return df.sort_values("sampleDate")

def numeric_measure_columns(df: pd.DataFrame) -> list[str]:
    """Select numeric measurement fields, excluding IDs, dates and flags."""
    candidates = []
    excluded_tokens = ("id", "date", "test", "detect", "qualityflag")
    for col in df.columns:
        low = col.lower()
        if any(token in low for token in excluded_tokens):
            continue
        values = pd.to_numeric(df[col], errors="coerce")
        if values.notna().sum() > 0:
            # Avoid columns that are effectively identifiers.
            if values.nunique(dropna=True) > 1:
                candidates.append(col)
    return candidates

def friendly_name(column: str) -> str:
    names = {
        "covN1_nPMMoV_meanNr": "SARS-CoV-2 N1 normalized measurement",
        "covN1_nPMMoV_sdNr": "SARS-CoV-2 N1 normalized measurement (SD)",
        "covN2_nPMMoV_meanNr": "SARS-CoV-2 N2 normalized measurement",
        "covN2_nPMMoV_sdNr": "SARS-CoV-2 N2 normalized measurement (SD)",
        "InfA_copies_per_pep_copies_avg": "Influenza A measurement",
        "InfB_copies_per_pep_copies_avg": "Influenza B measurement",
        "RSV_copies_per_pep_copies_avg": "RSV measurement",
        "MPOX_copies_per_pep_copies_avg": "Mpox measurement",
        "fractionB117": "Alpha variant fraction",
        "fraction_delta": "Delta variant fraction",
        "fractionC2811T": "Variant fraction (C2811T)",
    }
    return names.get(column, column.replace("_", " "))

st.title("AquaTrace")
st.subheader("Wastewater Surveillance Explorer")
st.caption(
    "A PHESD-connected research prototype for exploring publicly shared, "
    "aggregated wastewater measurements."
)

st.info(
    "Wastewater measurements are environmental surveillance signals, not individual "
    "diagnoses. This dashboard does not predict infections, identify individuals, "
    "or provide medical advice. Interpret measurements in the context of their "
    "laboratory method, units, sampling design, and reporting metadata."
)

with st.sidebar:
    st.header("Data source")
    st.markdown(
        f"[PHESD GitHub repository]({PHESD_REPO_URL})  \n"
        f"[PHESD releases and dataset citation]({PHESD_RELEASE_URL})"
    )
    st.caption("Source file: Wastewater/Ottawa/Data/wastewater_virus.csv")
    st.divider()
    st.write("Optional: upload another CSV with a compatible structure.")
    uploaded = st.file_uploader("Use another CSV instead", type=["csv"])
    if st.button("Refresh PHESD data"):
        st.cache_data.clear()
        st.rerun()

if uploaded is not None:
    try:
        df = pd.read_csv(uploaded)
        source_label = f"Uploaded file: {uploaded.name}"
    except Exception as exc:
        st.error(f"Could not read the uploaded CSV: {exc}")
        st.stop()
else:
    try:
        df = load_phesd_data()
        source_label = "Live source: PHESD public GitHub CSV"
    except Exception as exc:
        st.error(
            "AquaTrace could not retrieve the PHESD dataset. This can happen if "
            "GitHub is temporarily unavailable or the source file changes."
        )
        st.code(str(exc))
        st.markdown(f"[Open the PHESD repository]({PHESD_REPO_URL})")
        st.stop()

required = {"sampleDate"}
missing = required - set(df.columns)
if missing:
    st.error("This CSV is missing the required sample date field: " + ", ".join(sorted(missing)))
    st.stop()

df["sampleDate"] = pd.to_datetime(df["sampleDate"], errors="coerce")
df = df.dropna(subset=["sampleDate"]).copy()
if df.empty:
    st.warning("The dataset contains no rows with valid sample dates.")
    st.stop()

if "siteName" not in df.columns:
    df["siteName"] = "Unspecified site"

measure_columns = numeric_measure_columns(df)
if not measure_columns:
    st.error("No numeric measurement columns were found in this dataset.")
    st.stop()

st.success(f"{source_label} · {len(df):,} dated records loaded.")

with st.sidebar:
    st.header("Explore the data")
    sites = sorted(df["siteName"].dropna().astype(str).unique().tolist())
    selected_sites = st.multiselect("Sampling site", sites, default=sites)
    selected_measure = st.selectbox(
        "Measurement",
        measure_columns,
        format_func=friendly_name,
        index=measure_columns.index("covN1_nPMMoV_meanNr")
        if "covN1_nPMMoV_meanNr" in measure_columns else 0,
    )
    date_min = df["sampleDate"].min().date()
    date_max = df["sampleDate"].max().date()
    selected_dates = st.date_input(
        "Sampling date range",
        value=(date_min, date_max),
        min_value=date_min,
        max_value=date_max,
    )

filtered = df[df["siteName"].fillna("Unspecified site").astype(str).isin(selected_sites)].copy()
if isinstance(selected_dates, (tuple, list)) and len(selected_dates) == 2:
    start = pd.Timestamp(selected_dates[0])
    end = pd.Timestamp(selected_dates[1]) + pd.Timedelta(days=1) - pd.Timedelta(microseconds=1)
    filtered = filtered[filtered["sampleDate"].between(start, end)]

filtered[selected_measure] = pd.to_numeric(filtered[selected_measure], errors="coerce")
filtered = filtered.dropna(subset=[selected_measure])

if filtered.empty:
    st.warning("No measurements match the selected site and date filters.")
    st.stop()

values = filtered[selected_measure]
a, b, c, d = st.columns(4)
a.metric("Records shown", f"{len(filtered):,}")
b.metric("Sampling sites", f"{filtered['siteName'].nunique():,}")
c.metric("First sample", filtered["sampleDate"].min().strftime("%d %b %Y"))
d.metric("Latest sample", filtered["sampleDate"].max().strftime("%d %b %Y"))

st.markdown("### Measurement trend")
st.caption(
    f"Selected field: `{selected_measure}`. Values are displayed as reported in "
    "the source dataset; this app does not convert units or normalize methods."
)

plot_df = filtered.sort_values("sampleDate")
fig = px.line(
    plot_df,
    x="sampleDate",
    y=selected_measure,
    color="siteName",
    markers=True,
    hover_data=[c for c in ["sampleID", "reportDate", "qualityFlag"] if c in plot_df.columns],
    labels={
        "sampleDate": "Sample date",
        selected_measure: friendly_name(selected_measure),
        "siteName": "Sampling site",
    },
)
fig.update_layout(hovermode="x unified", legend_title_text="Sampling site")
st.plotly_chart(fig, use_container_width=True)

st.markdown("### Measurement summary")
summary = pd.DataFrame({
    "Statistic": ["Minimum", "Median", "Mean", "Maximum"],
    "Value": [
        values.min(),
        values.median(),
        values.mean(),
        values.max(),
    ],
})
st.dataframe(summary, use_container_width=True, hide_index=True)

st.markdown("### Source records")
display_columns = [
    c for c in [
        "sampleDate", "sampleID", "siteID", "siteName", "reportDate",
        selected_measure, "qualityFlag"
    ] if c in filtered.columns
]
st.dataframe(
    filtered[display_columns].sort_values("sampleDate", ascending=False),
    use_container_width=True,
    hide_index=True,
)

csv_data = filtered.to_csv(index=False).encode("utf-8")
st.download_button(
    "Download filtered records",
    data=csv_data,
    file_name="aquatrace_phesd_filtered.csv",
    mime="text/csv",
)

with st.expander("About the dataset and interpretation"):
    st.markdown(
        """
        **Source:** Delatolla Lab, Public Health Environmental Surveillance Database (PHESD).

        **Geographic coverage:** The linked dataset is the Ottawa, Canada wastewater
        dataset in the PHESD repository. It is not a global surveillance feed.

        **Refresh behavior:** AquaTrace caches the remote CSV for up to one hour.
        Use **Refresh PHESD data** in the sidebar to clear the cache and request it again.

        **Scientific limitations:**
        - A wastewater measurement is not a count of infected people.
        - Sampling frequency, laboratory assays, normalization, and reporting can affect values.
        - Different targets and measurement fields should not be compared as if they share units.
        - Missing or changed source fields may affect the dashboard.
        - Trends alone do not establish an outbreak or predict individual risk.
        """
    )

st.markdown("---")
st.caption(
    "AquaTrace is an independent visualization tool. It is not affiliated with "
    "or endorsed by the Delatolla Lab or PHESD maintainers. Please cite PHESD "
    "and follow its dataset terms when reusing the data."
)
