import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment

# --------------------------------------------------
# 1. LOAD & CLEAN ALL SOURCE CSVs
# --------------------------------------------------
appointments = pd.read_csv("appointments.csv")
billing = pd.read_csv("billing.csv")
doctors = pd.read_csv("doctors.csv")
treatments = pd.read_csv("treatments.csv")
patients_dummy = pd.read_csv("patients_dummy.csv")

for df in [appointments, billing, doctors, treatments, patients_dummy]:
    df.columns = df.columns.str.strip().str.lower()

appointments["appointment_date"] = pd.to_datetime(
    appointments["appointment_date"], errors="coerce"
).dt.date
billing["bill_date"] = pd.to_datetime(
    billing["bill_date"], errors="coerce"
).dt.date
treatments["treatment_date"] = pd.to_datetime(
    treatments["treatment_date"], errors="coerce"
).dt.date
patients_dummy["registration_date"] = pd.to_datetime(
    patients_dummy["registration_date"], errors="coerce"
).dt.date

# --------------------------------------------------
# 2. PREPARE TASK SUMMARIES & TABLES
# --------------------------------------------------
# Task 2: Returning patients / revisit table
completed = appointments[appointments["status"].str.strip().str.title() == "Completed"]
revisits = (
    completed.groupby("patient_id")
    .size()
    .reset_index(name="completed_visits")
    .sort_values("completed_visits", ascending=False)
)
revisits["is_returning"] = revisits["completed_visits"].apply(
    lambda x: "Yes" if x > 1 else "No"
)

# Task 5: Employee KPI Scorecard
kpi_scorecard = pd.DataFrame([
    ["Front Office", "No-Show Rate (%)", "(No-Shows / Confirmed Appointments) x 100", "< 10%", "34.9%", "Weekly", "Front Office Lead"],
    ["Billing", "Collection Rate (%)", "(Paid Amount / Total Billed Amount) x 100", ">= 85%", "31.5%", "Weekly", "Billing Manager"],
    ["Laboratory", "Lab Report Turnaround Time (TAT)", "Avg hours from sample collection to report delivery", "<= 6 hrs", "Not in Dataset", "Weekly", "Lab Supervisor"],
    ["Administration", "Duplicate Patient Record Rate (%)", "(Duplicate UHIDs / Total Registrations) x 100", "< 1%", "Not in Dataset", "Monthly", "Clinic Administrator"],
    ["Marketing", "Cost Per Acquired Patient (CPA)", "Total Campaign Spend / Acquired Patients", "<= 400", "Not in Dataset", "Monthly", "Marketing Executive"],
], columns=["Department", "KPI", "Definition", "Target", "Actual", "Frequency", "Owner"])

# Task 8: Five Prioritised Management Recommendations
recommendations = pd.DataFrame([
    ["1 (Critical)", "68.5% of billed revenue (377,824.95) is Pending/Failed", "Audit failed payments, enforce upfront deposit for non-insurance visits, send automated payment links.", "Raise Collection Rate from 31.5% to >= 75%", "Billing Manager", "30 Days"],
    ["2 (High)", "High No-show rate (34.9% of confirmed visits; 52 no-shows)", "Roll out automated WhatsApp/SMS reminders (24h & 2h before) plus 24h follow-up calls.", "Reduce No-show Rate below 12%", "Front Office Lead", "30 Days"],
    ["3 (High)", "Bills linked to Cancelled / No-show appointments", "Implement mandatory check blocking final invoice closure unless appointment status is Completed.", "0 unverified bills on cancelled visits", "Admin & Billing", "14 Days"],
    ["4 (Medium)", "Inconsistent Patient ID formats across source files", "Enforce a single UHID master table linking Registration, Appointments, Treatments, and Billing.", "100% foreign-key match across modules", "IT / Clinic Admin", "45 Days"],
    ["5 (Medium)", "Missing Expense & Marketing tracking datasets", "Deploy weekly expense log and campaign source-tracking sheet (UTM/reception dropdown).", "Monthly P&L & CPE/CPA reports live", "Finance & Marketing", "30 Days"],
], columns=["Priority", "Evidence", "Proposed Action", "Measure of Success", "Owner", "Review Date"])

# --------------------------------------------------
# 3. WRITE ALL SHEETS TO EXCEL
# --------------------------------------------------
output_file = "Boban_Moly_PolyClinic_Final_Submission.xlsx"

with pd.ExcelWriter(output_file, engine="openpyxl") as writer:
    # Empty placeholders for formula-driven summary sheets (populated below)
    pd.DataFrame().to_excel(writer, sheet_name="Financial_Summary", index=False)
    pd.DataFrame().to_excel(writer, sheet_name="Patient_Summary", index=False)
    pd.DataFrame().to_excel(writer, sheet_name="Appointment_Summary", index=False)

    revisits.to_excel(writer, sheet_name="Revisits", index=False)
    kpi_scorecard.to_excel(writer, sheet_name="KPI_Scorecard", index=False)
    recommendations.to_excel(writer, sheet_name="Recommendations", index=False)

    # Raw Data Sheets
    appointments.to_excel(writer, sheet_name="Appointments_Raw", index=False)
    billing.to_excel(writer, sheet_name="Billing_Raw", index=False)
    patients_dummy.to_excel(writer, sheet_name="Patients_Dummy_Raw", index=False)
    doctors.to_excel(writer, sheet_name="Doctors_Raw", index=False)
    treatments.to_excel(writer, sheet_name="Treatments_Raw", index=False)

# --------------------------------------------------
# 4. ADD LIVE EXCEL FORMULAS & CLEAN FORMATTING
# --------------------------------------------------
wb = load_workbook(output_file)

header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
header_font = Font(color="FFFFFF", bold=True)
bold_font = Font(bold=True)

# --- Sheet 1: Financial_Summary (Live Formulas) ---
ws_fin = wb["Financial_Summary"]
ws_fin.append(["Financial Metric", "Amount (INR)", "Notes / Formula"])
ws_fin.append(["Total Billed Revenue", "=SUM(Billing_Raw!E2:E201)", "All generated invoices"])
ws_fin.append(["Collected (Paid)", '=SUMIF(Billing_Raw!G2:G201,"Paid",Billing_Raw!E2:E201)', "Paid invoices only"])
ws_fin.append(["Pending Amount", '=SUMIF(Billing_Raw!G2:G201,"Pending",Billing_Raw!E2:E201)', "Awaiting payment"])
ws_fin.append(["Failed Amount", '=SUMIF(Billing_Raw!G2:G201,"Failed",Billing_Raw!E2:E201)', "Payment failed"])
ws_fin.append(["Total Outstanding (Pending + Failed)", "=B4+B5", "Requires follow-up"])
ws_fin.append(["Reconciliation Difference", "=B2-(B3+B4+B5)", "Should be 0.00"])
ws_fin.append(["Collection Rate (%)", "=IF(B2>0,B3/B2,0)", "Paid / Total Billed"])

for r in range(2, 8):
    ws_fin[f"B{r}"].number_format = '#,##0.00'
ws_fin["B8"].number_format = "0.0%"

# --- Sheet 2: Patient_Summary (Live Formulas) ---
ws_pat = wb["Patient_Summary"]
ws_pat.append(["Patient Metric", "Value", "Notes"])
ws_pat.append(["Total Registered Patients (Dummy)", "=COUNTA(Patients_Dummy_Raw!A2:A51)", "Synthetic dates (P001-P050)"])
ws_pat.append(["Total Appointment Records", "=COUNTA(Appointments_Raw!A2:A201)", "All appointment rows"])
ws_pat.append(["Completed Appointments", '=COUNTIF(Appointments_Raw!G2:G201,"Completed")', "Attended visits"])
ws_pat.append(["Patients with Completed Visits", "=COUNTA(Revisits!A2:A100)", "Unique patients with >=1 completed"])
ws_pat.append(["Returning Patients (>1 Completed)", '=COUNTIF(Revisits!B2:B100,">1")', "More than 1 completed visit"])

# --- Sheet 3: Appointment_Summary (Live Formulas) ---
ws_app = wb["Appointment_Summary"]
ws_app.append(["Appointment Metric", "Value", "Definition"])
ws_app.append(["Total Bookings", "=COUNTA(Appointments_Raw!A2:A201)", "All records"])
ws_app.append(["Attended / Completed", '=COUNTIF(Appointments_Raw!G2:G201,"Completed")', "Status = Completed"])
ws_app.append(["Cancelled", '=COUNTIF(Appointments_Raw!G2:G201,"Cancelled")', "Status = Cancelled"])
ws_app.append(["No-Shows", '=COUNTIF(Appointments_Raw!G2:G201,"No-show")', "Status = No-show"])
ws_app.append(["Scheduled / Pending", '=COUNTIF(Appointments_Raw!G2:G201,"Scheduled")', "Status = Scheduled"])
ws_app.append(["Confirmed (Excl. Cancelled)", "=B2-B4", "Total minus Cancelled"])
ws_app.append(["No-Show Rate (%)", "=IF(B7>0,B5/B7,0)", "No-Shows / Confirmed"])
ws_app.append(["Completion Rate (%)", "=IF(B7>0,B3/B7,0)", "Completed / Confirmed"])

ws_app["B8"].number_format = "0.0%"
ws_app["B9"].number_format = "0.0%"

# Apply header styling & auto-fit column widths across all sheets
for sheet in wb.worksheets:
    for cell in sheet[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
    for col in sheet.columns:
        max_len = 0
        col_letter = col[0].column_letter
        for cell in col:
            val = "" if cell.value is None else str(cell.value)
            max_len = max(max_len, len(val))
        sheet.column_dimensions[col_letter].width = min(max_len + 4, 48)

wb.save(output_file)
print(f"Success! '{output_file}' created with live Excel formulas.")