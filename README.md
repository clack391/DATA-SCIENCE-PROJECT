# Energy Analysis Project

US Weather + Energy Analysis Pipeline.

## Setup

1. Create virtual environment:
```bash
# Create a new virtual environment
python -m venv energy_analysis_env

# Activate it on Linux/Mac
source energy_analysis_env/bin/activate

# Your prompt should now show (energy_analysis_env)
```

2. Install dependencies:
```bash
# Make sure you're in the virtual environment (should see (energy_analysis_env) in prompt)
pip install -r requirements.txt
```

## Usage

1. Run data pipeline:
```bash
python -m src.pipeline

```

2. Launch dashboard:
```bash
streamlit run dashboards/app.py
```

## Project Structure

```
project1-energy-analysis/
├── .env                      # NOAA token, EIA key
├── requirements.txt          # (optional) pinned deps for this subfolder
├── pyproject.toml
│
├── config/
│   └── config.yaml             # City list, fetch_days
│
├── dashboards/                                   
│   └── app.py        # Main Streamlit dashboard with 4 visualizations
│
├── data/
│   ├── raw/                    # Raw CSVs produced by the pipeline
│   │   ├── new_york_weather.csv
│   │   ├── new_york_energy.csv
│   │   ├── chicago_weather.csv
│   │   ├── chicago_energy.csv
│   │   └── … (one pair per city)
│   │
│   ├── processed/              # Cleaned & merged city‐level CSVs
│   │   ├── new_york.csv        # columns: date, TMAX, TMIN, demand
│   │   ├── chicago.csv
│   │   └── … (one per city)
│   │
│   └── quality_report.json     # JSON output of data_quality_report.generate_report()
│
├── notebooks/
│   └── exploration.ipynb       # EDA & prototyping notebook
│
├── src/                        # Core modules for pipeline & analysis
│   ├── data_fetcher.py         # NOAA + EIA API fetch functions
│   ├── data_processor.py       # clean_weather, clean_energy, merge_weather_energy
│   ├── data_quality_report.py  # missing/outlier/freshness checks + report
│   ├── analysis.py             # any extra stats routines (e.g. correlation)
│   └── pipeline.py             # orchestration: fetch → save raw → process → report
│
├── tests/                      # Pytest suite            
│   ├── test_pipeline.py        # tests for load_config, clean/merge logic
│   ├── test_data_fetcher.py    # monkeypatched API fetch tests
│   ├── test_data_processor.py  # clean_energy, clean_weather tests
│   └── test_data_quality.py    # generate_report on fake CSVs
│
└── video_link.md               # link to Loom demo
```
