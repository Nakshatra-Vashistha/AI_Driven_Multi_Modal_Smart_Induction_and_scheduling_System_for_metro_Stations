import pandas as pd

def diagnose_columns():
    file_path = r"D:\A - SIH2025\Data_Ingesion\railsync_week_dataset_OG.xlsx"
    
    # Read with different options to see the actual structure
    print("=== OPTION 1: Read with header=0 ===")
    df1 = pd.read_excel(file_path, header=0)
    print("Columns:", df1.columns.tolist())
    print("Shape:", df1.shape)
    print("\nFirst 2 rows:")
    print(df1.head(2).to_string())
    
    print("\n=== OPTION 2: Read without header ===")
    df2 = pd.read_excel(file_path, header=None)
    print("First 3 rows (raw):")
    print(df2.head(3).to_string())
    
    print("\n=== OPTION 3: Read specific rows ===")
    # Try reading from row 1 if row 0 is bad
    df3 = pd.read_excel(file_path, header=1)
    print("Columns with header=1:", df3.columns.tolist())

if __name__ == "__main__":
    diagnose_columns()