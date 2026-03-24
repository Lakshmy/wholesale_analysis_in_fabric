# SAP Analysis Office to Microsoft Fabric — Pilot Demo Documentation

## 1. Background & Objective

### Business Problem
An account manager needed to determine whether a range of products (supplier: Becker) are **exclusive to Chevron** or also sold to other customers. This analysis was previously performed using **SAP Analysis Office (AO)** connected to wholesale data.

### Pilot Objective
Replicate the SAP AO workflow end-to-end in **Microsoft Fabric**, to test how the wholesale dataset can be ingested, modelled, and consumed in Power BI with **no feature loss** — and with the benefit of **Analyze in Excel** for analysts who prefer the Excel-based workflow.

---

## 2. SAP AO Workflow (Original)

The original workflow (demonstrated by Matt Siddell) followed these steps:

1. **Open a blank Excel workbook** and log into SAP Analysis Office using the wholesale dataset.
2. **Switch customer context** from IGA (default) to Campbell's.
3. **Set time window** to the last 26 weeks for a representative sales estimate.
4. **Select measure** — Cases Sold only.
5. **Apply background filter** — paste a list of product codes provided by the account manager.
6. **Filter by location** — Campbell's Fardell Queensland branches only; exclude CSD (C-Store) locations.
7. **Arrange dimensions** — Branch Name above Banner Group; use Repeat Members for full context on every row.
8. **Classify and analyse** — determine what percentage of each product's cases are sold to Chevron vs Non-Chevron.
9. **Pivot the output** — add Product Code, Product Description, and Branch to a pivot table to produce the final insight.

**Example output:** *"For this product in Belcat, 100% of sales go to Non-Chevron — so it's not exclusive."*

---

## 3. Solution Architecture (Microsoft Fabric)

```
┌─────────────────────────────────────────────────────────┐
│  Data Source                                            │
│  CSV files (pilot) / SAP BW/HANA connector (production)│
└──────────────────────┬──────────────────────────────────┘
                       ▼
┌─────────────────────────────────────────────────────────┐
│  Microsoft Fabric Lakehouse (wholesale_lakehouse)       │
│  ┌─────────────────────────────────────────────┐        │
│  │  Delta Tables:                              │        │
│  │  • fact_sales (1,000,000 rows)              │        │
│  │  • dim_product (100,000 rows)               │        │
│  │  • dim_branch (10,000 rows)                 │        │
│  │  • dim_customer (150,000 rows)              │        │
│  │  • dim_banner_group (50 rows)               │        │
│  └─────────────────────────────────────────────┘        │
│                       ▼                                 │
│  SQL Analytics Endpoint (auto-generated)                │
└──────────────────────┬──────────────────────────────────┘
                       ▼
┌─────────────────────────────────────────────────────────┐
│  Semantic Model — Direct Lake Mode                      │
│  • Star schema with 4 relationships                     │
│  • 5 DAX measures                                       │
└──────────────────────┬──────────────────────────────────┘
                       ▼
┌─────────────────────────────────────────────────────────┐
│  Power BI Report: Product Exclusivity Check             │
│  • 6 Slicers (Customer, Date, Supplier, Product,       │
│    State, Location Type)                                │
│  • 3 Cards (Total Cases, % Chevron, % Non-Chevron)     │
│  • 1 Matrix Visual (Product × Branch × Banner Group)   │
├─────────────────────────────────────────────────────────┤
│  Analyze in Excel                                       │
│  • Connected PivotTable on same semantic model          │
│  • Full pivot flexibility for analysts                  │
└─────────────────────────────────────────────────────────┘
```

---

## 4. Data Model — Star Schema

### Tables & Relationships

```
dim_product  ──(1:M)──▶  fact_sales   (on Product_Code)
dim_branch   ──(1:M)──▶  fact_sales   (on Branch_Number)
dim_customer ──(1:M)──▶  fact_sales   (on Customer_ID)
dim_banner_group ──(1:M)──▶ fact_sales (on Banner_Group_ID)
```

### Table Definitions

#### fact_sales (1,000,000 rows)
| Column | Type | Description |
|--------|------|-------------|
| Sale_ID | Text | Unique transaction identifier |
| Sale_Date | Date | Date of sale (last 26 weeks) |
| Product_Code | Text | FK → dim_product |
| Branch_Number | Integer | FK → dim_branch |
| Customer_ID | Text | FK → dim_customer |
| Banner_Group_ID | Text | FK → dim_banner_group |
| Cases_Sold | Integer | Number of cases sold (1–1000) |

#### dim_product (100,000 rows)
| Column | Type | Description |
|--------|------|-------------|
| Product_Code | Text | PK (e.g., PRD-000001) |
| Product_Description | Text | Full product name with size |
| Supplier | Text | Supplier name (15 suppliers; Becker is ~7%) |

#### dim_branch (10,000 rows)
| Column | Type | Description |
|--------|------|-------------|
| Branch_Number | Integer | PK (1–10000) |
| Branch_Name | Text | Branch location name |
| State | Text | Australian state (QLD, NSW, VIC, etc.) |
| Location_Type | Text | "Retail" (75%) or "CSD" (25%) |

#### dim_customer (150,000 rows)
| Column | Type | Description |
|--------|------|-------------|
| Customer_ID | Text | PK (e.g., CUST-000001) |
| Customer_Name | Text | Customer name with prefix |

#### dim_banner_group (50 rows)
| Column | Type | Description |
|--------|------|-------------|
| Banner_Group_ID | Text | PK (e.g., BG-001) |
| Banner_Group_Name | Text | Banner name (Chevron, Woolworths, etc.) |
| Chevron_Flag | Boolean | TRUE for first 5 (Chevron-affiliated), FALSE for rest |

---

## 5. Step-by-Step Implementation

### Phase 1: Fabric Workspace Setup
1. Provisioned a Fabric capacity (started with F8 scaled upto F64).
2. Created a workspace (e.g., `wholesale_sapao_ws`).

### Phase 2: Data Generation
1. Created a Python script (`scripts/generate_data.py`) to generate realistic wholesale data.
2. Generated 5 CSV files in the `sample_data/` folder:

| File | Rows | Size |
|------|------|------|
| fact_sales.csv | 1,000,000 | 58 MB |
| dim_product.csv | 100,000 | 4.4 MB |
| dim_customer.csv | 150,000 | 4.2 MB |
| dim_branch.csv | 10,000 | 0.3 MB |
| dim_banner_group.csv | 50 | <1 KB |

3. Script is reusable — edit `NUM_*` constants at the top and re-run to adjust scale.

### Phase 3: Data Ingestion
1. Created a **Lakehouse** (`wholesale_lakehouse`) in the workspace.
2. Uploaded the 5 CSV files to the Lakehouse **Files/** area.
3. Used **"Load to Tables"** (right-click each CSV) to create Delta tables.
   > Note: "Load to Tables" works for CSV/Parquet but NOT Excel files. For Excel, use a Fabric Notebook with PySpark.

### Phase 4: Semantic Model (Direct Lake)
1. Opened the **SQL analytics endpoint** from the Lakehouse.
2. Created a new semantic model (`Wholesale Model`) selecting all 5 tables.
3. Configured **4 relationships** (all Many-to-One, Single direction, Active):
   - fact_sales.Product_Code → dim_product.Product_Code
   - fact_sales.Branch_Number → dim_branch.Branch_Number
   - fact_sales.Customer_ID → dim_customer.Customer_ID
   - fact_sales.Banner_Group_ID → dim_banner_group.Banner_Group_ID
4. Created **5 DAX measures** on the fact_sales table:

```dax
Total Cases = SUM(fact_sales[Cases_Sold])

Chevron Cases = CALCULATE([Total Cases], dim_banner_group[Chevron_Flag] = TRUE)

Non-Chevron Cases = [Total Cases] - [Chevron Cases]

% Chevron = DIVIDE([Chevron Cases], [Total Cases], 0)

% Non-Chevron = DIVIDE([Non-Chevron Cases], [Total Cases], 0)
```

5. Formatted `% Chevron` and `% Non-Chevron` as **Percentage** in Measure tools.

#### Why Direct Lake?
- Default mode for Lakehouse semantic models — no extra config.
- No data duplication — reads Delta files directly from OneLake.
- No scheduled refresh needed.
- 1M rows is well within limits for F8 capacity
![alt text](image.png)
- For production (1B+ rows): use F128+ capacity, partition fact tables, run OPTIMIZE, and add aggregation tables.

### Phase 5: Power BI Report

#### Slicers (top of report page)
| # | Field | Slicer Type | Setting |
|---|-------|-------------|---------|
| 1 | `dim_customer[Customer_Name]` | Dropdown | Single select |
| 2 | `fact_sales[Sale_Date]` | Relative Date | Last 26 weeks |
| 3 | `dim_product[Supplier]` | Dropdown | Multi-select |
| 4 | `dim_product[Product_Code]` | List with Search | Multi-select |
| 5 | `dim_branch[State]` | Dropdown | Multi-select |
| 6 | `dim_branch[Location_Type]` | Dropdown | Select "Retail" to exclude CSD |

> **Slicers vs Filters:** Slicers are visible on the canvas for users to interact with. Filters are hidden in the Filter pane — use page-level filters for "set once" values like excluding CSD.

#### Cards (summary row)
| Card | Measure | Visual Type |
|------|---------|-------------|
| Card 1 | `Total Cases` | Card (new) — value only |
| Card 2 | `Chevron Cases` | Card (new) — value only |
| Card 3 | `Non-Chevron Cases` | Card (new) — value only |

> **Note:** Use **Card (new)** visual, not KPI. KPI requires Value + Trend + Target; Card only needs a Value.

#### Matrix Visual (main area)
| Well | Fields |
|------|--------|
| Rows | `Product_Code` → `Product_Description` → `Branch_Name` |
| Columns | `Banner_Group_Name` |
| Values | `Total Cases`, `% Chevron` |

Format settings:
- Row subtotals: On
- Column subtotals: On
- Stepped layout: On
- +/- expand/collapse icons: On

### Phase 6: Analyze in Excel
1. Opened the report in Power BI Service.
2. Clicked **Export** → **Analyze in Excel**.
3. Opened the downloaded `.odc` file in Excel.
4. Built a PivotTable replicating the SAP AO workflow:

| PivotTable Area | Fields |
|-----------------|--------|
| Filters | Customer_Name (Campbell's), Supplier (Becker), Location_Type (Retail) |
| Rows | Product_Code → Product_Description → Branch_Name |  (breaking point with performance degradation)
| Columns | Banner_Group_Name |
| Values | Total Cases, % Chevron | 

5. Enable **Repeat item labels** (PivotTable Options → Display) for full context on every row.

---

## 6. Validation — SAP AO Feature Parity

| SAP AO Feature | Fabric/Power BI Equivalent | Status |
|----------------|---------------------------|--------|
| Log into wholesale data | Lakehouse with Delta tables | ✅ |
| Switch customer context (IGA → Campbell's) | Customer Name slicer | ✅ |
| Last 26 weeks time window | Relative Date slicer | ✅ |
| Cases Sold measure | `Total Cases` DAX measure | ✅ |
| Background filter — paste product codes | Product Code slicer with search | ✅ |
| Filter by Branch Number/Name | State + Branch slicers | ✅ |
| Exclude CSD locations | Location Type slicer / page filter | ✅ |
| Arrange dimensions (Branch above Banner) | Matrix rows hierarchy | ✅ |
| Repeat Members | Stepped layout + repeat labels | ✅ |
| Chevron vs Non-Chevron classification | Chevron_Flag + DAX measures | ✅ |
| Percentage split per product per branch | `% Chevron` measure in Matrix | ✅ |
| Pivot in Excel | Analyze in Excel | Capacity constraints |

---

## 7. Production Considerations (1B+ rows)

| Area | Recommendation |
|------|---------------|
| Fabric capacity | F128+ for 1B+ row tables |
| Partitioning | Partition `fact_sales` by `Sale_Year`, `Sale_Month` |
| File optimization | Run `OPTIMIZE fact_sales` and `VACUUM` regularly via notebook |
| V-Order | Write data via Fabric notebooks to get V-Order compression |
| Aggregation tables | Create `fact_sales_weekly` summary table for common queries |
| Monitoring | Use Fabric Monitoring Hub for query performance tracking |

---

## 8. Files & Artifacts

| File | Location | Purpose |
|------|----------|---------|
| `PBI Report/Wholesale Sales.pbix` | Repo | Sample Power BI report created |
| `semantic model/wholesale_model.bim` | Repo | Semantic model used by the report using directlake connection |
| `sample_data/fact_sales.csv` | Repo | 1M sales transactions |
| `sample_data/dim_product.csv` | Repo | 100K products |
| `sample_data/dim_branch.csv` | Repo | 10K branches |
| `sample_data/dim_customer.csv` | Repo | 150K customers |
| `sample_data/dim_banner_group.csv` | Repo | 50 banner groups |
| `scripts/generate_data.py` | Repo | Reusable Python script to generate sample CSV data |
| `Fabric_Pilot_Demo_Documentation.md` | Repo | This document |

---

## 9. Challenges
The analyse in excel takes long time to load 1 milion rows as pivot tables. 
It errors out as shown the screenshot ![alt text](<Excel error screenshots/excel screenshot.jpg>)
