
from pathlib import Path
import pandas as pd

DATA_FOLDER = Path("data/raw")

def normalize(series):
    return (
        series.astype("string")
        .str.strip()
        .str.upper()
        .replace("", pd.NA)
    )

def make_key(df, columns):
    result = df[columns].copy()

    for column in columns:
        result[column] = normalize(result[column])

    # Rows with missing key components cannot be matched reliably.
    result = result.dropna(subset=columns)

    return result

def compare_sheets(left, right, key_columns, left_name, right_name):

    left_keys = make_key(left, key_columns)
    right_keys = make_key(right, key_columns)

    left_unique = left_keys.drop_duplicates()
    right_unique = right_keys.drop_duplicates()

    left_index = pd.MultiIndex.from_frame(left_unique)
    right_index = pd.MultiIndex.from_frame(right_unique)

    left_only = left_index.difference(right_index)
    right_only = right_index.difference(left_index)

    print("\n" + "-" * 75)
    print(f"{left_name}  ↔  {right_name}")
    print("Join columns:", key_columns)

    print("Unique keys in left:", len(left_unique))
    print("Unique keys in right:", len(right_unique))
    print("Keys only in left:", len(left_only))
    print("Keys only in right:", len(right_only))

    if len(left_only):
        print("\nSample keys only in left:")
        print(list(left_only[:10]))

    if len(right_only):
        print("\nSample keys only in right:")
        print(list(right_only[:10]))


for file_path in DATA_FOLDER.glob("*.xlsx"):

    print("\n" + "=" * 80)
    print("WORKBOOK:", file_path.name)
    print("=" * 80)

    products = pd.read_excel(file_path, sheet_name="products")
    sales = pd.read_excel(file_path, sheet_name="where_we_sell")
    validity = pd.read_excel(
        file_path,
        sheet_name="product_validity"
    )
    prices = pd.read_excel(file_path, sheet_name="price_list")

    # Test product-option relationships.
    compare_sheets(
        products,
        sales,
        ["product_id", "option_id"],
        "products",
        "where_we_sell"
    )

    compare_sheets(
        products,
        validity,
        ["product_id", "option_id"],
        "products",
        "product_validity"
    )

    compare_sheets(
        sales,
        validity,
        ["product_id", "option_id"],
        "where_we_sell",
        "product_validity"
    )

   
    # --------------------------------------------------
    # Price ↔ Sales country relationship
    # --------------------------------------------------

    print("\nPRICE ↔ SALES COUNTRY CHECK")

    # where_we_sell does not contain business_unit.
    # Derive it through the products sheet using
    # product_id + option_id.

    product_mapping = products[
        ["product_id", "option_id", "business_unit"]
    ].copy()

    sales_mapping = sales[
        [
            "product_id",
            "option_id",
            "quotable_countries",
            "has_price",
        ]
    ].copy()

    # Normalize identifiers
    for column in ["product_id", "option_id"]:
        product_mapping[column] = normalize(
            product_mapping[column]
        )

        sales_mapping[column] = normalize(
            sales_mapping[column]
        )

    product_mapping["business_unit"] = normalize(
        product_mapping["business_unit"]
    )

    # Remove rows with incomplete join identifiers
    product_mapping = product_mapping.dropna(
        subset=["product_id", "option_id"]
    )

    sales_mapping = sales_mapping.dropna(
        subset=["product_id", "option_id"]
    )

    # Identify whether product-option maps to
    # exactly one business unit.
    option_mapping = (
        product_mapping[
            ["product_id", "option_id", "business_unit"]
        ]
        .drop_duplicates()
    )

    mapping_counts = option_mapping.groupby(
        ["product_id", "option_id"]
    )["business_unit"].nunique()

    ambiguous_mapping = mapping_counts[
        mapping_counts > 1
    ]

    print(
        "Product-option combinations mapped to "
        "multiple business units:",
        len(ambiguous_mapping)
    )

    # Join sales records to product business units
    sales_with_bu = sales_mapping.merge(
        option_mapping,
        on=["product_id", "option_id"],
        how="left",
    )

    unmatched_sales = sales_with_bu[
        sales_with_bu["business_unit"].isna()
    ]

    print(
        "Sales rows without business-unit mapping:",
        len(unmatched_sales)
    )

    # Build sales option-country combinations
    sales_country_pairs = set()

    for _, row in sales_with_bu.iterrows():

        if pd.isna(row["business_unit"]):
            continue

        countries = row["quotable_countries"]

        if pd.isna(countries):
            continue

        for country in str(countries).split(";"):

            country = country.strip().upper()

            if country:
                sales_country_pairs.add(
                    (
                        row["option_id"],
                        row["business_unit"],
                        country,
                    )
                )

    # Build price option-country combinations
    price_keys = make_key(
        prices,
        ["option_id", "business_unit", "country"]
    )

    price_country_pairs = set(
        map(
            tuple,
            price_keys[
                ["option_id", "business_unit", "country"]
            ].to_numpy()
        )
    )

    matched = sales_country_pairs & price_country_pairs

    print(
        "Sales option-country combinations:",
        len(sales_country_pairs)
    )

    print(
        "Price option-country combinations:",
        len(price_country_pairs)
    )

    print("Matching combinations:", len(matched))

    print(
        "Sales combinations without price:",
        len(sales_country_pairs - price_country_pairs)
    )

    print(
        "Price combinations outside sales countries:",
        len(price_country_pairs - sales_country_pairs)
    )

print("\nJOIN COVERAGE CHECK COMPLETED")
