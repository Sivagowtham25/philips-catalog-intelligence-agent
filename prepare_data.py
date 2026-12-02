
from pathlib import Path
import sqlite3
import pandas as pd

# --------------------------------------------------
# Paths
# --------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent

RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
DATABASE_DIR = BASE_DIR / "data" / "database"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
DATABASE_DIR.mkdir(parents=True, exist_ok=True)

DATABASE_PATH = DATABASE_DIR / "philips_catalog.db"

CATALOGS = {
    "electronics": RAW_DIR / "electronics_catalog.xlsx",
    "home_appliances": RAW_DIR / "home_appliances_catalog.xlsx",
}

SHEETS = [
    "products",
    "where_we_sell",
    "product_validity",
    "price_list",
    "third_party_parts",
]


# --------------------------------------------------
# Data cleaning helpers
# --------------------------------------------------
def clean_column_names(df):
    df.columns = (
        df.columns.astype(str)
        .str.strip()
        .str.lower()
        .str.replace(" ", "_")
    )
    return df


def clean_text_columns(df):
    for column in df.select_dtypes(include="object").columns:
        df[column] = df[column].apply(
            lambda value: value.strip() if isinstance(value, str) else value
        )

    return df


def normalize_ids(df):
    id_columns = [
        "product_id",
        "option_id",
        "item_id",
        "linked_product_id",
    ]

    for column in id_columns:
        if column in df.columns:
            df[column] = df[column].astype("string").str.strip()

            # Convert empty strings to proper missing values
            df[column] = df[column].replace("", pd.NA)

    return df


def normalize_country_codes(df):
    country_columns = [
        "country",
        "country_of_origin",
        "quotable_countries",
        "serviceable_countries",
        "distribution_countries",
    ]

    for column in country_columns:
        if column in df.columns:
            df[column] = df[column].apply(
                lambda value: (
                    value.upper().strip()
                    if isinstance(value, str)
                    else value
                )
            )

    return df


def parse_dates(df):
    date_columns = [
        "valid_from",
        "valid_to",
        "created_on",
        "updated_on",
    ]

    for column in date_columns:
        if column in df.columns:
            df[column] = pd.to_datetime(
                df[column],
                errors="coerce"
            )

            # SQLite stores dates as text for easy querying
            df[column] = df[column].dt.strftime("%Y-%m-%d")

    return df


# --------------------------------------------------
# Process each catalog
# --------------------------------------------------
all_tables = {}

for catalog_name, excel_path in CATALOGS.items():

    print(f"\nProcessing: {catalog_name}")

    if not excel_path.exists():
        raise FileNotFoundError(
            f"Excel file not found: {excel_path}"
        )

    for sheet_name in SHEETS:

        df = pd.read_excel(
            excel_path,
            sheet_name=sheet_name
        )

        df = clean_column_names(df)
        df = clean_text_columns(df)
        df = normalize_ids(df)
        df = normalize_country_codes(df)
        df = parse_dates(df)

        # Preserve source catalog information
        df["source_catalog"] = catalog_name

        table_name = f"{catalog_name}_{sheet_name}"

        all_tables[table_name] = df

        # Save cleaned CSV
        csv_path = PROCESSED_DIR / f"{table_name}.csv"

        df.to_csv(
            csv_path,
            index=False,
            encoding="utf-8"
        )

        print(
            f"{table_name}: "
            f"{len(df)} rows, "
            f"{len(df.columns)} columns"
        )


# --------------------------------------------------
# Store all cleaned tables in SQLite
# --------------------------------------------------
with sqlite3.connect(DATABASE_PATH) as connection:

    for table_name, df in all_tables.items():

        df.to_sql(
            table_name,
            connection,
            if_exists="replace",
            index=False
        )

print("\n--------------------------------")
print("DATA PREPARATION COMPLETED")
print(f"SQLite database: {DATABASE_PATH}")
print(f"Cleaned CSV files: {PROCESSED_DIR}")
print("--------------------------------")
