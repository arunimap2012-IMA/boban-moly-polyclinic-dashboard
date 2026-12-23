import io
import pandas as pd
import plotly.express as px
import streamlit as st

# --------------------------------------------------
# 1. PAGE CONFIGURATION
# --------------------------------------------------
st.set_page_config(
    page_title="Boban & Moly PolyClinic | Practical Assessment",
    page_icon="🏥",
    layout="wide",
)

# --------------------------------------------------
# 2. LOAD & CLEAN DATA
# --------------------------------------------------
@st.cache_data
def load_all_data():
    appointments = pd.read_csv("appointments.csv")
    billing = pd.read_csv("billing.csv")
    doctors = pd.read_csv("doctors.csv")
    treatments = pd.read_csv("treatments.csv")
    patients_dummy = pd.read_csv("patients_dummy.csv")

    for df in [appointments, billing, doctors, treatments, patients_dummy]:
        df.columns = df.columns.str.strip().str.lower()

    # Clean appointments
    appointments["appointment_id"] = appointments["appointment_id"].astype(str).str.strip()
    appointments["patient_id"] = appointments["patient_id"].astype(str).str.strip()
    appointments["doctor_id"] = appointments["doctor_id"].astype(str).str.strip()
    appointments["appointment_date"] = pd.to_datetime(appointments["appointment_date"], errors="coerce")
    appointments["status"] = appointments["status"].astype(str).str.strip().str.title()
    appointments = appointments.drop_duplicates(subset=["appointment_id"])

    # Clean billing
    billing["bill_id"] = billing["bill_id"].astype(str).str.strip()
    billing["patient_id"] = billing["patient_id"].astype(str).str.strip()
    billing["treatment_id"] = billing["treatment_id"].astype(str).str.strip()
    billing["bill_date"] = pd.to_datetime(billing["bill_date"], errors="coerce")
    billing["amount"] = pd.to_numeric(billing["amount"], errors="coerce").fillna(0)
    billing["payment_method"] = billing["payment_method"].astype(str).str.strip().str.title()
    billing["payment_status"] = billing["payment_status"].astype(str).str.strip().str.title()
    billing = billing.drop_duplicates(subset=["bill_id"])

    # Clean treatments
    treatments["treatment_id"] = treatments["treatment_id"].astype(str).str.strip()
    treatments["appointment_id"] = treatments["appointment_id"].astype(str).str.strip()
    treatments["cost"] = pd.to_numeric(treatments["cost"], errors="coerce").fillna(0)
    treatments["treatment_date"] = pd.to_datetime(treatments["treatment_date"], errors="coerce")
    treatments = treatments.drop_duplicates(subset=["treatment_id"])

    # Clean doctors
    doctors["doctor_id"] = doctors["doctor_id"].astype(str).str.strip()
    doctors["doctor_name"] = doctors["first_name"].astype(str).str.strip() + " " + doctors["last_name"].astype(str).str.strip()

    # Clean patients_dummy
    patients_dummy["patient_id"] = patients_dummy["patient_id"].astype(str).str.strip()
    patients_dummy["registration_date"] = pd.to_datetime(patients_dummy["registration_date"], errors="coerce")
    patients_dummy = patients_dummy.drop_duplicates(subset=["patient_id"])

    return appointments, billing, doctors, treatments, patients_dummy


try:
    appointments, billing, doctors, treatments, patients = load_all_data()
except FileNotFoundError as e:
    st.error(f"Missing CSV file in project folder: {e}")
    st.stop()
except Exception as e:
    st.error(f"Error loading data: {e}")
    st.stop()

# --------------------------------------------------
# 3. SIDEBAR NAVIGATION & GLOBAL FILTERS
# --------------------------------------------------
st.sidebar.title("🏥 Boban & Moly PolyClinic")
st.sidebar.caption("Healthcare Analytics Practical Assessment")

page = st.sidebar.radio(
    "Select Task",
    [
        "Overview & Management Summary",
        "Task 1: Financial Report",
        "Task 2: Patient Registration & Revisit",
        "Task 3: Appointment Performance",
        "Task 4: Management Dashboard",
        "Task 5: Employee KPI Scorecard",
        "Task 6: Marketing Performance",
        "Task 7: AI-Assisted Workflow",
        "Task 8: Management Recommendations",
    ],
)

st.sidebar.divider()
st.sidebar.subheader("Global Filters")
years = sorted(appointments["appointment_date"].dropna().dt.year.astype(int).unique())
selected_year = st.sidebar.selectbox("Appointment / Billing Year", ["All"] + years)
branches = ["All"] + sorted(doctors["hospital_branch"].dropna().unique().tolist())
selected_branch = st.sidebar.selectbox("Hospital Branch", branches)

# Apply filters
appt_f = appointments.merge(doctors[["doctor_id", "doctor_name", "specialization", "hospital_branch"]], on="doctor_id", how="left")
bill_f = billing.copy()

if selected_year != "All":
    appt_f = appt_f[appt_f["appointment_date"].dt.year == selected_year]
    bill_f = bill_f[bill_f["bill_date"].dt.year == selected_year]

if selected_branch != "All":
    appt_f = appt_f[appt_f["hospital_branch"] == selected_branch]
    branch_appts = appt_f["appointment_id"].unique()
    branch_treats = treatments[treatments["appointment_id"].isin(branch_appts)]["treatment_id"].unique()
    bill_f = bill_f[bill_f["treatment_id"].isin(branch_treats)]

# Core reusable calculations
total_billed = bill_f["amount"].sum()
total_collected = bill_f.loc[bill_f["payment_status"] == "Paid", "amount"].sum()
total_outstanding = bill_f.loc[bill_f["payment_status"] != "Paid", "amount"].sum()
collection_rate = (total_collected / total_billed * 100) if total_billed > 0 else 0

total_appts = len(appt_f)
attended = (appt_f["status"] == "Completed").sum()
cancelled = (appt_f["status"] == "Cancelled").sum()
no_shows = (appt_f["status"] == "No-Show").sum()
scheduled = (appt_f["status"] == "Scheduled").sum()
confirmed = total_appts - cancelled
no_show_rate = (no_shows / confirmed * 100) if confirmed > 0 else 0

# --------------------------------------------------
# PAGE: OVERVIEW & MANAGEMENT SUMMARY
# --------------------------------------------------
if page == "Overview & Management Summary":
    st.title("🏥 Boban & Moly PolyClinic — Executive Summary")
    st.caption("Practical Assessment | Aluva | Synthetic Dataset Only")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Billed Revenue", f"₹{total_billed:,.2f}")
    c2.metric("Collected (Paid)", f"₹{total_collected:,.2f}", f"{collection_rate:.1f}% collected")
    c3.metric("Outstanding (Pending/Failed)", f"₹{total_outstanding:,.2f}")
    c4.metric("No-Show Rate", f"{no_show_rate:.1f}%", f"{no_shows} no-shows")

    st.divider()
    st.markdown(
        """
        ### One-Page Management Summary
        - **Financial Health (Task 1):** Out of **₹551,249.85** billed across 200 bills (full dataset), only **₹173,424.90 (31.5%)** is marked **Paid**, while **₹377,824.95 (68.5%)** remains **Pending or Failed**. Expenses data was not provided.
        - **Patient Activity (Task 2):** 50 registered patient IDs (synthetic dates) generated 200 appointments (48 unique patients with appointments).
        - **Appointment Performance (Task 3):** High leakage — **52 No-shows** and **51 Cancellations** vs. only **46 Completed** visits.
        - **Data Quality Note:** `patients.csv` (4,973 rows, numeric IDs `1, 2, 3...`) does not match the `P001–P050` format used in `appointments.csv` and `billing.csv`. Synthetic `patients_dummy.csv` was used strictly for registration-date prototyping.
        - **Missing Datasets:** Clinic **Expenses** and **Marketing Campaign** datasets were not supplied; no actuals have been invented.
        """
    )

# --------------------------------------------------
# TASK 1: DAILY & MONTHLY FINANCIAL REPORT
# --------------------------------------------------
elif page == "Task 1: Financial Report":
    st.title("Task 1: Daily & Monthly Financial Report")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Billed Revenue", f"₹{total_billed:,.2f}")
    c2.metric("Collections (Paid)", f"₹{total_collected:,.2f}")
    c3.metric("Outstanding Balance", f"₹{total_outstanding:,.2f}")
    c4.metric("Expenses", "Not Supplied")

    st.info(
        "**Billing vs. Collections:** Billed Revenue counts **all** generated invoices (`bill_id`). "
        "Collections count **only** invoices where `payment_status == 'Paid'`. "
        "Outstanding Balance covers `Pending` and `Failed` payments."
    )

    # Collections by payment mode
    col1, col2 = st.columns(2)
    with col1:
        paid_by_mode = (
            bill_f[bill_f["payment_status"] == "Paid"]
            .groupby("payment_method")["amount"]
            .sum()
            .reset_index()
        )
        fig_mode = px.pie(
            paid_by_mode,
            names="payment_method",
            values="amount",
            hole=0.4,
            title="Collected Revenue by Payment Mode (Paid Only)",
        )
        st.plotly_chart(fig_mode, use_container_width=True)

    with col2:
        status_amt = bill_f.groupby("payment_status")["amount"].sum().reset_index()
        fig_status = px.bar(
            status_amt,
            x="payment_status",
            y="amount",
            text_auto=".2s",
            color="payment_status",
            title="Billed Amount by Payment Status",
        )
        st.plotly_chart(fig_status, use_container_width=True)

    # Monthly summary
    st.subheader("Monthly Financial Summary")
    bill_m = bill_f.copy()
    bill_m["month"] = bill_m["bill_date"].dt.to_period("M").astype(str)
    monthly_fin = (
        bill_m.groupby("month")
        .apply(
            lambda g: pd.Series({
                "Bills": len(g),
                "Billed Revenue": round(g["amount"].sum(), 2),
                "Collected (Paid)": round(g.loc[g["payment_status"] == "Paid", "amount"].sum(), 2),
                "Outstanding (Pending/Failed)": round(g.loc[g["payment_status"] != "Paid", "amount"].sum(), 2),
            })
        )
        .reset_index()
    )
    st.dataframe(monthly_fin, use_container_width=True)

    fig_m = px.bar(
        monthly_fin.melt(id_vars="month", value_vars=["Billed Revenue", "Collected (Paid)", "Outstanding (Pending/Failed)"]),
        x="month",
        y="value",
        color="variable",
        barmode="group",
        title="Monthly Billed vs. Collected vs. Outstanding",
    )
    st.plotly_chart(fig_m, use_container_width=True)

    # Daily summary (expander)
    with st.expander("View Daily Financial Summary"):
        daily_fin = (
            bill_f.groupby(bill_f["bill_date"].dt.date)
            .agg(bills=("bill_id", "count"), billed=("amount", "sum"))
            .reset_index()
            .rename(columns={"bill_date": "date"})
        )
        st.dataframe(daily_fin, use_container_width=True)

    # Reconciliation issues
    st.subheader("Reconciliation & Data Integrity Checks")
    recon = bill_f.merge(treatments[["treatment_id", "appointment_id", "cost"]], on="treatment_id", how="left")
    recon["diff"] = (recon["amount"] - recon["cost"]).round(2)
    mismatches = recon[recon["diff"] != 0]

    recon_appt = recon.merge(appointments[["appointment_id", "status"]], on="appointment_id", how="left")
    billed_non_completed = recon_appt[recon_appt["status"].isin(["Cancelled", "No-Show"])]

    st.markdown(
        f"""
        - **Billing vs. Treatment Cost Mismatch:** `{len(mismatches)}` bill(s) differ from `treatments.csv` cost.
        - **Bills Linked to Cancelled / No-Show Appointments:** `{len(billed_non_completed)}` bill(s) totaling **₹{billed_non_completed['amount'].sum():,.2f}** are linked to Cancelled or No-show visits — requires billing verification.
        - **Expenses Data:** Not provided in source files, so net profit cannot be computed.
        """
    )

    # Download Task 1 Excel
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        monthly_fin.to_excel(w, sheet_name="Monthly Summary", index=False)
        paid_by_mode.to_excel(w, sheet_name="Collections by Mode", index=False)
        billed_non_completed.to_excel(w, sheet_name="Reconciliation Flags", index=False)
    st.download_button(
        "📥 Download Task 1 Excel Report",
        buf.getvalue(),
        "Task1_Financial_Report.xlsx",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

# --------------------------------------------------
# TASK 2: PATIENT REGISTRATION & REVISIT
# --------------------------------------------------
elif page == "Task 2: Patient Registration & Revisit":
    st.title("Task 2: Patient Registration and Revisit Analysis")
    st.info(
        "Note: `patients_dummy.csv` holds synthetic registration dates (`P001–P050`) "
        "because the supplied `patients.csv` uses numeric IDs (`1, 2, 3...`)."
    )

    completed = appt_f[appt_f["status"] == "Completed"]
    pv = completed.groupby("patient_id").size().reset_index(name="completed_visits").sort_values("completed_visits", ascending=False)
    returning = pv[pv["completed_visits"] > 1]
    repeat_visits = int(pv["completed_visits"].sub(1).clip(lower=0).sum())

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Registered Patients (Dummy)", patients["patient_id"].nunique())
    c2.metric("Unique Patients with Appts", appt_f["patient_id"].nunique())
    c3.metric("Returning Patients (>1 Completed)", len(returning))
    c4.metric("Repeat Completed Visits", repeat_visits)

    p_copy = patients.copy()
    p_copy["reg_year"] = p_copy["registration_date"].dt.year.astype("Int64").astype(str)
    reg_sum = p_copy.groupby("reg_year").size().reset_index(name="new_registrations")
    fig_reg = px.bar(reg_sum, x="reg_year", y="new_registrations", text="new_registrations", title="Synthetic New Registrations by Year")
    st.plotly_chart(fig_reg, use_container_width=True)

    st.subheader("Returning Patients (Completed Visits > 1)")
    st.dataframe(returning, use_container_width=True)

    st.subheader("How to Prevent Duplicate Patient Records")
    st.markdown(
        """
        1. **Unique Master Patient ID (UHID):** Auto-generate a single sequential ID (e.g., `BM-2026-0001`) at first registration.
        2. **Mandatory Deduplication Check:** Before creating a profile, validate **Mobile Number + Date of Birth + Name** against existing records.
        3. **Standardised Data Entry:** Enforce dropdowns/masks for phone format, gender, and name casing.
        4. **Periodic Merge Audits:** Run monthly fuzzy-matching checks and merge duplicates while retaining audit history.
        """
    )

# --------------------------------------------------
# TASK 3: APPOINTMENT PERFORMANCE
# --------------------------------------------------
elif page == "Task 3: Appointment Performance":
    st.title("Task 3: Appointment Performance Analysis")

    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("Total Bookings", total_appts)
    c2.metric("Confirmed (Excl. Cancel)", confirmed)
    c3.metric("Attended / Completed", attended)
    c4.metric("Cancelled", cancelled)
    c5.metric("No-Shows", no_shows)
    c6.metric("No-Show Rate", f"{no_show_rate:.1f}%")

    st.info(
        "**Definitions:** Confirmed = Total bookings minus Cancelled. "
        "Attended = Status `Completed`. "
        "No-Show Rate = `(No-Shows ÷ Confirmed) × 100`."
    )

    cl, cr = st.columns(2)
    with cl:
        sc = appt_f["status"].value_counts().reset_index()
        sc.columns = ["status", "count"]
        st.plotly_chart(px.pie(sc, names="status", values="count", hole=0.4, title="Status Breakdown"), use_container_width=True)
    with cr:
        tdf = appt_f.dropna(subset=["appointment_date"]).copy()
        tdf["month"] = tdf["appointment_date"].dt.to_period("M").astype(str)
        mc = tdf.groupby(["month", "status"]).size().reset_index(name="count")
        st.plotly_chart(px.bar(mc, x="month", y="count", color="status", barmode="group", title="Monthly Status Trends"), use_container_width=True)

    st.subheader("Practical Improvement Opportunities")
    st.markdown(
        """
        - **Automated WhatsApp/SMS Reminders** at 24h and 2h prior to the slot.
        - **One-Tap Reschedule/Cancel Link** so empty slots reopen for waitlisted patients.
        - **24-Hour No-Show Follow-Up Call** by front office to rebook and log reasons.
        - **Targeted Overbooking Buffer** only during high no-show time blocks.
        """
    )

# --------------------------------------------------
# TASK 4: MANAGEMENT DASHBOARD
# --------------------------------------------------
elif page == "Task 4: Management Dashboard":
    st.title("Task 4: Integrated Management Dashboard")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Billed Revenue", f"₹{total_billed:,.0f}")
    c2.metric("Collected", f"₹{total_collected:,.0f}")
    c3.metric("Completed Visits", attended)
    c4.metric("No-Show Rate", f"{no_show_rate:.1f}%")

    cl, cr = st.columns(2)
    with cl:
        by_spec = appt_f.groupby("specialization")["appointment_id"].count().reset_index(name="appointments")
        st.plotly_chart(px.bar(by_spec, x="specialization", y="appointments", title="Appointments by Specialization"), use_container_width=True)
    with cr:
        by_reason = appt_f.groupby("reason_for_visit")["appointment_id"].count().reset_index(name="appointments")
        st.plotly_chart(px.bar(by_reason, x="reason_for_visit", y="appointments", title="Appointments by Reason for Visit"), use_container_width=True)

    st.subheader("Data Sources & Refresh Process")
    st.markdown(
        """
        - **Sources:** `appointments.csv`, `billing.csv`, `doctors.csv`, `treatments.csv`, `patients_dummy.csv` (synthetic).
        - **Refresh Process:** Drop updated CSV exports into the project folder → Streamlit clears/reloads cached data on rerun (`@st.cache_data`) → automated validation checks run on IDs, dates, and duplicates before charts update.
        """
    )

# --------------------------------------------------
# TASK 5: EMPLOYEE KPI SCORECARD
# --------------------------------------------------
elif page == "Task 5: Employee KPI Scorecard":
    st.title("Task 5: Employee KPI Scorecard")
    st.caption("Actuals are left blank ('Not in Dataset') where source data does not supply them.")

    kpi_df = pd.DataFrame([
        ["Front Office", "No-Show Rate (%)", "(No-Shows ÷ Confirmed Appointments) × 100", "< 10%", f"{no_show_rate:.1f}%", "Weekly", "Front Office Lead"],
        ["Billing", "Collection Rate (%)", "(Paid Amount ÷ Total Billed Amount) × 100", "≥ 85%", f"{collection_rate:.1f}%", "Weekly", "Billing Manager"],
        ["Laboratory", "Lab Report Turnaround Time (TAT)", "Avg hours from sample collection to report delivery", "≤ 6 hrs", "Not in Dataset", "Weekly", "Lab Supervisor"],
        ["Administration", "Duplicate Patient Record Rate (%)", "(Duplicate UHIDs ÷ Total Registrations) × 100", "< 1%", "Not in Dataset", "Monthly", "Clinic Administrator"],
        ["Marketing", "Cost Per Acquired Patient (CPA)", "Total Campaign Spend ÷ Acquired Patients", "≤ ₹400", "Not in Dataset", "Monthly", "Marketing Executive"],
    ], columns=["Department", "KPI", "Definition", "Target", "Actual", "Frequency", "Owner"])
    st.dataframe(kpi_df, use_container_width=True)

# --------------------------------------------------
# TASK 6: MARKETING PERFORMANCE
# --------------------------------------------------
elif page == "Task 6: Marketing Performance":
    st.title("Task 6: Marketing Performance Report")
    st.warning(
        "Campaign spend, enquiry, and booking datasets were **not supplied** in the assessment files. "
        "Per assessment instructions, no actual figures have been invented."
    )
    st.markdown(
        """
        ### Required Metrics & Formulas (Ready When Data Is Supplied)
        - **Cost Per Enquiry (CPE):** `Total Campaign Spend ÷ Total Enquiries`
        - **Enquiry-to-Booking Rate (%):** `(Bookings ÷ Enquiries) × 100`
        - **Cost Per Acquired Patient (CPA):** `Total Campaign Spend ÷ Actual New Patient Visits`

        ### Key Attribution Limitations
        - Walk-ins and word-of-mouth referrals rarely carry digital tracking tags.
        - Multi-touch journeys (Instagram ad → Google search → Phone call) risk double-counting or misattribution.
        - Offline phone bookings without CRM source tagging break the funnel between enquiry and visit.

        ### Recommended Next Steps
        1. Add a mandatory **"How did you hear about us?"** field at reception registration.
        2. Use unique WhatsApp/phone tracking links per campaign channel.
        """
    )

    st.divider()
    st.subheader("Interactive Calculator (Optional Preview)")
    st.caption(
        "Enter campaign figures once available to calculate CPE, Conversion Rate, and CPA automatically."
    )

    c1, c2, c3, c4 = st.columns(4)
    spend = c1.number_input("Campaign Spend (₹)", min_value=0.0, value=0.0, step=500.0)
    enquiries = c2.number_input("Total Enquiries", min_value=0, value=0, step=1)
    bookings = c3.number_input("Bookings", min_value=0, value=0, step=1)
    actual_visits = c4.number_input("Actual New Patient Visits", min_value=0, value=0, step=1)

    if enquiries > 0 or actual_visits > 0:
        m1, m2, m3 = st.columns(3)
        m1.metric(
            "Cost Per Enquiry (CPE)",
            f"₹{spend / enquiries:,.2f}" if enquiries > 0 else "N/A",
        )
        m2.metric(
            "Enquiry-to-Booking Rate",
            f"{(bookings / enquiries) * 100:.1f}%" if enquiries > 0 else "N/A",
        )
        m3.metric(
            "Cost Per Acquired Patient (CPA)",
            f"₹{spend / actual_visits:,.2f}" if actual_visits > 0 else "N/A",
        )

# --------------------------------------------------
# TASK 7: AI-ASSISTED WORKFLOW
# --------------------------------------------------
elif page == "Task 7: AI-Assisted Workflow":
    st.title("Task 7: Safe AI-Assisted Workflow & Verification")
    st.markdown(
        """
        ### Workflow Steps (Using Synthetic / De-identified Data Only)
        1. **De-identify First:** Remove all real patient names, phone numbers, diagnoses, and IDs before sharing anything with an AI tool.
        2. **Structured Prompting:** Ask the AI to draft an executive summary or SOP using *only* aggregated, synthetic metrics.
        3. **Human Verification:** Cross-check every figure in the AI draft directly against Excel PivotTables / Python outputs before presenting to management.

        ### Verification Log (Applied to This Assessment)
        | Statement Checked | Source / Method Used | Status |
        |---|---|---|
        | Total Billed = ₹551,249.85 | `billing['amount'].sum()` in Python & Excel | Verified |
        | Paid / Collected = ₹173,424.90 | Filtered `payment_status == 'Paid'` | Verified |
        | No-Show Count = 52 | `appointments['status'].value_counts()` | Verified |
        | ID mismatch (`patients.csv` vs `appointments.csv`) | Direct schema inspection | Verified |
        """
    )

# --------------------------------------------------
# TASK 8: MANAGEMENT RECOMMENDATIONS
# --------------------------------------------------
elif page == "Task 8: Management Recommendations":
    st.title("Task 8: Five Prioritised Management Recommendations")
    recs = pd.DataFrame([
        ["1 (Critical)", "68.5% of billed revenue (₹377,824.95) is Pending/Failed", "Audit failed payments, enforce upfront payment/deposit policy for non-insurance visits, and send automated payment links.", "Raise Collection Rate from 31.5% to ≥ 75%", "Billing Manager", "30 Days"],
        ["2 (High)", "High No-show rate (34.9% of confirmed visits; 52 no-shows)", "Roll out automated WhatsApp/SMS reminders (24h & 2h before) plus 24h follow-up calls.", "Reduce No-show Rate below 12%", "Front Office Lead", "30 Days"],
        ["3 (High)", "Bills linked to Cancelled / No-show appointments", "Implement mandatory system check blocking final invoice closure unless appointment status is 'Completed'.", "0 unverified bills on cancelled visits", "Admin & Billing", "14 Days"],
        ["4 (Medium)", "Inconsistent Patient ID formats across files", "Enforce a single UHID master table linking Registration, Appointments, Treatments, and Billing.", "100% foreign-key match across modules", "IT / Clinic Admin", "45 Days"],
        ["5 (Medium)", "Missing Expense & Marketing tracking datasets", "Deploy simple weekly expense log and campaign source-tracking sheet (UTM/reception dropdown).", "Monthly P&L & CPE/CPA reports live", "Finance & Marketing", "30 Days"],
    ], columns=["Priority", "Evidence", "Proposed Action", "Measure of Success", "Owner", "Review Date"])
    st.dataframe(recs, use_container_width=True)