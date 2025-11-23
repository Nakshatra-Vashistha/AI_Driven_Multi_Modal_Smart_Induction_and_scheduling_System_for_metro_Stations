# test_data.py
import sys
sys.path.append('.')
from core.preprocessing.data_ingestor import fetch_data
from core.preprocessing.rule_filter import apply_filters

# Test for a specific date
date = "07-09-2025"
print("Fetching raw data...")
raw_data = fetch_data(date)
print(f"Raw data: {raw_data}")

print("\nApplying filters...")
filtered_data = apply_filters(raw_data)
print(f"Filtered data: {filtered_data}")

# Check the properties of the first train
if filtered_data:
    first_train = filtered_data[0]
    print(f"\nFirst train details: {vars(first_train)}") # If it's a class object