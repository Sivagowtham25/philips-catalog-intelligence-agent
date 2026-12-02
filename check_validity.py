import sqlite3

connection = sqlite3.connect(
    "data/database/philips_catalog.db"
)

query = """
SELECT
    product_id,
    option_id,
    valid_from,
    valid_to
FROM electronics_product_validity
WHERE option_id = 'EO-10001';
"""

rows = connection.execute(query).fetchall()

for row in rows:
    print(row)

connection.close()