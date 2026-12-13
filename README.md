# AquaTrace — Streamlit wastewater data viewer

A small Streamlit application inspired by open environmental surveillance data
projects such as PHESD. It accepts aggregated wastewater surveillance CSV files,
standardizes common column names, filters records, plots measurements over time,
and exports filtered data.

## Run locally

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

## Deploy to Streamlit Community Cloud

1. Push `app.py`, `requirements.txt`, and this README to a GitHub repository.
2. Visit https://share.streamlit.io/
3. Choose the repository and branch.
4. Set the main file path to `app.py`.
5. Deploy.

## CSV format

Required:
- `date` (or a recognized alias such as `sample_date`)
- `value` (or a recognized alias such as `concentration` or `result`)

Recommended:
- `location`
- `target`
- `unit`

The app recognizes several common alternative column names. It does not claim
to implement the complete PHES-ODM specification or automatically ingest every
PHESD file. Inspect and map source columns before using a dataset.

## Important limitations

- This is a data viewer, not a pathogen detector or outbreak prediction model.
- It does not normalize different laboratory assays or measurement units.
- Example rows shown before upload are illustrative only, not real observations.
- Use only public, aggregated environmental surveillance data. Do not upload
  personal or patient-level information.
- Cite the dataset and preserve its license and attribution requirements.
