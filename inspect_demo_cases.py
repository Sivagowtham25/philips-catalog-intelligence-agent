
from pathlib import Path
import pandas as pd

DATA_FOLDER = Path("data/raw")

TODAY = pd.Timestamp.today().normalize()


def show(title, df):
    print("\n" + "=" * 75)
    print(title)
    print("=" * 75)

    if df.empty:
        print("No matching records found.")
    else:
        print(df.to_string(index=False))


for file_path in DATA_FOLDER.glob("*.xlsx"):

    print("\n\nWORKBOOK:", file_path.name)

    products = pd.read_excel(file_path, sheet_name="products")
    sales = pd.read_excel(file_path, sheet_name="where_we_sell")
    validity = pd.read_excel(
        file_path,
        sheet_name="product_validity"
    )
    prices = pd.read_excel(file_path, sheet_name="price_list")

    # Normalize identifiers for matching
    for df, columns in [
        (products, ["product_id", "option_id"]),
        (sales, ["product_id", "option_id"]),
        (validity, ["product_id", "option_id"]),
        (prices, ["option_id", "country"]),
    ]:
        for column in columns:
            if column in df.columns:
                df[column] = (
                    df[column]
                    .astype("string")
                    .str.strip()
                    .str.upper()
                )

    # --------------------------------------------------
    # Case 1: Denmark price check for EO-10001
    # --------------------------------------------------

    show(
        "CASE 1 - PRICE RECORD FOR EO-10001 IN DENMARK",
        prices[
            (prices["option_id"] == "EO-10001")
            & (prices["country"] == "DK")
        ]
    )

    show(
        "CASE 1 - SALES RECORDS FOR EO-10001",
        sales[sales["option_id"] == "EO-10001"]
    )

    # --------------------------------------------------
    # Case 2: Export-control product EP-1023
    # --------------------------------------------------

    show(
        "CASE 2 - PRODUCT EP-1023",
        products[products["product_id"] == "EP-1023"]
    )

    show(
        "CASE 2 - VALIDITY FOR EP-1023",
        validity[validity["product_id"] == "EP-1023"]
    )

    # --------------------------------------------------
    # Case 3: Expired products still marked for sale
    # --------------------------------------------------

    validity["valid_to"] = pd.to_datetime(
        validity["valid_to"],
        errors="coerce"
    )

    expired = validity[
        validity["valid_to"].notna()
        & (validity["valid_to"] < TODAY)
    ]

    expired_keys = expired[
        ["product_id", "option_id"]
    ].drop_duplicates()

    expired_sales = sales.merge(
        expired_keys,
        on=["product_id", "option_id"],
        how="inner"
    )

    show(
        "CASE 3 - EXPIRED OPTIONS WITH SALES RECORDS",
        expired_sales[
            [
                "product_id",
                "product_name",
                "option_id",
                "has_price",
                "valid_from",
                "quotable_countries",
            ]
        ].head(30)
    )

    print(
        "\nExpired option keys with sales records:",
        len(expired_keys.merge(
            sales[["product_id", "option_id"]].drop_duplicates(),
            on=["product_id", "option_id"],
            how="inner"
        ))
    )

    # --------------------------------------------------
    # Case 4: Price quality statuses
    # --------------------------------------------------

    show(
        "CASE 4 - MISSING OR STALE PRICE RECORDS",
        prices[
            prices["price_status"].isin(
                [
                    "Cost and list price missing",
                    "List price not refreshed",
                ]
            )
        ].head(20)
    )

print("\nDEMO CASE INSPECTION COMPLETED")
