"""Pure helpers (no Django): read CSV/XLSX uploads into rows, normalise values, sanitise exports."""
import csv
import datetime
import io
import re
from decimal import Decimal, InvalidOperation

MAX_BYTES = 5 * 1024 * 1024
MAX_ROWS = 5000

_AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩٫٬", "0123456789.,")


class FileError(Exception):
    """The uploaded file cannot be read at all."""


def norm_header(h):
    return re.sub(r"[\s_\-]+", "", str(h or "").strip().lower())


def _decode(raw):
    for enc in ("utf-8-sig", "cp1256"):  # Excel on Arabic Windows often saves cp1256
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    raise FileError("Could not decode the file. Save it as CSV UTF-8.")


def read_csv(raw):
    text = _decode(raw)
    first = text.splitlines()[0] if text.strip() else ""
    delimiter = max(",;\t", key=first.count) if first else ","
    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    return [row for row in reader]


def read_xlsx(raw):
    from openpyxl import load_workbook

    try:
        wb = load_workbook(io.BytesIO(raw), read_only=True, data_only=True)  # never evaluates formulas
        ws = wb.worksheets[0]
        return [list(r) for r in ws.iter_rows(values_only=True)]
    except Exception as e:  # corrupt / not an xlsx
        raise FileError("Could not read the Excel file.") from e


def read_table(filename, raw):
    """Return (headers, rows) where rows are lists aligned with headers. Raises FileError."""
    if len(raw) > MAX_BYTES:
        raise FileError("File is larger than 5 MB.")
    name = (filename or "").lower()
    if name.endswith(".xlsx"):
        table = read_xlsx(raw)
    elif name.endswith(".csv") or name.endswith(".txt"):
        table = read_csv(raw)
    else:
        raise FileError("Upload a .csv or .xlsx file.")
    table = [r for r in table if r is not None]
    if not table:
        raise FileError("The file is empty.")
    headers = [norm_header(h) for h in table[0]]
    body = table[1:]
    if len(body) > MAX_ROWS:
        raise FileError(f"Too many rows ({len(body)}). The limit is {MAX_ROWS} per file.")
    return headers, body


def cell_text(v):
    """Cell -> clean string ('' for empty). Whole-number floats from Excel lose the '.0'."""
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    if isinstance(v, (datetime.datetime, datetime.date)):
        return v.date().isoformat() if isinstance(v, datetime.datetime) else v.isoformat()
    return str(v).strip()


def parse_decimal(text):
    t = text.translate(_AR_DIGITS).replace(",", "").replace(" ", "")
    if t == "":
        return None
    try:
        d = Decimal(t)
    except InvalidOperation:
        raise ValueError(f"'{text}' is not a number")
    if d < 0:
        raise ValueError("value cannot be negative")
    return d


def parse_date(v):
    if isinstance(v, datetime.datetime):
        return v.date()
    if isinstance(v, datetime.date):
        return v
    t = str(v or "").strip().translate(_AR_DIGITS)
    if not t:
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d"):
        try:
            return datetime.datetime.strptime(t, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"'{t}' is not a valid date (use YYYY-MM-DD)")


def safe_cell(v):
    """Neutralise spreadsheet formula injection in exported text (=, +, -, @, tab, CR)."""
    if isinstance(v, str) and v and v[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + v
    return v
