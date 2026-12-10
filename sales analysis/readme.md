# Sales Data Cleaning

`clean_sales.py` reads a sales CSV, cleans and standardizes its fields, removes duplicate rows, and writes a cleaned CSV.

## What it does

The script:

- Reads `messy_sales.csv` from the same directory.
- Converts dates to `YYYY-MM-DD`.
- Converts quantity words such as `three` to numeric quantities.
- Requires quantities to be whole numbers.
- Removes currency symbols and commas from unit prices.
- Formats unit prices with two decimal places.
- Standardizes product, category, region, and salesperson names.
- Removes duplicate rows.
- Writes the cleaned data to `CleanData/clean_sales.csv`.

Supported date formats are `YYYY-MM-DD`, `DD/MM/YYYY`, and `DD-MM-YYYY`.

## Requirements

- Python 3
- No third-party packages

## Configuration

`config.json` contains the input and output paths, CSV encodings, date formats,
quantity words, currency symbols, product mappings, and required CSV columns.
Edit this file to change the script's configuration without changing
`clean_sales.py`.

## How to use it

From the repository directory, run:

```powershell
python "sales analysis\clean_sales.py"
```

The script automatically uses `sales analysis/messy_sales.csv` as its input and creates `CleanData/clean_sales.csv` as its output.

On success, it prints a message similar to:

```text
Wrote 20 cleaned rows to C:\path\to\Python2\CleanData\clean_sales.csv
```

## Input format

The input CSV should contain these columns:

- `Date`
- `Region`
- `Salesperson`
- `Product`
- `Category`
- `Quantity`
- `Unit_Price`
