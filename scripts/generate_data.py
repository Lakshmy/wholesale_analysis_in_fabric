"""
Generate wholesale pilot CSV data for Microsoft Fabric Lakehouse.
Outputs 5 CSV files into ../sample_data/

Scale:
  - 100,000 products
  - 10,000  branches
  - 150,000 customers
  - 50      banner groups (scaled from 5)
  - ~1,000,000 fact_sales rows (realistic for wholesale)
"""

import csv
import os
import random
from datetime import datetime, timedelta

random.seed(42)

OUT_DIR = os.path.join(os.path.dirname(__file__), '..', 'sample_data')
os.makedirs(OUT_DIR, exist_ok=True)

# --- Configuration ---
NUM_PRODUCTS  = 100_000
NUM_BRANCHES  = 10_000
NUM_CUSTOMERS = 150_000
NUM_BANNERS   = 50        # scaled from 5 → 50
NUM_SALES     = 1_000_000 # ~10x products, realistic transaction volume

END_DATE   = datetime(2026, 3, 22)
START_DATE = END_DATE - timedelta(weeks=26)
DATE_RANGE = (END_DATE - START_DATE).days

# --- Suppliers (varied, Becker is ~20% of products) ---
SUPPLIERS = [
    'Becker', 'Arnott\'s', 'Smith\'s', 'Nestle', 'Cadbury',
    'Unilever', 'Kraft', 'Kellogg\'s', 'Sanitarium', 'Mars',
    'PepsiCo', 'Coca-Cola', 'Lion', 'Fonterra', 'Parmalat',
]

PRODUCT_TYPES = [
    'Premium Crackers', 'Cheese Bites', 'Rice Snacks', 'Multigrain Thins',
    'Corn Chips', 'Salted Pretzels', 'Veggie Crisps', 'Water Crackers',
    'Savoury Biscuits', 'Party Mix', 'Chocolate Bar', 'Muesli Bar',
    'Potato Chips', 'Popcorn', 'Trail Mix', 'Protein Balls',
    'Fruit Snacks', 'Nut Mix', 'Granola Clusters', 'Rice Cakes',
]

SIZES = ['100g', '125g', '150g', '175g', '200g', '250g', '300g', '400g', '500g', '1kg']

# --- Australian locations for branches ---
STATES = ['QLD', 'NSW', 'VIC', 'SA', 'WA', 'TAS', 'NT', 'ACT']
STATE_WEIGHTS = [0.25, 0.30, 0.20, 0.08, 0.10, 0.03, 0.02, 0.02]

TOWN_PREFIXES = [
    'North', 'South', 'East', 'West', 'Central', 'Upper', 'Lower', 'Mount', 'Lake', 'Port',
]
TOWN_BASES = [
    'Belcat', 'Fardell', 'Springfield', 'Toowoomba', 'Cairns', 'Goldcoast',
    'Sunshine', 'Richmond', 'Ashfield', 'Greendale', 'Oakville', 'Pinewood',
    'Riverstone', 'Brookfield', 'Claremont', 'Darlington', 'Ellsworth',
    'Fairview', 'Georgetown', 'Hillcrest', 'Ivanhoe', 'Junction',
    'Kensington', 'Lakewood', 'Moorland', 'Newtown', 'Parkdale',
]

LOCATION_TYPES = ['Retail', 'CSD']
LOCATION_WEIGHTS = [0.75, 0.25]  # 75% Retail, 25% CSD

# --- Customer names ---
CUSTOMER_PREFIXES = [
    "Campbell's", 'IGA', 'Metcash', 'Drakes', 'Foodland', 'FoodWorks',
    'SPAR', 'Ritchies', 'Friendly Grocer', 'NightOwl', 'On The Run',
    'Romeo\'s', 'Supabarn', 'Harris Farm', 'Thomas Dux',
]

# --- Banner groups (scaled to 50, ~10% Chevron) ---
BANNER_NAMES = [
    'Chevron', 'Woolworths', 'Coles', 'Metcash', 'Independent',
    'ALDI', 'Costco', 'IGA Distribution', 'Drakes Supply', 'Foodland Wholesale',
]


def write_csv(filename, headers, row_generator, total):
    path = os.path.join(OUT_DIR, filename)
    with open(path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        count = 0
        for row in row_generator:
            writer.writerow(row)
            count += 1
    size_mb = os.path.getsize(path) / (1024 * 1024)
    print(f'  {filename}: {count:,} rows ({size_mb:.1f} MB)')
    return path


# ============================================================
# 1. dim_product.csv — 100,000 rows
# ============================================================
print('Generating dim_product...')
product_codes = [f'PRD-{i:06d}' for i in range(1, NUM_PRODUCTS + 1)]

def gen_products():
    for code in product_codes:
        supplier = random.choice(SUPPLIERS)
        ptype = random.choice(PRODUCT_TYPES)
        size = random.choice(SIZES)
        yield (code, f'{supplier} {ptype} {size}', supplier)

write_csv('dim_product.csv',
          ['Product_Code', 'Product_Description', 'Supplier'],
          gen_products(), NUM_PRODUCTS)


# ============================================================
# 2. dim_branch.csv — 10,000 rows
# ============================================================
print('Generating dim_branch...')
branch_numbers = list(range(1, NUM_BRANCHES + 1))

def gen_branches():
    for num in branch_numbers:
        prefix = random.choice(TOWN_PREFIXES)
        base = random.choice(TOWN_BASES)
        name = f'{prefix} {base}'
        state = random.choices(STATES, weights=STATE_WEIGHTS, k=1)[0]
        loc_type = random.choices(LOCATION_TYPES, weights=LOCATION_WEIGHTS, k=1)[0]
        yield (num, name, state, loc_type)

write_csv('dim_branch.csv',
          ['Branch_Number', 'Branch_Name', 'State', 'Location_Type'],
          gen_branches(), NUM_BRANCHES)


# ============================================================
# 3. dim_customer.csv — 150,000 rows
# ============================================================
print('Generating dim_customer...')
customer_ids = [f'CUST-{i:06d}' for i in range(1, NUM_CUSTOMERS + 1)]

def gen_customers():
    for cid in customer_ids:
        prefix = random.choice(CUSTOMER_PREFIXES)
        suffix = random.randint(1, 99999)
        yield (cid, f'{prefix} #{suffix}')

write_csv('dim_customer.csv',
          ['Customer_ID', 'Customer_Name'],
          gen_customers(), NUM_CUSTOMERS)


# ============================================================
# 4. dim_banner_group.csv — 50 rows
# ============================================================
print('Generating dim_banner_group...')
banner_ids = [f'BG-{i:03d}' for i in range(1, NUM_BANNERS + 1)]

def gen_banners():
    for i, bid in enumerate(banner_ids):
        if i < len(BANNER_NAMES):
            name = BANNER_NAMES[i]
        else:
            name = f'Banner Group {i + 1}'
        # First 5 banners are Chevron-affiliated (~10%)
        chevron = i < 5
        yield (bid, name, chevron)

write_csv('dim_banner_group.csv',
          ['Banner_Group_ID', 'Banner_Group_Name', 'Chevron_Flag'],
          gen_banners(), NUM_BANNERS)


# ============================================================
# 5. fact_sales.csv — 1,000,000 rows
# ============================================================
print('Generating fact_sales (this may take a moment)...')

def gen_sales():
    for i in range(1, NUM_SALES + 1):
        sale_date = START_DATE + timedelta(days=random.randint(0, DATE_RANGE))
        yield (
            f'S-{i:07d}',
            sale_date.strftime('%Y-%m-%d'),
            random.choice(product_codes),
            random.choice(branch_numbers),
            random.choice(customer_ids),
            random.choice(banner_ids),
            random.randint(1, 1000),
        )

write_csv('fact_sales.csv',
          ['Sale_ID', 'Sale_Date', 'Product_Code', 'Branch_Number',
           'Customer_ID', 'Banner_Group_ID', 'Cases_Sold'],
          gen_sales(), NUM_SALES)


# ============================================================
# Summary
# ============================================================
print('\n✅ All CSV files generated in:', os.path.abspath(OUT_DIR))
print(f'   dim_product.csv      : {NUM_PRODUCTS:>10,} rows')
print(f'   dim_branch.csv       : {NUM_BRANCHES:>10,} rows')
print(f'   dim_customer.csv     : {NUM_CUSTOMERS:>10,} rows')
print(f'   dim_banner_group.csv : {NUM_BANNERS:>10,} rows')
print(f'   fact_sales.csv       : {NUM_SALES:>10,} rows')
