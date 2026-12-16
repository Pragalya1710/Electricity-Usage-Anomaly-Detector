# Electricity Usage Anomaly Detector

A final-year-project starter implementation using Python, Streamlit, Pandas, Matplotlib, and the Isolation Forest machine-learning algorithm.

## 🚀 Live Demo

Click below to access the deployed application:

[Open Electricity Usage Anomaly Detector](https://electricity-usage-anomaly-detector-cprcm69aj5pg5dvrnql6wg.streamlit.app/)

## Features
- Upload a CSV containing electricity readings.
- Select the numeric electricity-usage column.
- Optionally select a date/time column.
- Detect unusual readings with Isolation Forest.
- Use timestamp and recent-usage features when sufficient timestamps are present.
- View summary metrics, a chart, flagged readings, and download the results CSV.

## 1. Requirements
- Python 3.9 or newer
- Internet connection for the first package installation

## 2. Install and run (Windows)
Open Command Prompt in this folder and run:

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## 3. Install and run (macOS/Linux)
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Streamlit will open the dashboard in your browser. If it does not, open the local address printed in the terminal (usually http://localhost:8501).

## 4. CSV format
Your CSV must have at least 10 valid, non-negative numeric readings. Example:

```csv
timestamp,usage_kwh
2026-01-01 00:00:00,0.42
2026-01-01 01:00:00,0.39
2026-01-01 02:00:00,0.41
```

The included `sample_electricity_data.csv` is available to test the app. The app can work without a timestamp, but a timestamp makes time-pattern analysis possible.

## 5. Important notes for the report
- Isolation Forest is an unsupervised anomaly-detection algorithm.
- `contamination` is an estimate of the expected fraction of unusual observations. It should be tuned and justified.
- Anomaly detection depends on the dataset and feature choices. A flagged point is not proof of a fault or theft.
- The sample data is synthetic and intended only to test the application. For project evaluation, use a real, documented dataset and cite its source.
- This version analyzes a batch of uploaded readings. It is not a live smart-meter/IoT system.

## Suggested project extensions
1. Add login and user-specific meter profiles.
2. Add daily/weekly/monthly aggregation and reports.
3. Add email notifications for confirmed alerts.
4. Connect a smart meter or IoT device for streaming data.
5. Evaluate the model on labeled data using precision, recall, F1-score, and a confusion matrix.
