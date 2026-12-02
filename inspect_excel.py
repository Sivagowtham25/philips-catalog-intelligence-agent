
from pathlib import Path
import pandas as pd

# Folder containing the original Philips Excel files
DATA_FOLDER = Path("data/raw")

# Find all Excel workbooks
excel_files = list(DATA_FOLDER.glob("*.xlsx"))

if not excel_files:
    print("No Excel files found in data/raw")
    raise SystemExit

print("=" * 70)
print("PHILIPS HACKATHON - EXCEL DATA INSPECTION")
print("=" * 70)

for file_path in excel_files:

    print(f"\nWORKBOOK: {file_path.name}")
    print("-" * 70)

    # Load workbook and inspect its sheet names
    excel_file = pd.ExcelFile(file_path)

    print("Sheets:", excel_file.sheet_names)

    for sheet_name in excel_file.sheet_names:

        print(f"\nSHEET: {sheet_name}")

        # Read the sheet without modifying the original file
        df = pd.read_excel(
            file_path,
            sheet_name=sheet_name
        )

        print("Rows:", df.shape[0])
        print("Columns:", df.shape[1])

        print("\nColumn Names:")
        for column in df.columns:
            print(f"  - {column}")

        print("\nData Types:")
        print(df.dtypes)

        print("\nFirst 3 Records:")
        print(df.head(3).to_string(index=False))

        print("\nMissing Values:")
        print(df.isnull().sum())

        print("\nDuplicate Rows:", df.duplicated().sum())

        print("-" * 70)

print("\nInspection completed.")
