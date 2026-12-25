import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

import smtplib

from email.message import EmailMessage
from io import BytesIO
from datetime import datetime

from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)

from database import (
    create_database,
    register_user,
    login_user,
    get_all_users,
    save_anomaly_history,
    get_anomaly_history,
    get_anomaly_details,
    log_activity,
    get_activity_logs,
    register_admin,
    get_admin_emails,
    save_admin_email,
    get_admin_email,
    valid_email
)


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Electricity Usage Anomaly Detector",
    page_icon="⚡",
    layout="wide"
)
# Load custom application styling
from pathlib import Path

def load_custom_css():
    css_path = Path(__file__).parent / "style.css"

    if css_path.exists():
        with open(css_path, "r", encoding="utf-8") as file:
            st.markdown(
                f"<style>{file.read()}</style>",
                unsafe_allow_html=True
            )

load_custom_css()

create_database()

# ==========================================
# SESSION MANAGEMENT
# ==========================================

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "username" not in st.session_state:
    st.session_state.username = ""

if "role" not in st.session_state:
    st.session_state.role = "user"


# ==========================================
# EMAIL ALERT FUNCTION
# ==========================================

def send_anomaly_email(anomaly_count, total_readings):

    sender = st.secrets["email"]["sender"]

    password = st.secrets["email"]["password"]

    admin_emails = get_admin_emails()
    if not admin_emails:
        raise ValueError("No admin alert email addresses are configured.")

    message = EmailMessage()

    message["Subject"] = "Electricity Usage Anomaly Alert"

    message["From"] = sender

    message["To"] = sender

    message.set_content(f"""
Hello Administrator,

Unusual electricity consumption has been detected.

Total Readings: {total_readings}

Anomalies Detected: {anomaly_count}

Please log in to the Electricity Usage Anomaly Detector
and review the detected readings.

Regards,
Electricity Usage Anomaly Detector
""")

    with smtplib.SMTP_SSL(
        "smtp.gmail.com",
        465
    ) as smtp:

        smtp.login(sender, password)

        smtp.send_message(message, from_addr=sender, to_addrs=admin_emails)


# ==========================================
# PDF REPORT GENERATION
# ==========================================

def generate_pdf_report(result):

    buffer = BytesIO()

    pdf = SimpleDocTemplate(
        buffer,
        pagesize=A4
    )

    styles = getSampleStyleSheet()

    content = []

    content.append(
        Paragraph(
            "Electricity Usage Anomaly Detector",
            styles["Title"]
        )
    )

    content.append(Spacer(1, 20))

    content.append(
        Paragraph(
            "Electricity Consumption Report",
            styles["Heading2"]
        )
    )

    content.append(Spacer(1, 15))

    total_readings = len(result)

    anomaly_count = (
        result["Status"] == "Anomaly"
    ).sum()

    normal_count = (
        result["Status"] == "Normal"
    ).sum()

    total_usage = result["_usage"].sum()

    average_usage = result["_usage"].mean()

    statistics = [
        ["Metric", "Value"],
        ["Total Readings", str(total_readings)],
        ["Normal Readings", str(normal_count)],
        ["Anomalies Detected", str(anomaly_count)],
        ["Total Consumption", f"{total_usage:.2f}"],
        ["Average Consumption", f"{average_usage:.2f}"]
    ]

    table = Table(statistics)

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.darkblue),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 1, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 8)
    ]))

    content.append(table)

    content.append(Spacer(1, 25))

    content.append(
        Paragraph(
            "Detected Anomaly Records",
            styles["Heading2"]
        )
    )

    anomaly_data = result[
        result["Status"] == "Anomaly"
    ].head(25)

    table_data = [
        ["Record", "Usage", "Status"]
    ]

    for _, row in anomaly_data.iterrows():

        table_data.append([
            str(row["_source_row"]),
            f"{row['_usage']:.2f}",
            row["Status"]
        ])

    anomaly_table = Table(
        table_data,
        repeatRows=1
    )

    anomaly_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.darkred),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 1, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 7)
    ]))

    content.append(anomaly_table)

    content.append(Spacer(1, 15))

    content.append(
        Paragraph(
            "Anomalies represent unusual consumption patterns "
            "identified by the model. They are not confirmed faults.",
            styles["Normal"]
        )
    )

    pdf.build(content)

    buffer.seek(0)

    return buffer.getvalue()


# ==========================================
# LOGIN AND REGISTRATION
# ==========================================

if not st.session_state.logged_in:

    st.title("⚡ Electricity Usage Anomaly Detector")

    login_tab, register_tab, admin_login_tab, admin_register_tab = st.tabs([
        "Login",
        "Create Account",
        "Admin Login",
        "Admin Registration"
    ])

    # LOGIN

    with login_tab:

        st.subheader("User Login")

        username = st.text_input(
            "Username",
            key="login_user"
        )

        password = st.text_input(
            "Password",
            type="password",
            key="login_pass"
        )

        if st.button("Login"):

            valid, role = login_user(
                username,
                password
            )

            if valid and role == "user":

                st.session_state.logged_in = True

                st.session_state.username = username.strip()

                st.session_state.role = role

                log_activity(
                    username,
                    "Login",
                    "User logged into the system"
                )

                st.success("Login successful!")

                st.rerun()

            else:

                st.error("Invalid username or password.")

    # REGISTRATION

    with register_tab:

        st.subheader("Create New Account")

        new_username = st.text_input(
            "Choose Username",
            key="new_user"
        )

        new_password = st.text_input(
            "Choose Password",
            type="password",
            key="new_pass"
        )

        confirm_password = st.text_input(
            "Confirm Password",
            type="password",
            key="confirm_pass"
        )

        if st.button("Register"):

            if len(new_username.strip()) < 3:

                st.error("Username must have at least 3 characters.")

            elif len(new_password) < 8:

                st.error("Password must have at least 8 characters.")

            elif new_password != confirm_password:

                st.error("Passwords do not match.")

            elif register_user(
                new_username,
                new_password
            ):

                log_activity(
                    new_username.strip(),
                    "Registration",
                    "New account created"
                )

                st.success(
                    "Registration successful! Please log in."
                )

            else:

                st.error("Username already exists.")


    with admin_login_tab:
        st.subheader("Admin Login")
        admin_email = st.text_input("Admin email or existing username", key="admin_login_email")
        admin_password = st.text_input("Password", type="password", key="admin_login_password")
        if st.button("Login as Admin"):
            identity = admin_email.strip().lower()
            valid, role = login_user(identity, admin_password)
            if not valid and admin_email.strip() != identity:
                identity = admin_email.strip()
                valid, role = login_user(identity, admin_password)
            if valid and role == "admin":
                st.session_state.logged_in = True
                st.session_state.username = identity
                st.session_state.role = "admin"
                log_activity(identity, "Login", "Admin logged in")
                st.rerun()
            else:
                st.error("Invalid admin credentials.")

    with admin_register_tab:
        st.subheader("Register as Admin")
        st.caption("An administrator registration code is required.")
        email = st.text_input("Admin email address", key="admin_register_email")
        password = st.text_input("Choose password", type="password", key="admin_register_password")
        confirm = st.text_input("Confirm password", type="password", key="admin_register_confirm")
        code = st.text_input("Admin registration code", type="password", key="admin_register_code")
        if st.button("Register Admin"):
            import secrets
            expected = st.secrets.get("admin_registration", {}).get("code", "")
            if not expected:
                st.error("Admin registration is not configured.")
            elif not secrets.compare_digest(code.encode(), str(expected).encode()):
                st.error("Invalid admin registration code.")
            elif not valid_email(email.strip()):
                st.error("Enter a valid email address.")
            elif len(password) < 8 or password != confirm:
                st.error("Use matching passwords of at least 8 characters.")
            elif register_admin(email, password):
                log_activity(email.strip().lower(), "Registration", "Admin account created")
                st.success("Admin registered. Use Admin Login to sign in.")
            else:
                st.error("This email is already registered. Use a different email.")

    st.stop()


# ==========================================
# SIDEBAR
# ==========================================

st.sidebar.success(
    f"Welcome, {st.session_state.username}"
)

st.sidebar.write(
    f"Account Type: {st.session_state.role.title()}"
)


if st.sidebar.button("Logout"):

    current_username = st.session_state.username

    log_activity(
        current_username,
        "Logout",
        "User logged out of the system"
    )

    st.session_state.logged_in = False

    st.session_state.username = ""

    st.session_state.role = "user"

    st.rerun()


# ==========================================
# ADMIN DASHBOARD
# ==========================================

if st.session_state.role == "admin":

    st.title("🛡️ Admin Dashboard")

    st.subheader("Admin Alert Email Settings")
    current_email = get_admin_email(st.session_state.username)
    alert_email = st.text_input("Your alert email address", value=current_email, key="admin_alert_email")
    if st.button("Save Alert Email"):
        if save_admin_email(st.session_state.username, alert_email):
            st.success("Alert email saved.")
        else:
            st.error("Enter a valid email address.")
    st.caption("Anomaly alerts are sent to all configured admin email addresses.")
    st.divider()

    st.subheader("System Overview")

    users = get_all_users()

    total_users = len(users)

    admin_count = (
        users["role"] == "admin"
    ).sum() if not users.empty else 0

    col1, col2 = st.columns(2)

    col1.metric(
        "Total Registered Users",
        total_users
    )

    col2.metric(
        "Administrator Accounts",
        admin_count
    )

    st.divider()

    st.subheader("👥 Registered Users")

    st.dataframe(
        users,
        use_container_width=True,
        hide_index=True
    )

    # ACTIVITY MONITOR

    st.divider()

    st.subheader("📋 User Activity Monitor")

    activity_logs = get_activity_logs()

    if not activity_logs.empty:

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Total Activities",
            len(activity_logs)
        )

        col2.metric(
            "Users Recorded",
            activity_logs["username"].nunique()
        )

        col3.metric(
            "Login Activities",
            (
                activity_logs["action"] == "Login"
            ).sum()
        )

        st.dataframe(
            activity_logs,
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "Download Activity Logs",
            activity_logs.to_csv(index=False),
            file_name="user_activity_logs.csv",
            mime="text/csv"
        )

    else:

        st.info("No activities recorded yet.")

    st.divider()


# ==========================================
# MAIN PROJECT DASHBOARD
# ==========================================

st.title("⚡ Electricity Usage Anomaly Detector")

st.caption(
    "Upload electricity readings, detect unusual consumption, "
    "review alerts and download reports."
)


# ==========================================
# DETECTION SETTINGS
# ==========================================

with st.sidebar:

    st.header("Detection Settings")

    contamination = st.slider(
        "Expected percentage of anomalies",
        min_value=0.01,
        max_value=0.20,
        value=0.05,
        step=0.01
    )

    use_context = st.checkbox(
        "Use time and recent-usage patterns",
        value=True
    )

    st.info(
        "Use at least 30 readings for more meaningful results. "
        "Anomalies indicate unusual patterns, not confirmed faults."
    )


# ==========================================
# LOAD DATA
# ==========================================

@st.cache_data
def load_sample():

    return pd.read_csv("sample_electricity_data.csv")


uploaded = st.file_uploader(
    "Upload your electricity CSV file",
    type=["csv"]
)

if uploaded is not None:

    try:

        raw = pd.read_csv(uploaded)

    except Exception as exc:

        st.error(f"Could not read CSV: {exc}")

        st.stop()

else:

    try:

        raw = load_sample()

        st.info(
            "Showing the included sample dataset. "
            "Upload your own CSV to analyse your readings."
        )

    except Exception:

        st.warning("Upload a CSV file to begin.")

        st.stop()


if raw.empty:

    st.error("The dataset is empty.")

    st.stop()


# ==========================================
# DATA PREVIEW
# ==========================================

st.subheader("1. Preview Data")

st.dataframe(
    raw.head(20),
    use_container_width=True
)


# ==========================================
# SELECT COLUMNS
# ==========================================

numeric_columns = raw.select_dtypes(
    include=np.number
).columns.tolist()

if not numeric_columns:

    st.error("No numeric electricity usage column found.")

    st.stop()


default_usage = next(
    (
        column for column in numeric_columns
        if any(
            word in column.lower()
            for word in [
                "usage",
                "kwh",
                "power",
                "energy",
                "consumption"
            ]
        )
    ),
    numeric_columns[0]
)


usage_col = st.selectbox(
    "Select electricity usage column",
    numeric_columns,
    index=numeric_columns.index(default_usage)
)


possible_dates = [
    column for column in raw.columns
    if column != usage_col
    and any(
        word in column.lower()
        for word in ["date", "time", "timestamp"]
    )
]


date_options = ["(No timestamp)"] + [
    column for column in raw.columns
    if column != usage_col
]

date_default = (
    possible_dates[0]
    if possible_dates
    else "(No timestamp)"
)


date_col = st.selectbox(
    "Select timestamp column (optional)",
    date_options,
    index=date_options.index(date_default)
)


# ==========================================
# DATA CLEANING
# ==========================================

data = raw.copy()

data["_usage"] = pd.to_numeric(
    data[usage_col],
    errors="coerce"
)

data["_source_row"] = np.arange(
    1,
    len(data) + 1
)


if date_col != "(No timestamp)":

    data["_timestamp"] = pd.to_datetime(
        data[date_col],
        errors="coerce",
        dayfirst=True
    )

else:

    data["_timestamp"] = pd.NaT


valid = (
    data["_usage"].notna()
    & np.isfinite(data["_usage"])
    & (data["_usage"] >= 0)
)

data = data.loc[valid].copy()

data = data.reset_index(drop=True)


if len(data) < 10:

    st.error(
        "At least 10 valid non-negative readings are required."
    )

    st.stop()


# ==========================================
# FEATURE ENGINEERING
# ==========================================

features = pd.DataFrame({
    "usage": data["_usage"].astype(float)
})


has_timestamps = (
    data["_timestamp"].notna().sum()
    >= max(10, int(0.5 * len(data)))
)


if use_context and has_timestamps:

    parsed = data["_timestamp"]

    features["hour"] = (
        parsed.dt.hour.fillna(
            parsed.dt.hour.median()
        )
    )

    features["day_of_week"] = (
        parsed.dt.dayofweek.fillna(
            parsed.dt.dayofweek.median()
        )
    )

    features["month"] = (
        parsed.dt.month.fillna(
            parsed.dt.month.median()
        )
    )

    prior = data["_usage"].shift(1)

    rolling_median = prior.rolling(
        window=12,
        min_periods=3
    ).median()

    rolling_mad = (
        (prior - rolling_median)
        .abs()
        .rolling(
            window=12,
            min_periods=3
        )
        .median()
    )

    features["deviation_from_recent_median"] = (
        data["_usage"]
        - rolling_median.fillna(data["_usage"].median())
    ).abs()

    features["recent_variability"] = (
        rolling_mad.fillna(
            data["_usage"].std() or 0
        )
    )


features = features.replace(
    [np.inf, -np.inf],
    np.nan
)

features = features.fillna(
    features.median()
).fillna(0)


# ==========================================
# MACHINE LEARNING MODEL
# ==========================================

scaler = StandardScaler()

X = scaler.fit_transform(features)


model = IsolationForest(
    n_estimators=200,
    contamination=contamination,
    random_state=42
)

predictions = model.fit_predict(X)

scores = model.decision_function(X)


# ==========================================
# ANOMALY RESULTS
# ==========================================

result = data.copy()

result["Anomaly_Score"] = scores

result["Status"] = np.where(
    predictions == -1,
    "Anomaly",
    "Normal"
)

result["Usage_Column"] = usage_col


normal_count = int(
    (result["Status"] == "Normal").sum()
)

anomaly_count = int(
    (result["Status"] == "Anomaly").sum()
)

total = len(result)

anomaly_pct = anomaly_count / total * 100


# ==========================================
# DETECTION SUMMARY
# ==========================================

st.subheader("2. Detection Summary")

c1, c2, c3, c4 = st.columns(4)

c1.metric("Valid Readings", total)

c2.metric("Normal Readings", normal_count)

c3.metric("Anomalies Detected", anomaly_count)

c4.metric("Anomaly Rate", f"{anomaly_pct:.1f}%")


if anomaly_count > 0:

    st.warning(
        f"{anomaly_count} unusual reading(s) detected."
    )

else:

    st.success(
        "No unusual readings were detected."
    )


# ==========================================
# SAVE ANOMALY HISTORY
# ==========================================

st.divider()

st.subheader("🗂️ Save Detection History")

if st.button("Save Current Detection Results"):

    anomaly_records = result[
        result["Status"] == "Anomaly"
    ].copy()

    columns_to_save = [
        "_timestamp",
        "_source_row",
        "_usage",
        "Status",
        "Anomaly_Score"
    ]

    records = anomaly_records[
        columns_to_save
    ].to_dict(orient="records")

    save_anomaly_history(
        st.session_state.username,
        len(result),
        len(anomaly_records),
        records
    )

    log_activity(
        st.session_state.username,
        "Anomaly Detection",
        f"Saved {len(anomaly_records)} anomalous readings"
    )

    st.success("Detection history saved successfully!")


# ==========================================
# VIEW ANOMALY HISTORY
# ==========================================

st.divider()

st.subheader("📚 Previous Anomaly Detection History")

if st.session_state.role == "admin":

    history = get_anomaly_history()

else:

    history = get_anomaly_history(
        st.session_state.username
    )


if not history.empty:

    st.dataframe(
        history,
        use_container_width=True
    )

    selected_id = st.selectbox(
        "Select a detection record",
        history["id"].tolist()
    )

    if st.button("View Saved Anomalies"):

        details = get_anomaly_details(selected_id)

        if details:

            st.dataframe(
                pd.DataFrame(details),
                use_container_width=True
            )

        else:

            st.info("No anomalies were saved in this record.")

else:

    st.info("No previous detection history available.")


# ==========================================
# EMAIL ALERTS - ADMIN ONLY
# ==========================================

if (
    st.session_state.role == "admin"
    and anomaly_count > 0
):

    st.divider()

    st.subheader("📧 Email Notifications")

    if st.button("Send Anomaly Alert"):

        try:

            send_anomaly_email(
                anomaly_count,
                total
            )

            log_activity(
                st.session_state.username,
                "Email Alert",
                "Anomaly notification email sent"
            )

            st.success("Email alert sent successfully!")

        except Exception as exc:

            st.error(f"Email sending failed: {exc}")


# ==========================================
# ELECTRICITY USAGE GRAPH
# ==========================================

st.subheader("3. Electricity Usage Pattern")

plot_data = result.copy()

if has_timestamps:

    x_values = plot_data["_timestamp"]

else:

    x_values = plot_data["_source_row"]


fig, ax = plt.subplots(figsize=(12, 4))

normal = plot_data["Status"] == "Normal"

ax.plot(
    x_values,
    plot_data["_usage"],
    linewidth=1,
    alpha=0.65,
    label="Usage"
)

ax.scatter(
    np.asarray(x_values)[normal],
    plot_data.loc[normal, "_usage"],
    s=18,
    label="Normal"
)

ax.scatter(
    np.asarray(x_values)[~normal],
    plot_data.loc[~normal, "_usage"],
    s=45,
    marker="x",
    label="Anomaly"
)

ax.set_xlabel(
    "Time" if has_timestamps else "Reading Number"
)

ax.set_ylabel(
    f"Electricity Usage ({usage_col})"
)

ax.set_title(
    "Electricity Consumption with Detected Anomalies"
)

ax.grid(alpha=0.25)

ax.legend()

fig.autofmt_xdate()

st.pyplot(fig)

plt.close(fig)


# ==========================================
# DETECTED ANOMALY RECORDS
# ==========================================

st.subheader("4. Detected Anomaly Records")

anomalies = result[
    result["Status"] == "Anomaly"
].copy()
# ==========================================
# STAGE 10: ANOMALY EXPLANATION
# ==========================================

st.divider()

st.title("🔍 Anomaly Explanation and Recommendations")

if not anomalies.empty:

    median_usage = result["_usage"].median()
    mean_usage = result["_usage"].mean()
    std_usage = result["_usage"].std()

    explanations = []

    for _, row in anomalies.iterrows():

        usage = row["_usage"]

        reasons = []
        recommendations = []

        if usage > median_usage * 1.5:

            reasons.append(
                "Electricity consumption is significantly "
                "higher than the median reading."
            )

            recommendations.append(
                "Check appliances operating during this reading."
            )

        elif usage < median_usage * 0.5:

            reasons.append(
                "Electricity consumption is significantly "
                "lower than the median reading."
            )

            recommendations.append(
                "Check whether the meter or data recording "
                "process is working correctly."
            )

        else:

            reasons.append(
                "The machine learning model identified "
                "an unusual consumption pattern."
            )

            recommendations.append(
                "Compare this reading with nearby readings."
            )

        if std_usage and usage > mean_usage + 2 * std_usage:

            reasons.append(
                "Consumption is more than two standard "
                "deviations above the average."
            )

        explanations.append({
            "Record Number": row["_source_row"],
            "Electricity Usage": round(usage, 2),
            "Anomaly Score": round(
                row["Anomaly_Score"], 4
            ),
            "Possible Explanation": " ".join(reasons),
            "Recommendation": " ".join(recommendations)
        })

    explanation_df = pd.DataFrame(explanations)

    st.dataframe(
        explanation_df,
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "Download Anomaly Explanation CSV",
        explanation_df.to_csv(index=False),
        file_name="anomaly_explanations.csv",
        mime="text/csv"
    )

else:

    st.success(
        "No anomalies detected. No investigation "
        "recommendations are necessary."
    )

st.caption(
    "These explanations are rule-based suggestions, not "
    "confirmed causes of unusual electricity consumption."
)

if not anomalies.empty:

    st.dataframe(
        anomalies,
        use_container_width=True
    )

else:

    st.info("No anomaly records to display.")


# ==========================================
# ADVANCED ANALYTICS
# ==========================================

st.divider()

st.title("📈 Advanced Electricity Analytics")

selected_status = st.multiselect(
    "Select reading status",
    ["Normal", "Anomaly"],
    default=["Normal", "Anomaly"]
)

filtered_data = result[
    result["Status"].isin(selected_status)
].copy()


if not filtered_data.empty:

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total Readings",
        len(filtered_data)
    )

    col2.metric(
        "Average Consumption",
        f"{filtered_data['_usage'].mean():.2f}"
    )

    col3.metric(
        "Detected Anomalies",
        (
            filtered_data["Status"] == "Anomaly"
        ).sum()
    )

    st.subheader("Normal vs Anomalous Readings")

    st.bar_chart(
        filtered_data["Status"].value_counts()
    )

    st.subheader("Anomaly Score Analysis")

    st.bar_chart(
        filtered_data.groupby("Status")[
            "Anomaly_Score"
        ].mean()
    )

    st.subheader("Highest Electricity Consumption")

    highest_usage = filtered_data.sort_values(
        "_usage",
        ascending=False
    ).head(10)

    st.dataframe(
        highest_usage,
        use_container_width=True
    )

    if has_timestamps:

        st.subheader("Electricity Consumption Trend")

        time_data = filtered_data.dropna(
            subset=["_timestamp"]
        ).sort_values("_timestamp")

        if not time_data.empty:

            chart_data = time_data.set_index(
                "_timestamp"
            )["_usage"]

            st.line_chart(chart_data)


# ==========================================
# ALL ANALYZED READINGS
# ==========================================

st.subheader("5. All Analyzed Readings")

clean_result = result.drop(
    columns=["_usage", "_timestamp"],
    errors="ignore"
).copy()

clean_result = clean_result.rename(
    columns={
        "_source_row": "Source_Row"
    }
)

st.dataframe(
    clean_result,
    use_container_width=True
)


# ==========================================
# CSV DOWNLOAD
# ==========================================

csv_bytes = clean_result.to_csv(
    index=False
).encode("utf-8")

st.download_button(
    "⬇️ Download Detection Results (CSV)",
    data=csv_bytes,
    file_name="electricity_anomaly_results.csv",
    mime="text/csv"
)


# ==========================================
# ELECTRICITY CONSUMPTION REPORTS
# ==========================================

st.divider()

st.title("📊 Electricity Consumption Reports")

if has_timestamps:

    report_data = result.dropna(
        subset=["_timestamp"]
    ).copy()

    report_data["Date"] = (
        report_data["_timestamp"].dt.date
    )

    report_data["Week"] = (
        report_data["_timestamp"]
        .dt.to_period("W")
        .astype(str)
    )

    report_data["Month"] = (
        report_data["_timestamp"]
        .dt.to_period("M")
        .astype(str)
    )

    # DAILY REPORT

    st.subheader("📅 Daily Consumption")

    daily = report_data.groupby(
        "Date"
    )["_usage"].sum()

    st.dataframe(
        daily.reset_index(),
        use_container_width=True
    )

    st.line_chart(daily)

    # WEEKLY REPORT

    st.subheader("📆 Weekly Consumption")

    weekly = report_data.groupby(
        "Week"
    )["_usage"].sum()

    st.dataframe(
        weekly.reset_index(),
        use_container_width=True
    )

    st.bar_chart(weekly)

    # MONTHLY REPORT

    st.subheader("🗓️ Monthly Consumption")

    monthly = report_data.groupby(
        "Month"
    )["_usage"].sum()

    st.dataframe(
        monthly.reset_index(),
        use_container_width=True
    )

    st.bar_chart(monthly)

    # STATISTICS

    st.subheader("📈 Consumption Statistics")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total Consumption",
        f"{report_data['_usage'].sum():.2f}"
    )

    col2.metric(
        "Average Daily Consumption",
        f"{daily.mean():.2f}"
    )

    col3.metric(
        "Highest Daily Consumption",
        f"{daily.max():.2f}"
    )

    # DOWNLOAD MONTHLY REPORT

    monthly_report = monthly.reset_index()

    st.download_button(
        "Download Monthly Report CSV",
        monthly_report.to_csv(index=False),
        file_name="monthly_electricity_report.csv",
        mime="text/csv"
    )

    st.caption(
        "Consumption totals represent kWh only when the "
        "uploaded readings are interval energy values measured in kWh."
    )

else:

    st.warning(
        "Upload a dataset containing a valid timestamp column "
        "to generate daily, weekly and monthly reports."
    )


# ==========================================
# PDF REPORT - ADMIN ONLY
# ==========================================

if st.session_state.role == "admin":

    st.divider()

    st.subheader("📄 PDF Report Generation")

    pdf_file = generate_pdf_report(result)

    st.download_button(
        "Download Electricity PDF Report",
        data=pdf_file,
        file_name="electricity_anomaly_report.pdf",
        mime="application/pdf"
    )


# ==========================================
# HOW TO INTERPRET RESULTS
# ==========================================

with st.expander("How to Interpret the Results"):

    st.markdown("""
    - **Normal:** The model considers this reading consistent
      with the dataset.
    - **Anomaly:** The model considers this reading unusual.
    - **Anomaly Score:** Lower values are more unusual.
    - **Contamination:** Controls the assumed anomaly proportion.
    - An anomaly is an investigation lead, not proof of a faulty
      appliance, meter tampering or electricity theft.
    """)