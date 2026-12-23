import pandas as pd
import random
from datetime import datetime, timedelta

# 1. Read the appointment dataset
appointments = pd.read_csv("appointments.csv")

# Clean column names (remove spaces, make lowercase)
appointments.columns = appointments.columns.str.strip().str.lower()

# Convert appointment dates safely
appointments["appointment_date"] = pd.to_datetime(
    appointments["appointment_date"],
    errors="coerce"
)

# 2. Get unique patient IDs and their first appointment dates
patient_data = (
    appointments.dropna(subset=["patient_id"])
    .groupby("patient_id")["appointment_date"]
    .min()
    .reset_index()
)

# 3. Generate synthetic registration dates
random.seed(42)
registration_dates = []
earliest_date = datetime(2021, 1, 1)

for _, row in patient_data.iterrows():
    first_visit = row["appointment_date"]

    # If appointment date is missing, use a default date
    if pd.isna(first_visit):
        latest_date = datetime(2023, 12, 31)
    else:
        latest_date = first_visit.to_pydatetime()

    # Ensure earliest_date is not after latest_date
    if latest_date < earliest_date:
        registration_date = latest_date
    else:
        days_range = (latest_date - earliest_date).days
        random_days = random.randint(0, days_range)
        registration_date = earliest_date + timedelta(days=random_days)

    registration_dates.append(registration_date.date())

# 4. Create the new patient registration DataFrame
patients_dummy = pd.DataFrame({
    "patient_id": patient_data["patient_id"],
    "registration_date": registration_dates
})

# 5. Save explicitly to 'patients_dummy.csv' (Does NOT overwrite original patients.csv)
output_filename = "patients_dummy.csv"
patients_dummy.to_csv(output_filename, index=False)

print(f"Success! '{output_filename}' created successfully.")
print(patients_dummy.head())
print("Total unique patients:", len(patients_dummy))