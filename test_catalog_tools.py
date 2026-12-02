
from src.tools.catalog_tools import (
    check_price_and_sales,
    search_product,
)

print("\n--- PRODUCT SEARCH ---")
print(search_product("EP-1023"))

print("\n--- EO-10001 PRICE CHECK: DENMARK ---")
result = check_price_and_sales("EO-10001", "DK")

print("Price records:")
for row in result["price_records"]:
    print(row)

print("\nSales records:")
for row in result["sales_records"]:
    print(row)
