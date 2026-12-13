# AquaTrace — PHESD-connected Streamlit dashboard

AquaTrace automatically loads the public Ottawa wastewater surveillance CSV from
the Delatolla Lab's PHESD GitHub repository. It provides filters, interactive
time-series charts, summary statistics, record inspection, and CSV export.

## Run locally

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

## Deploy / update on Streamlit Community Cloud

1. Replace the existing `app.py` and `requirements.txt` in your AquaTrace GitHub repo
   with these versions.
2. Commit and push the changes.
3. Streamlit Community Cloud should redeploy automatically.
4. Main file path: `app.py`.

## Data source

The app reads this public CSV directly at runtime:

https://raw.githubusercontent.com/Delatolla-lab/PHESD/main/Wastewater/Ottawa/Data/wastewater_virus.csv

Repository: https://github.com/Delatolla-lab/PHESD

The CSV is cached for one hour. The sidebar button clears the cache and reloads it.
A CSV upload is also available as an alternative data source.

## Scope and limitations

This is a visualization layer over one public PHESD dataset, not a full PHES-ODM
implementation and not a clinical or outbreak prediction system. The linked
dataset covers Ottawa, Canada. Values are shown as reported; this app does not
standardize across laboratory methods or units. Review the source metadata and
cite PHESD when reusing the data.
