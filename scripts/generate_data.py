"""
FMCG Dataset Generator
======================
Generates a realistic, intentionally messy retail/FMCG dataset
into data/fmcg.db for use with DuckDB.

Intentional data quality issues baked in:
  - ~0.3% duplicate transactions (POS resend bug)
  - ~0.1% ghost transactions referencing non-existent store STR-999
  - ~0.05% negative unit prices (data entry error)
  - ~2% of sales of discontinued products still appearing
  - 1 store with USD currency instead of CAD (STR-014)
  - 1 store with NULL province (STR-015)
  - ~1% of inventory snapshots with negative units_on_hand (WMS bug)
  - ~2% of promotions with end_date before start_date
"""

import duckdb
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "data" / "fmcg.db"
DB_PATH.parent.mkdir(exist_ok=True)

# remove old db if exists
if DB_PATH.exists():
    DB_PATH.unlink()

con = duckdb.connect(str(DB_PATH))

# ─────────────────────────────────────────────────────────
# REFERENCE TABLES
# ─────────────────────────────────────────────────────────

print("Building reference tables...")

con.execute("""
CREATE TABLE dim_categories AS
SELECT * FROM (VALUES
  (1,'Beverages'),
  (2,'Snacks'),
  (3,'Dairy'),
  (4,'Personal Care'),
  (5,'Household Cleaning'),
  (6,'Frozen Foods'),
  (7,'Bakery'),
  (8,'Confectionery')
) t(category_id, category_name)
""")

con.execute("""
CREATE TABLE dim_suppliers AS
SELECT * FROM (VALUES
  ('SUP-001','Maple Beverages Co',   'Canada',  14, 0.95),
  ('SUP-002','Great Lakes Foods',    'Canada',  10, 0.88),
  ('SUP-003','Pacific Dairy Inc',    'Canada',   7, 0.92),
  ('SUP-004','Nordic Personal Care', 'Sweden',  21, 0.85),
  ('SUP-005','CleanHome Ltd',        'Germany', 28, 0.90),
  ('SUP-006','FrozenPro Inc',        'Canada',   5, 0.87),
  ('SUP-007','Artisan Bakers Guild', 'Canada',   3, 0.78),
  ('SUP-008','Sweet Things Co',      'Belgium', 18, 0.91)
) t(supplier_id, supplier_name, country, lead_time_days, reliability_score)
""")

con.execute("""
CREATE TABLE dim_products AS
SELECT * FROM (VALUES
  ('SKU-0001','Cola 330ml',            1,'SUP-001',0.35,1.29,'2018-01-01'::DATE, NULL::DATE),
  ('SKU-0002','Diet Cola 330ml',       1,'SUP-001',0.35,1.29,'2018-01-01'::DATE, NULL::DATE),
  ('SKU-0003','Orange Juice 1L',       1,'SUP-001',0.90,2.99,'2019-03-15'::DATE, NULL::DATE),
  ('SKU-0004','Energy Drink 250ml',    1,'SUP-001',0.55,2.49,'2020-06-01'::DATE, NULL::DATE),
  ('SKU-0005','Sparkling Water 500ml', 1,'SUP-001',0.20,0.99,'2018-01-01'::DATE, NULL::DATE),
  ('SKU-0006','Potato Chips 150g',     2,'SUP-002',0.45,1.99,'2018-01-01'::DATE, NULL::DATE),
  ('SKU-0007','Tortilla Chips 200g',   2,'SUP-002',0.50,2.29,'2019-01-01'::DATE, NULL::DATE),
  ('SKU-0008','Popcorn 100g',          2,'SUP-002',0.30,1.49,'2021-02-01'::DATE, NULL::DATE),
  ('SKU-0009','Pretzel Sticks 250g',   2,'SUP-002',0.40,1.79,'2018-06-01'::DATE,'2023-06-01'::DATE),
  ('SKU-0010','Whole Milk 2L',         3,'SUP-003',1.10,2.49,'2018-01-01'::DATE, NULL::DATE),
  ('SKU-0011','Greek Yogurt 500g',     3,'SUP-003',0.80,2.99,'2019-04-01'::DATE, NULL::DATE),
  ('SKU-0012','Cheddar Cheese 400g',   3,'SUP-003',1.50,4.49,'2018-01-01'::DATE, NULL::DATE),
  ('SKU-0013','Butter 250g',           3,'SUP-003',1.20,3.29,'2018-01-01'::DATE, NULL::DATE),
  ('SKU-0014','Shampoo 300ml',         4,'SUP-004',0.90,4.99,'2020-01-01'::DATE, NULL::DATE),
  ('SKU-0015','Conditioner 300ml',     4,'SUP-004',0.95,4.99,'2020-01-01'::DATE, NULL::DATE),
  ('SKU-0016','Body Wash 500ml',       4,'SUP-004',1.10,5.49,'2020-03-01'::DATE, NULL::DATE),
  ('SKU-0017','Toothpaste 100g',       4,'SUP-004',0.60,2.99,'2018-01-01'::DATE, NULL::DATE),
  ('SKU-0018','Laundry Detergent 1kg', 5,'SUP-005',1.80,7.99,'2018-01-01'::DATE, NULL::DATE),
  ('SKU-0019','Dish Soap 500ml',       5,'SUP-005',0.70,2.49,'2018-01-01'::DATE, NULL::DATE),
  ('SKU-0020','Surface Cleaner 750ml', 5,'SUP-005',0.85,3.49,'2019-06-01'::DATE, NULL::DATE),
  ('SKU-0021','Frozen Pizza 400g',     6,'SUP-006',1.60,4.99,'2018-01-01'::DATE, NULL::DATE),
  ('SKU-0022','Frozen Peas 500g',      6,'SUP-006',0.70,1.99,'2018-01-01'::DATE, NULL::DATE),
  ('SKU-0023','Ice Cream 1L',          6,'SUP-006',1.40,4.49,'2018-01-01'::DATE, NULL::DATE),
  ('SKU-0024','Sourdough Bread 800g',  7,'SUP-007',1.00,3.29,'2021-01-01'::DATE, NULL::DATE),
  ('SKU-0025','Croissants 4pk',        7,'SUP-007',0.90,2.99,'2021-01-01'::DATE, NULL::DATE),
  ('SKU-0026','Chocolate Bar 100g',    8,'SUP-008',0.55,1.99,'2018-01-01'::DATE, NULL::DATE),
  ('SKU-0027','Gummy Bears 200g',      8,'SUP-008',0.40,1.79,'2018-01-01'::DATE, NULL::DATE),
  ('SKU-0028','Dark Chocolate 85g',    8,'SUP-008',0.70,2.49,'2019-09-01'::DATE, NULL::DATE)
) t(sku, product_name, category_id, supplier_id, unit_cost, list_price, launch_date, discontinued_date)
""")

con.execute("""
CREATE TABLE dim_stores AS
SELECT * FROM (VALUES
  ('STR-001','Downtown Grocery',         'grocery',     'Toronto',     'ON', 'CAD','2015-03-01'::DATE),
  ('STR-002','Westside Market',          'grocery',     'Toronto',     'ON', 'CAD','2016-07-15'::DATE),
  ('STR-003','North End Fresh',          'grocery',     'Ottawa',      'ON', 'CAD','2017-02-01'::DATE),
  ('STR-004','Mile End Market',          'grocery',     'Montreal',    'QC', 'CAD','2015-11-01'::DATE),
  ('STR-005','Plaza Alimentation',       'grocery',     'Quebec City', 'QC', 'CAD','2018-04-01'::DATE),
  ('STR-006','Vancouver Green',          'grocery',     'Vancouver',   'BC', 'CAD','2016-09-01'::DATE),
  ('STR-007','Robson Street Store',      'grocery',     'Vancouver',   'BC', 'CAD','2019-01-01'::DATE),
  ('STR-008','Calgary Central',          'grocery',     'Calgary',     'AB', 'CAD','2017-05-01'::DATE),
  ('STR-009','Convenience Plus King St', 'convenience', 'Toronto',     'ON', 'CAD','2018-01-01'::DATE),
  ('STR-010','Convenience Plus Bloor',   'convenience', 'Toronto',     'ON', 'CAD','2019-06-01'::DATE),
  ('STR-011','Quick Stop Montreal',      'convenience', 'Montreal',    'QC', 'CAD','2020-01-01'::DATE),
  ('STR-012','Corner Store Vancouver',   'convenience', 'Vancouver',   'BC', 'CAD','2018-08-01'::DATE),
  ('STR-013','Online Store CA',          'ecommerce',   'N/A',         'ON', 'CAD','2020-03-01'::DATE),
  ('STR-014','Border Town Market',       'grocery',     'Windsor',     'ON', 'USD','2021-01-01'::DATE),
  ('STR-015','New Franchise Pilot',      'grocery',     'Winnipeg',    NULL, 'CAD','2023-06-01'::DATE)
) t(store_id, store_name, channel, city, province, currency, opened_date)
""")

print("  ✓ dim_categories, dim_suppliers, dim_products, dim_stores")

# ─────────────────────────────────────────────────────────
# TRANSACTIONS  (~300k rows, 2022-2024)
# ─────────────────────────────────────────────────────────

print("Generating transactions (~300k rows)...")

con.execute("""
CREATE TABLE raw_transactions AS
WITH

-- 1. date spine
dates AS (
  SELECT unnest(
    range(DATE '2022-01-01', DATE '2025-01-01', INTERVAL '1 day')
  ) AS txn_date
),

-- 2. transactions-per-store-per-day count
date_store AS (
  SELECT
    d.txn_date,
    s.store_id,
    s.channel,
    s.currency,
    GREATEST(3, CAST(
      CASE s.channel
        WHEN 'grocery'     THEN 30
        WHEN 'convenience' THEN 10
        ELSE 20
      END
      * (1.0
         + 0.50 * (EXTRACT(MONTH FROM d.txn_date) IN (11,12))::INT
         + 0.20 * (EXTRACT(MONTH FROM d.txn_date) IN (6,7,8))::INT
         - 0.10 * (EXTRACT(MONTH FROM d.txn_date) IN (1,2))::INT
         + 0.15 * (EXTRACT(DOW   FROM d.txn_date) IN (0,6))::INT
        )
      * (0.85 + random() * 0.30)
    AS INT)) AS n_txns
  FROM dates d
  CROSS JOIN dim_stores s
),

-- 3. expand to one row per transaction
expanded AS (
  SELECT
    ds.txn_date,
    ds.store_id,
    ds.channel,
    ds.currency,
    'SKU-' || LPAD(CAST(1 + CAST(random()*27 AS INT) AS VARCHAR), 4, '0') AS sku,
    CAST(7  + random()*14 AS INT) AS hr,
    CAST(0  + random()*59 AS INT) AS mn,
    CAST(0  + random()*59 AS INT) AS sc,
    random() AS ra,
    random() AS rb,
    random() AS rc,
    random() AS rd,
    ROW_NUMBER() OVER () AS rn
  FROM date_store ds
  JOIN (SELECT unnest(range(1, 50)) AS i) nums ON nums.i <= ds.n_txns
),

-- 4. join product, compute price & quantity
with_product AS (
  SELECT
    e.*,
    p.list_price,
    p.unit_cost,
    p.discontinued_date,
    ROUND(p.list_price * (0.95 + e.rb * 0.10), 2) AS base_price,
    CASE
      WHEN e.channel = 'ecommerce'
        THEN CASE WHEN e.rc < 0.35 THEN 1
                  WHEN e.rc < 0.60 THEN 2
                  WHEN e.rc < 0.78 THEN 3
                  WHEN e.rc < 0.90 THEN 6
                  ELSE 12 END
      ELSE CASE WHEN e.rc < 0.55 THEN 1
                WHEN e.rc < 0.78 THEN 2
                WHEN e.rc < 0.90 THEN 3
                ELSE 4 END
    END AS qty,
    CASE WHEN e.rd < 0.15
      THEN CASE WHEN e.rd < 0.03 THEN 0.05
                WHEN e.rd < 0.07 THEN 0.10
                WHEN e.rd < 0.10 THEN 0.15
                WHEN e.rd < 0.13 THEN 0.20
                ELSE 0.25 END
      ELSE 0.0
    END AS disc
  FROM expanded e
  JOIN dim_products p ON p.sku = e.sku
  -- filter discontinued (2% slip through — intentional data quality issue)
  WHERE p.discontinued_date IS NULL
     OR e.txn_date < p.discontinued_date
     OR e.ra < 0.02
),

-- 5. clean transactions
clean AS (
  SELECT
    'TXN-' || LPAD(CAST(rn AS VARCHAR), 8, '0')          AS transaction_id,
    store_id,
    sku,
    -- build timestamp from parts using interval arithmetic
    (txn_date::TIMESTAMP
      + (INTERVAL '1 hour'   * hr)
      + (INTERVAL '1 minute' * mn)
      + (INTERVAL '1 second' * sc)
    )                                                      AS transaction_ts,
    qty                                                    AS quantity,
    -- inject negative price in ~0.05% of rows (data entry error)
    CASE WHEN ra > 0.9995 THEN -base_price ELSE base_price END AS unit_price,
    disc                                                   AS discount_pct,
    currency,
    'POS_SYSTEM_V2'                                        AS source_system,
    (txn_date::TIMESTAMP
      + (INTERVAL '1 hour'   * hr)
      + (INTERVAL '1 minute' * (mn + 2))
      + (INTERVAL '1 second' * sc)
    )                                                      AS loaded_at
  FROM with_product
),

-- 6. duplicate ~0.3% of rows (POS resend bug)
dupes AS (
  SELECT
    transaction_id || '_DUP'              AS transaction_id,
    store_id, sku, transaction_ts, quantity, unit_price,
    discount_pct, currency, source_system,
    loaded_at + INTERVAL '3 minutes'      AS loaded_at
  FROM clean
  WHERE random() < 0.003
),

-- 7. ghost rows — valid data but orphaned store STR-999
ghosts AS (
  SELECT
    'TXN-GHOST-' || LPAD(CAST(ROW_NUMBER() OVER () AS VARCHAR), 6, '0') AS transaction_id,
    'STR-999'    AS store_id,
    sku, transaction_ts, quantity, unit_price,
    0.0          AS discount_pct,
    'CAD'        AS currency,
    'POS_SYSTEM_V1' AS source_system,
    loaded_at
  FROM clean
  WHERE random() < 0.001
)

SELECT * FROM clean
UNION ALL SELECT * FROM dupes
UNION ALL SELECT * FROM ghosts
""")

n = con.execute("SELECT COUNT(*) FROM raw_transactions").fetchone()[0]
print(f"  ✓ raw_transactions: {n:,} rows")

# ─────────────────────────────────────────────────────────
# INVENTORY SNAPSHOTS  (weekly, all stores × all SKUs)
# ─────────────────────────────────────────────────────────

print("Generating inventory snapshots...")

con.execute("""
CREATE TABLE raw_inventory_snapshots AS
SELECT
  'INV-' || LPAD(CAST(ROW_NUMBER() OVER () AS VARCHAR), 7, '0') AS snapshot_id,
  s.store_id,
  p.sku,
  snap_date::DATE                                                 AS snapshot_date,
  -- ~1% negative units (WMS bug)
  CASE WHEN random() < 0.01
       THEN -CAST(random() * 5 AS INT)
       ELSE  CAST(20 + random() * 180 AS INT)
  END                                                             AS units_on_hand,
  CASE WHEN random() < 0.30
       THEN CAST(random() * 50 AS INT)
       ELSE 0
  END                                                             AS units_on_order,
  CAST(10 + random() * 20 AS INT)                                AS reorder_point,
  'WMS_SYSTEM'                                                    AS source_system
FROM (
  SELECT unnest(
    range(DATE '2022-01-01', DATE '2025-01-01', INTERVAL '7 days')
  ) AS snap_date
) w
CROSS JOIN dim_stores  s
CROSS JOIN dim_products p
""")

n = con.execute("SELECT COUNT(*) FROM raw_inventory_snapshots").fetchone()[0]
print(f"  ✓ raw_inventory_snapshots: {n:,} rows")

# ─────────────────────────────────────────────────────────
# PROMOTIONS  (quarterly waves, 2022–2024)
# ─────────────────────────────────────────────────────────

print("Generating promotions...")

con.execute("""
CREATE TABLE raw_promotions AS
WITH

waves AS (
  SELECT * FROM (VALUES
    (2022,1,DATE'2022-01-15',DATE'2022-02-12'),
    (2022,2,DATE'2022-04-01',DATE'2022-04-28'),
    (2022,3,DATE'2022-07-01',DATE'2022-07-28'),
    (2022,4,DATE'2022-10-15',DATE'2022-11-12'),
    (2023,1,DATE'2023-01-15',DATE'2023-02-12'),
    (2023,2,DATE'2023-04-01',DATE'2023-04-28'),
    (2023,3,DATE'2023-07-01',DATE'2023-07-28'),
    (2023,4,DATE'2023-10-15',DATE'2023-11-12'),
    (2024,1,DATE'2024-01-15',DATE'2024-02-12'),
    (2024,2,DATE'2024-04-01',DATE'2024-04-28'),
    (2024,3,DATE'2024-07-01',DATE'2024-07-28'),
    (2024,4,DATE'2024-10-15',DATE'2024-11-12')
  ) t(yr, qtr, wave_start, wave_end)
),

base AS (
  SELECT
    ROW_NUMBER() OVER ()  AS rn,
    w.yr, w.qtr,
    w.wave_start, w.wave_end,
    p.sku,
    s.store_id,
    random()              AS r1,
    random()              AS r2
  FROM waves w
  CROSS JOIN dim_products p
  CROSS JOIN dim_stores   s
  WHERE random() < 0.35
)

SELECT
  'PRM-' || LPAD(CAST(rn AS VARCHAR), 5, '0')               AS promo_id,
  sku,
  store_id,
  CAST(yr AS VARCHAR) || ' Q' || CAST(qtr AS VARCHAR) || ' Wave' AS promo_name,
  -- ~2% have end_date before start_date (data entry error)
  CASE WHEN r1 < 0.02 THEN wave_end   ELSE wave_start END   AS start_date,
  CASE WHEN r1 < 0.02 THEN wave_start ELSE wave_end   END   AS end_date,
  ROUND(0.10 + r2 * 0.20, 2)                                AS discount_pct,
  CASE WHEN r2 < 0.30 THEN 'TPR'
       WHEN r2 < 0.50 THEN 'BOGO'
       WHEN r2 < 0.70 THEN 'MultiPack'
       WHEN r2 < 0.90 THEN 'Seasonal'
       ELSE 'Clearance'
  END                                                        AS promo_type
FROM base
""")

n = con.execute("SELECT COUNT(*) FROM raw_promotions").fetchone()[0]
print(f"  ✓ raw_promotions: {n:,} rows")

# ─────────────────────────────────────────────────────────
# SUMMARY
# ─────────────────────────────────────────────────────────

print("")
print("═" * 50)
print("  FMCG dataset ready")
print("═" * 50)
tables = [
    "dim_categories", "dim_suppliers", "dim_products", "dim_stores",
    "raw_transactions", "raw_inventory_snapshots", "raw_promotions"
]
for t in tables:
    n = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    print(f"  {t:<35} {n:>10,}")
print("═" * 50)
print(f"  Saved to: {DB_PATH}")
print("")

con.close()