
from pathlib import Path
import pandas as pd

# --------------------------------------------------
# Configuration
# --------------------------------------------------

DATA_FOLDER = Path("data/raw")

SHEETS = [
    "products",
    "where_we_sell",
    "product_validity",
    "price_list",
    "third_party_parts",
]

# --------------------------------------------------
# Helper functions
# --------------------------------------------------

def normalize_key(series):
    """Normalize identifiers for comparison without changing source data."""
    return (
        series.astype("string")
        .str.strip()
        .str.upper()
        .replace("", pd.NA)
    )


def print_section(title):
    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)


def check_key(df, columns, label):
    """Check missing values and uniqueness for candidate keys."""

    missing_columns = [
        column for column in columns
        if column not in df.columns
    ]

    if missing_columns:
        print(f"{label}: Missing columns {missing_columns}")
        return

    key_df = df[columns].copy()

    for column in columns:
        key_df[column] = normalize_key(key_df[column])

    missing_key_rows = key_df.isna().any(axis=1).sum()
    duplicate_key_rows = key_df.duplicated(
        keep=False
    ).sum()

    print(f"\n{label}")
    print("Key columns:", columns)
    print("Rows with missing key:", missing_key_rows)
    print("Rows involved in duplicate keys:", duplicate_key_rows)

    if duplicate_key_rows:
        print("Sample duplicate keys:")
        print(
            key_df[key_df.duplicated(keep=False)]
            .head(10)
            .to_string(index=False)
        )


# --------------------------------------------------
# Load workbooks
# --------------------------------------------------

excel_files = list(DATA_FOLDER.glob("*.xlsx"))

if not excel_files:
    raise FileNotFoundError(
        f"No Excel workbooks found in {DATA_FOLDER}"
    )

workbooks = {}

for file_path in excel_files:
    print_section(f"WORKBOOK: {file_path.name}")

    workbook_data = {}

    for sheet_name in SHEETS:
        try:
            df = pd.read_excel(
                file_path,
                sheet_name=sheet_name
            )
            workbook_data[sheet_name] = df

        except ValueError:
            print(f"Sheet not found: {sheet_name}")

    workbooks[file_path.name] = workbook_data


# --------------------------------------------------
# Profile each workbook
# --------------------------------------------------

for workbook_name, data in workbooks.items():

    print_section(f"DATA QUALITY: {workbook_name}")

    products = data.get("products", pd.DataFrame())
    prices = data.get("price_list", pd.DataFrame())
    parts = data.get("third_party_parts", pd.DataFrame())
    validity = data.get("product_validity", pd.DataFrame())
    sales = data.get("where_we_sell", pd.DataFrame())

    # Candidate key checks
    check_key(
        products,
        ["product_id"],
        "Product ID uniqueness"
    )

    check_key(
        products,
        ["option_id"],
        "Option ID uniqueness"
    )

    check_key(
        prices,
        ["option_id", "business_unit", "country"],
        "Candidate price key uniqueness"
    )

    # --------------------------------------------------
    # Price-to-product relationship
    # --------------------------------------------------

    if (
        "option_id" in products.columns
        and "option_id" in prices.columns
    ):

        product_options = normalize_key(
            products["option_id"]
        ).dropna()

        price_options = normalize_key(
            prices["option_id"]
        ).dropna()

        unmatched_prices = price_options[
            ~price_options.isin(product_options)
        ]

        unmatched_products = product_options[
            ~product_options.isin(price_options)
        ]

        print("\nPRICE ↔ PRODUCT OPTION RELATIONSHIP")
        print("Price rows:", len(prices))
        print("Unique price option IDs:", price_options.nunique())
        print("Price option IDs without product match:",
              unmatched_prices.nunique())
        print("Product option IDs without price match:",
              unmatched_products.nunique())

        if not unmatched_prices.empty:
            print("Sample unmatched price option IDs:")
            print(unmatched_prices.drop_duplicates().head(10).tolist())

    # --------------------------------------------------
    # Third-party parts relationship
    # --------------------------------------------------

    if (
        "linked_product_id" in parts.columns
        and "product_id" in products.columns
    ):

        linked_ids = normalize_key(
            parts["linked_product_id"]
        ).dropna()

        product_ids = normalize_key(
            products["product_id"]
        ).dropna()

        unmatched_parts = linked_ids[
            ~linked_ids.isin(product_ids)
        ]

        print("\nTHIRD-PARTY PARTS ↔ PRODUCTS")
        print("Third-party part rows:", len(parts))
        print("Unmatched linked product IDs:",
              unmatched_parts.nunique())

        if not unmatched_parts.empty:
            print("Sample unmatched IDs:")
            print(unmatched_parts.drop_duplicates().head(10).tolist())

    # --------------------------------------------------
    # Missing values and placeholders
    # --------------------------------------------------

    print("\nMISSING VALUES BY SHEET")

    for sheet_name, df in data.items():

        print(f"\nSheet: {sheet_name}")

        missing = df.isna().sum()
        missing = missing[missing > 0]

        if missing.empty:
            print("No pandas-detected missing values.")
        else:
            print(missing.sort_values(ascending=False))

        # Detect common text placeholders
        text_columns = df.select_dtypes(
            include=["object", "string"]
        ).columns

        for column in text_columns:

            values = df[column].astype("string").str.strip()

            placeholder_count = values.str.upper().isin(
                ["N/A", "NA", "NULL", "NONE", "-", "UNKNOWN"]
            ).sum()

            if placeholder_count:
                print(
                    f"Placeholder values in {column}: "
                    f"{placeholder_count}"
                )

    # --------------------------------------------------
    # Date anomaly checks
    # --------------------------------------------------

    if (
        "valid_from" in validity.columns
        and "valid_to" in validity.columns
    ):

        start_dates = pd.to_datetime(
            validity["valid_from"],
            errors="coerce"
        )

        end_dates = pd.to_datetime(
            validity["valid_to"],
            errors="coerce"
        )

        invalid_intervals = (
            start_dates.notna()
            & end_dates.notna()
            & (start_dates > end_dates)
        )

        print("\nPRODUCT VALIDITY DATE CHECK")
        print("Invalid date intervals:",
              invalid_intervals.sum())

        if invalid_intervals.any():
            print(
                validity.loc[
                    invalid_intervals
                ].head(10).to_string(index=False)
            )

    # --------------------------------------------------
    # Price status summary
    # --------------------------------------------------

    if "price_status" in prices.columns:

        print("\nPRICE STATUS DISTRIBUTION")

        print(
            prices["price_status"]
            .value_counts(dropna=False)
            .to_string()
        )

    # --------------------------------------------------
    # Sales availability summary
    # --------------------------------------------------

    if "has_price" in sales.columns:

        print("\nHAS_PRICE DISTRIBUTION")

        print(
            sales["has_price"]
            .value_counts(dropna=False)
            .to_string()
        )


print_section("RELATIONSHIP PROFILING COMPLETED")
