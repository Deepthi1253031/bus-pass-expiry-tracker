import streamlit as st
import pandas as pd
import json
import csv
from pathlib import Path
from datetime import date, datetime, timedelta
import io

APP_DIR = Path(__file__).parent
DATA_FILE = APP_DIR / "bus_passes.json"
CSV_FILE = APP_DIR / "bus_passes.csv"

st.set_page_config(page_title="Bus Pass Expiry Tracker", page_icon="🚌", layout="wide")

def load_records():
    """Load records from JSON, recovering safely from missing/corrupt files."""
    if not DATA_FILE.exists():
        return []
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            return []
        return data
    except (json.JSONDecodeError, OSError):
        st.warning("The saved JSON file could not be read. A fresh record list is being used.")
        return []

def save_records(records):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)
    # Keep a CSV copy synchronized for portability.
    fields = ["pass_id", "holder_name", "route", "category", "issue_date", "expiry_date", "fare", "phone", "notes"]
    with open(CSV_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for record in records:
            writer.writerow({key: record.get(key, "") for key in fields})

def valid_date(value):
    try:
        return datetime.strptime(str(value), "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None

def normalize_record(row):
    required = ["pass_id", "holder_name", "route", "category", "issue_date", "expiry_date"]
    clean = {key: str(row.get(key, "")).strip() for key in required}
    if any(not clean[key] for key in required):
        raise ValueError("Required fields cannot be blank.")
    if any(r["pass_id"] == clean["pass_id"] for r in st.session_state.records):
        raise ValueError("A pass with this Pass ID already exists.")
    issue = valid_date(clean["issue_date"])
    expiry = valid_date(clean["expiry_date"])
    if not issue or not expiry:
        raise ValueError("Dates must use YYYY-MM-DD format.")
    if expiry < issue:
        raise ValueError("Expiry date cannot be earlier than issue date.")
    try:
        fare = float(row.get("fare", 0) or 0)
        if fare < 0:
            raise ValueError
    except (TypeError, ValueError):
        raise ValueError("Fare must be a non-negative number.")
    clean.update({
        "fare": fare,
        "phone": str(row.get("phone", "")).strip(),
        "notes": str(row.get("notes", "")).strip()
    })
    return clean

def status_for(expiry_text):
    expiry = valid_date(expiry_text)
    if not expiry:
        return "Invalid"
    days = (expiry - date.today()).days
    if days < 0:
        return "Expired"
    if days <= 7:
        return "Expiring Soon"
    return "Active"

if "records" not in st.session_state:
    st.session_state.records = load_records()

records = st.session_state.records
st.title("🚌 Bus Pass Expiry Tracker")
st.caption("A simple local application to manage bus passes, monitor expiry dates and generate reports.")
st.sidebar.title("Navigation")
page = st.sidebar.radio("Go to", ["Dashboard", "Add Pass", "View & Search", "Import CSV", "Reports & Export"])
st.sidebar.info("Data is saved locally in bus_passes.json and bus_passes.csv.")

today = date.today()
df = pd.DataFrame(records)
if not df.empty:
    df["status"] = df["expiry_date"].apply(status_for)
    df["days_left"] = df["expiry_date"].apply(lambda x: (valid_date(x) - today).days if valid_date(x) else None)

if page == "Dashboard":
    st.subheader("Overview")
    if df.empty:
        st.info("No bus pass records yet. Use **Add Pass** to create your first record.")
        c1, c2, c3, c4 = st.columns(4)
        for col, label, value in zip([c1,c2,c3,c4], ["Total Passes","Active","Expiring Soon","Expired"], [0,0,0,0]):
            col.metric(label, value)
    else:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total Passes", len(df))
        c2.metric("Active", int((df.status == "Active").sum()))
        c3.metric("Expiring Soon", int((df.status == "Expiring Soon").sum()))
        c4.metric("Expired", int((df.status == "Expired").sum()))
        left, right = st.columns(2)
        with left:
            st.markdown("#### Pass status")
            st.bar_chart(df["status"].value_counts())
        with right:
            st.markdown("#### Passes by category")
            st.bar_chart(df["category"].value_counts())
        st.markdown("#### Upcoming expiries (next 30 days)")
        upcoming = df[(df.days_left >= 0) & (df.days_left <= 30)].sort_values("days_left")
        if upcoming.empty:
            st.success("No passes are due to expire in the next 30 days.")
        else:
            st.dataframe(upcoming[["pass_id","holder_name","route","expiry_date","days_left","status"]], use_container_width=True, hide_index=True)

elif page == "Add Pass":
    st.subheader("Register a new bus pass")
    with st.form("add_pass_form", clear_on_submit=True):
        c1, c2 = st.columns(2)
        with c1:
            pass_id = st.text_input("Pass ID *")
            holder = st.text_input("Pass holder name *")
            route = st.text_input("Route *", placeholder="e.g. Route 24")
            category = st.selectbox("Pass category *", ["Student", "Monthly", "Quarterly", "Senior Citizen", "Other"])
            issue = st.date_input("Issue date", value=today)
        with c2:
            expiry = st.date_input("Expiry date", value=today + timedelta(days=30))
            fare = st.number_input("Fare (₹)", min_value=0.0, value=0.0, step=10.0)
            phone = st.text_input("Phone (optional)")
            notes = st.text_area("Notes (optional)")
        submitted = st.form_submit_button("Save Bus Pass", type="primary")
        if submitted:
            try:
                new_record = normalize_record({
                    "pass_id": pass_id, "holder_name": holder, "route": route,
                    "category": category, "issue_date": issue.isoformat(),
                    "expiry_date": expiry.isoformat(), "fare": fare,
                    "phone": phone, "notes": notes
                })
                st.session_state.records.append(new_record)
                save_records(st.session_state.records)
                st.success("Bus pass saved successfully.")
                st.rerun()
            except ValueError as e:
                st.error(str(e))

elif page == "View & Search":
    st.subheader("All bus passes")
    if df.empty:
        st.info("No records available.")
    else:
        c1, c2 = st.columns([2,1])
        search = c1.text_input("Search by Pass ID, holder, route or phone")
        chosen_status = c2.selectbox("Filter by status", ["All", "Active", "Expiring Soon", "Expired"])
        view = df.copy()
        if search:
            mask = view.astype(str).apply(lambda col: col.str.contains(search, case=False, na=False)).any(axis=1)
            view = view[mask]
        if chosen_status != "All":
            view = view[view.status == chosen_status]
        st.dataframe(view, use_container_width=True, hide_index=True)
        st.caption(f"Showing {len(view)} of {len(df)} records.")
        st.markdown("#### Delete a record")
        ids = view["pass_id"].astype(str).tolist()
        if ids:
            selected = st.selectbox("Select Pass ID", ids)
            if st.button("Delete selected pass", type="secondary"):
                st.session_state.records = [r for r in st.session_state.records if str(r.get("pass_id")) != selected]
                save_records(st.session_state.records)
                st.success(f"Pass {selected} deleted.")
                st.rerun()

elif page == "Import CSV":
    st.subheader("Bulk import from CSV")
    st.write("Upload a CSV containing: pass_id, holder_name, route, category, issue_date, expiry_date, fare, phone, notes.")
    uploaded = st.file_uploader("Choose CSV file", type=["csv"])
    if uploaded is not None:
        try:
            incoming = pd.read_csv(uploaded).fillna("")
            st.dataframe(incoming.head(10), use_container_width=True)
            if st.button("Import valid rows", type="primary"):
                added, errors = 0, []
                for index, row in incoming.iterrows():
                    try:
                        record = normalize_record(row.to_dict())
                        st.session_state.records.append(record)
                        added += 1
                    except ValueError as e:
                        errors.append(f"Row {index + 2}: {e}")
                save_records(st.session_state.records)
                st.success(f"Imported {added} record(s).")
                if errors:
                    st.warning("Some rows were skipped:")
                    for error in errors:
                        st.write("• " + error)
                st.rerun()
        except Exception as e:
            st.error(f"Could not read this CSV: {e}")

elif page == "Reports & Export":
    st.subheader("Summary report")
    if df.empty:
        st.info("Add or import records to generate a report.")
    else:
        total = len(df)
        avg_fare = float(pd.to_numeric(df["fare"], errors="coerce").fillna(0).mean())
        st.write(f"**Report generated:** {today.strftime('%d %B %Y')}")
        c1, c2, c3 = st.columns(3)
        c1.metric("Total records", total)
        c2.metric("Average fare", f"₹{avg_fare:,.2f}")
        c3.metric("Expired passes", int((df.status == "Expired").sum()))
        report = [
            "# Bus Pass Expiry Tracker - Summary",
            f"Generated: {today.isoformat()}",
            f"Total passes: {total}",
            f"Active: {int((df.status == 'Active').sum())}",
            f"Expiring soon: {int((df.status == 'Expiring Soon').sum())}",
            f"Expired: {int((df.status == 'Expired').sum())}",
            f"Average fare: ₹{avg_fare:.2f}",
        ]
        st.download_button("Download Markdown report", "\n\n".join(report), "bus_pass_report.md", "text/markdown")
        csv_bytes = df.drop(columns=["days_left"], errors="ignore").to_csv(index=False).encode("utf-8")
        st.download_button("Download CSV report", csv_bytes, "bus_pass_report.csv", "text/csv")
        json_bytes = json.dumps(st.session_state.records, indent=2, ensure_ascii=False).encode("utf-8")
        st.download_button("Download JSON backup", json_bytes, "bus_passes_backup.json", "application/json")
        st.markdown("#### Full record summary")
        st.dataframe(df, use_container_width=True, hide_index=True)

st.sidebar.markdown("---")
st.sidebar.caption("Built with Python + Streamlit")
