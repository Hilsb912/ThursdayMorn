import csv
import json
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
CONFIG_PATH = SCRIPT_DIR / "config.json"


def load_config() -> dict[str, object]:
    with CONFIG_PATH.open("r", encoding="utf-8") as config_file:
        config = json.load(config_file)
    if not isinstance(config, dict):
        raise ValueError("The configuration file must contain a JSON object.")
    return config


CONFIG = load_config()
SOURCE = (SCRIPT_DIR / str(CONFIG["input"])).resolve()
OUTPUT = (SCRIPT_DIR / str(CONFIG["output"])).resolve()
DATE_FORMATS = tuple(str(value) for value in CONFIG["date_formats"])
DATE_OUTPUT_FORMAT = str(CONFIG["date_output_format"])
QUANTITY_WORDS = {
    str(key): int(value) for key, value in CONFIG["quantity_words"].items()
}
CURRENCY_SYMBOLS = tuple(str(value) for value in CONFIG["currency_symbols"])
PRODUCTS = {
    str(key): (str(value["name"]), str(value["category"]))
    for key, value in CONFIG["products"].items()
}
REQUIRED_COLUMNS = tuple(str(value) for value in CONFIG["required_columns"])
INPUT_ENCODING = str(CONFIG["input_encoding"])
OUTPUT_ENCODING = str(CONFIG["output_encoding"])


def clean_date(value: str) -> str:
    value = value.strip()
    if not value:
        return ""
    for date_format in DATE_FORMATS:
        try:
            return datetime.strptime(value, date_format).strftime(DATE_OUTPUT_FORMAT)
        except ValueError:
            pass
    raise ValueError(f"Unrecognized date: {value!r}")


def clean_quantity(value: str) -> str:
    value = value.strip().lower()
    if not value:
        return ""
    if value in QUANTITY_WORDS:
        return str(QUANTITY_WORDS[value])
    try:
        quantity = Decimal(value)
    except InvalidOperation as error:
        raise ValueError(f"Unrecognized quantity: {value!r}") from error
    if quantity != quantity.to_integral_value():
        raise ValueError(f"Quantity must be a whole number: {value!r}")
    return str(int(quantity))


def clean_price(value: str) -> str:
    value = value.strip()
    for symbol in CURRENCY_SYMBOLS:
        value = value.replace(symbol, "")
    if not value:
        return ""
    try:
        return f"{Decimal(value):.2f}"
    except InvalidOperation as error:
        raise ValueError(f"Unrecognized unit price: {value!r}") from error


def clean_row(row: dict[str, str]) -> dict[str, str]:
    cleaned = {key: value.strip() for key, value in row.items()}
    product_key = cleaned["Product"].lower()
    product_info = PRODUCTS.get(product_key)
    if product_info:
        cleaned["Product"], cleaned["Category"] = product_info
    else:
        cleaned["Product"] = cleaned["Product"].title()
        cleaned["Category"] = cleaned["Category"].title()

    cleaned["Date"] = clean_date(cleaned["Date"])
    cleaned["Region"] = cleaned["Region"].title()
    cleaned["Salesperson"] = cleaned["Salesperson"].title()
    cleaned["Quantity"] = clean_quantity(cleaned["Quantity"])
    cleaned["Unit_Price"] = clean_price(cleaned["Unit_Price"])
    return cleaned


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with SOURCE.open("r", newline="", encoding=INPUT_ENCODING) as source_file:
        reader = csv.DictReader(source_file)
        if reader.fieldnames is None:
            raise ValueError(f"CSV has no header: {SOURCE}")
        fieldnames = reader.fieldnames
        missing_columns = [
            column for column in REQUIRED_COLUMNS if column not in fieldnames
        ]
        if missing_columns:
            raise ValueError(
                f"CSV is missing required columns: {', '.join(missing_columns)}"
            )
        seen_rows: set[tuple[str, ...]] = set()
        cleaned_rows = []
        for row in reader:
            cleaned = clean_row(row)
            row_key = tuple(cleaned[field] for field in fieldnames)
            if row_key not in seen_rows:
                seen_rows.add(row_key)
                cleaned_rows.append(cleaned)

    with OUTPUT.open("w", newline="", encoding=OUTPUT_ENCODING) as output_file:
        writer = csv.DictWriter(output_file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(cleaned_rows)

    print(f"Wrote {len(cleaned_rows)} cleaned rows to {OUTPUT}")


if __name__ == "__main__":
    main()
