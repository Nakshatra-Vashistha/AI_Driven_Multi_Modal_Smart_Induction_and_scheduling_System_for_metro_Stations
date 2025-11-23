import pandas as pd
from core.preprocessing.rule_filter import RuleBasedFilter

def debug_detailed():
    # Load the data
    file_path = r"D:\A - SIH2025\Data_Ingesion\railsync_week_dataset_OG.xlsx"
    df = pd.read_excel(file_path)
    trains_data = df.to_dict('records')
    
    print(f"Loaded {len(trains_data)} trains")
    
    # Test the rule filter directly
    categorized = RuleBasedFilter.categorize_trains(trains_data[:10], 3, 5)  # Test first 10 trains
    
    print(f"\n=== CATEGORIZATION RESULTS ===")
    for category, trains in categorized.items():
        print(f"{category.upper()}: {len(trains)} trains")
        for train in trains[:3]:  # Show first 3 in each category
            print(f"  - {train['train_id']}: {train.get('reasons', ['No reasons'])}")

if __name__ == "__main__":
    debug_detailed()