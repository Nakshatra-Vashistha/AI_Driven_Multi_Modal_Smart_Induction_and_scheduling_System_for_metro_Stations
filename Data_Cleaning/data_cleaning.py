import pandas as pd
import numpy as np
from datetime import datetime

# Paths
input_path = r"D:\A - SIH2025\Data_Ingesion\railsync_week_dataset_OG.xlsx"
output_path = r"D:\A - SIH2025\Data_Cleaning\railsync_week_dataset_cleaned.csv"

# Load the Excel file
df = pd.read_excel(input_path, sheet_name="railsync_week_dataset")

# ========================
# Data Cleaning Steps
# ========================

# 1. Convert boolean columns
bool_columns = ["rolling_stock_valid", "signalling_valid", "telecom_valid", "cleaning_done"]
for col in bool_columns:
    if col in df.columns:
        df[col] = df[col].astype(bool)

# 2. Convert datetime columns
datetime_columns = ["earliest_ready_time", "target_departure_time"]
for col in datetime_columns:
    if col in df.columns:
        df[col] = pd.to_datetime(df[col], errors="coerce")

# 3. Drop rows with null train_id or date
df = df.dropna(subset=["train_id", "date"])

# 4. Fill missing values
df["brand_partner"] = df["brand_partner"].fillna("None")

# For contract dates, use NaT (Not a Time) for missing values
contract_cols = ["contract_start", "contract_end"]
for col in contract_cols:
    if col in df.columns:
        df[col] = pd.to_datetime(df[col], errors="coerce")

# 5. Fill missing highest_priority_wo
df["highest_priority_wo"] = df["highest_priority_wo"].fillna("None")

# 6. Add validity checks for expiry dates
expiry_columns = ["rolling_stock_expiry", "signalling_expiry", "telecom_expiry"]
for col in expiry_columns:
    if col in df.columns:
        df[col] = pd.to_datetime(df[col], errors="coerce")
        validity_col = col.replace("_expiry", "_valid_auto")
        df[validity_col] = df[col] >= df["date"]

        original_valid_col = col.replace("_expiry", "_valid")
        if original_valid_col in df.columns:
            df[original_valid_col] = df[original_valid_col] & df[validity_col]

# 7. Handle branding penalty logic
def should_apply_branding_penalty(row):
    if row["brand_partner"] == "None" or pd.isna(row["contract_start"]) or pd.isna(row["contract_end"]):
        return "None"
    return row["revenue_penalty_risk"]

if "revenue_penalty_risk" in df.columns:
    df["revenue_penalty_risk_adjusted"] = df.apply(should_apply_branding_penalty, axis=1)

# Additional cleaning for numeric columns
numeric_columns = [
    "total_mileage_km", "last_service_km", "next_service_due_km", "daily_avg_km",
    "brake_pad_health_pct", "bogie_wear_pct", "hvac_health_pct", "open_work_orders",
    "daily_min_exposure_hours", "served_today_hours", "shunting_required_minutes",
    "max_shunt_minutes"
]
for col in numeric_columns:
    if col in df.columns:
        df[col] = pd.to_numeric(df[col], errors="coerce")

# Clean cleaning_type and cleaning_bay
if "cleaning_type" in df.columns:
    df["cleaning_type"] = df["cleaning_type"].fillna("None")
if "cleaning_bay" in df.columns:
    df["cleaning_bay"] = df["cleaning_bay"].fillna("Unknown")

# Convert cleaning_slot_time to datetime
if "cleaning_slot_time" in df.columns:
    df["cleaning_slot_time"] = pd.to_datetime(df["cleaning_slot_time"], errors="coerce")

# ========================
# Save Cleaned Dataset
# ========================
print("Dataset cleaned successfully!")
print(f"Shape: {df.shape}")

print("\nData types:")
print(df.dtypes)

print("\nMissing values:")
print(df.isnull().sum())

df.to_csv(output_path, index=False)
print(f"\n✅ Cleaned dataset saved as: {output_path}")
