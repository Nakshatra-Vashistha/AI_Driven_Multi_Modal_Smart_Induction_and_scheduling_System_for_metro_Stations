import pandas as pd
from openpyxl.styles import Alignment
from openpyxl.utils import get_column_letter

INPUT = "D:\\A - SIH2025\\Data_Ingesion\\railsync_week_dataset_OG.xlsx"
OUTPUT = "D:\\A - SIH2025\\Data_Cleaning\\train_wise_data.xlsx"

try:
    # ✅ Read Excel with simple header (row 1 is headers)
    df = pd.read_excel(INPUT, header=0)
    print("✅ Excel file read successfully")
    
    # Clean column names
    df.columns = df.columns.str.strip()
    
    # Identify key columns
    train_col = 'train_id'
    date_col = 'date'
    
    # Convert date to datetime
    df[date_col] = pd.to_datetime(df[date_col], dayfirst=True, errors="coerce")
    
    # Sort data
    df_sorted = df.sort_values(by=[train_col, date_col])
    
    # Write each train's data to separate sheet
    with pd.ExcelWriter(OUTPUT, engine='openpyxl') as writer:
        for tid, grp in df_sorted.groupby(train_col):
            grp.to_excel(writer, sheet_name=str(tid), index=False)
            
            # Style sheet
            ws = writer.sheets[str(tid)]
            
            # Center align all headers
            for col_idx, col in enumerate(grp.columns, 1):
                ws.cell(row=1, column=col_idx).alignment = Alignment(horizontal='center', vertical='center')
            
            # Center align all data
            for row in ws.iter_rows(min_row=2, max_row=ws.max_row, min_col=1, max_col=ws.max_column):
                for cell in row:
                    cell.alignment = Alignment(horizontal='center', vertical='center')
            
            # Auto adjust column widths
            for column in ws.columns:
                max_length = 0
                column_letter = get_column_letter(column[0].column)
                for cell in column:
                    try:
                        max_length = max(max_length, len(str(cell.value)))
                    except:
                        pass
                ws.column_dimensions[column_letter].width = max_length + 2

            print(f"✅ Sheet created for train: {tid}")
    
    print(f"✅ File saved as {OUTPUT}")

except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
