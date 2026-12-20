import io
import re
from datetime import datetime, date
from typing import Any, Dict, List, Optional, Tuple
import pandas as pd
import pdfplumber

from app.analytics.categorizer import categorizer


DATE_FORMATS = [
    "%d/%m/%Y", "%d-%m-%Y", "%d/%m/%y", "%d-%m-%y",
    "%d %b %Y", "%d %B %Y", "%d-%b-%Y", "%d-%b-%y",
    "%Y-%m-%d", "%Y/%m/%d", "%m/%d/%Y",
]

DATE_LINE_RE = re.compile(
    r"^(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{1,2}[\s-][A-Za-z]{3,9}[\s-]\d{2,4}|\d{4}-\d{2}-\d{2})\b"
)
AMOUNT_RE = re.compile(r"(?:₹|Rs\.?|INR)?\s*([+-]?\d{1,3}(?:,\d{2,3})*(?:\.\d{1,2})?|[+-]?\d+(?:\.\d{1,2})?)")


def parse_date_flexible(raw: Any) -> Optional[date]:
    if raw is None:
        return None
    if isinstance(raw, datetime):
        return raw.date()
    if isinstance(raw, date):
        return raw
    s = str(raw).strip()
    if not s or s.lower() in ("nan", "nat", "none", "-"):
        return None
    # Strip trailing time if present
    s_clean = s.split(" ")[0] if re.match(r"^\d{4}-\d{2}-\d{2}\s", s) else s
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(s_clean, fmt).date()
        except ValueError:
            continue
    try:
        dt = pd.to_datetime(s, dayfirst=True, errors="coerce")
        if pd.notna(dt):
            return dt.date()
    except Exception:
        pass
    return None


def parse_amount_flexible(raw: Any) -> Optional[float]:
    if raw is None:
        return None
    if isinstance(raw, (int, float)):
        if pd.isna(raw):
            return None
        return round(float(raw), 2)
    s = str(raw).strip()
    if not s or s.lower() in ("nan", "none", "-", "--", "nil", ""):
        return None
    # Handle CR/DR suffix inside amount cell
    s = re.sub(r"\b(cr|dr|credit|debit)\b", "", s, flags=re.IGNORECASE).strip()
    s = s.replace("₹", "").replace("Rs.", "").replace("Rs", "").replace("INR", "").replace(",", "").strip()
    if s.startswith("(") and s.endswith(")"):
        s = "-" + s[1:-1]
    try:
        val = float(s)
        return round(val, 2)
    except ValueError:
        return None


def extract_merchant_from_narration(narration: str) -> str:
    text = re.sub(r"\s+", " ", (narration or "").strip())
    if not text:
        return "Bank Transaction"
    # Common Indian bank statement prefixes: UPI/DR/12345/SWIGGY/..., NEFT-CR-TECHCORP-..., ACH/HDFC LOAN/...
    upper = text.upper()
    if "UPI" in upper:
        parts = [p.strip() for p in re.split(r"[/\-|]", text) if p.strip()]
        # Skip numeric ref IDs and UPI/DR/CR tokens
        filtered = [
            p for p in parts
            if p.upper() not in ("UPI", "DR", "CR", "IMPS", "NEFT", "RTGS", "ACH", "POS", "ATM", "MB", "IB")
            and not p.isdigit()
            and len(p) > 2
        ]
        if filtered:
            return filtered[0][:80].title()
    for sep in [" - ", "/", "|"]:
        if sep in text:
            chunks = [c.strip() for c in text.split(sep) if len(c.strip()) > 2 and not c.strip().isdigit()]
            if len(chunks) >= 2:
                return chunks[1][:80]
    return text[:60]


def detect_bank_name_from_text(text: str, filename: str) -> Tuple[str, str]:
    combined = f"{filename} {text[:2500]}".lower()
    banks = [
        ("hdfc", "HDFC Bank", "HDFC"),
        ("state bank of india", "State Bank of India", "SBI"),
        ("sbi", "State Bank of India", "SBI"),
        ("icici", "ICICI Bank", "ICICI"),
        ("axis bank", "Axis Bank", "AXIS"),
        ("axis", "Axis Bank", "AXIS"),
        ("bank of baroda", "Bank of Baroda", "BOB"),
        ("kotak", "Kotak Mahindra Bank", "KOTAK"),
        ("punjab national", "Punjab National Bank", "PNB"),
        ("yes bank", "Yes Bank", "YES"),
        ("indusind", "IndusInd Bank", "INDUS"),
        ("idfc", "IDFC FIRST Bank", "IDFC"),
    ]
    for key, full_name, code in banks:
        if key in combined:
            return full_name, code
    return "Uploaded Bank Statement", "STMT"


def _normalize_dataframe_rows(
    df: pd.DataFrame,
    user_rules: Optional[Dict[str, str]] = None,
) -> List[Dict[str, Any]]:
    if df.empty:
        return []

    # Normalize column headers
    col_map: Dict[str, str] = {}
    for col in df.columns:
        c = re.sub(r"[^a-z0-9]", "", str(col).lower())
        if any(k in c for k in ["txndate", "valuedate", "transactiondate", "date", "dt"]):
            col_map.setdefault("date", col)
        elif any(k in c for k in ["narration", "description", "particulars", "remarks", "details", "memo"]):
            col_map.setdefault("description", col)
        elif any(k in c for k in ["merchant", "payee", "party"]):
            col_map.setdefault("merchant", col)
        elif any(k in c for k in ["withdrawal", "debit", "dr", "paidout", "outflow"]):
            col_map.setdefault("debit", col)
        elif any(k in c for k in ["deposit", "credit", "cr", "paidin", "inflow"]):
            col_map.setdefault("credit", col)
        elif any(k in c for k in ["amount", "txnamount", "value"]):
            col_map.setdefault("amount", col)
        elif any(k in c for k in ["type", "drcr", "crdr", "txntype", "indicator"]):
            col_map.setdefault("type", col)
        elif any(k in c for k in ["balance", "closingbalance", "runningbalance", "bal"]):
            col_map.setdefault("balance", col)
        elif any(k in c for k in ["mode", "method", "channel", "paymentmethod"]):
            col_map.setdefault("method", col)
        elif any(k in c for k in ["category"]):
            col_map.setdefault("category", col)

    parsed: List[Dict[str, Any]] = []
    for _, row in df.iterrows():
        dt = parse_date_flexible(row.get(col_map["date"])) if "date" in col_map else None
        if not dt:
            continue

        desc = str(row.get(col_map["description"], "")).strip() if "description" in col_map else ""
        if not desc or desc.lower() in ("nan", "none"):
            desc = "Bank Statement Entry"

        debit_val = parse_amount_flexible(row.get(col_map["debit"])) if "debit" in col_map else None
        credit_val = parse_amount_flexible(row.get(col_map["credit"])) if "credit" in col_map else None
        amt_val = parse_amount_flexible(row.get(col_map["amount"])) if "amount" in col_map else None

        txn_type = "DEBIT"
        amount = 0.0

        if credit_val is not None and credit_val > 0 and (debit_val is None or debit_val == 0):
            txn_type = "CREDIT"
            amount = credit_val
        elif debit_val is not None and debit_val > 0 and (credit_val is None or credit_val == 0):
            txn_type = "DEBIT"
            amount = debit_val
        elif amt_val is not None and amt_val != 0:
            type_hint = str(row.get(col_map["type"], "")).upper() if "type" in col_map else ""
            if "CR" in type_hint or "CREDIT" in type_hint or "DEP" in type_hint:
                txn_type = "CREDIT"
                amount = abs(amt_val)
            elif "DR" in type_hint or "DEBIT" in type_hint or "WITH" in type_hint:
                txn_type = "DEBIT"
                amount = abs(amt_val)
            elif amt_val > 0 and "type" not in col_map:
                # If single signed amount column: negative = debit, positive = credit
                txn_type = "CREDIT"
                amount = abs(amt_val)
            else:
                txn_type = "DEBIT"
                amount = abs(amt_val)

        if amount <= 0:
            continue

        bal_val = parse_amount_flexible(row.get(col_map["balance"])) if "balance" in col_map else None
        merchant_raw = str(row.get(col_map["merchant"], "")).strip() if "merchant" in col_map else ""
        merchant = merchant_raw if (merchant_raw and merchant_raw.lower() != "nan") else extract_merchant_from_narration(desc)

        provided_cat = str(row.get(col_map["category"], "")).strip() if "category" in col_map else ""
        if provided_cat and provided_cat.lower() not in ("nan", "none", ""):
            category = provided_cat
            is_transfer = category.lower() == "transfers"
        else:
            category, is_transfer = categorizer.categorize(merchant, desc, txn_type, user_rules=user_rules)

        method = str(row.get(col_map["method"], "")).strip() if "method" in col_map else ""
        if not method or method.lower() in ("nan", "none"):
            upper_desc = desc.upper()
            if "UPI" in upper_desc:
                method = "UPI"
            elif "NEFT" in upper_desc:
                method = "NEFT"
            elif "IMPS" in upper_desc:
                method = "IMPS"
            elif "ACH" in upper_desc or "AUTO" in upper_desc or "ECS" in upper_desc:
                method = "Auto-Debit"
            elif "CARD" in upper_desc or "POS" in upper_desc:
                method = "Debit Card"
            else:
                method = "Bank Transfer"

        parsed.append({
            "txn_date": dt,
            "description": desc[:290],
            "merchant": merchant[:140],
            "amount": round(amount, 2),
            "txn_type": txn_type,
            "category": category,
            "is_transfer": is_transfer,
            "payment_method": method[:45],
            "balance_after": bal_val,
        })

    return parsed


def _parse_pdf_statement(file_bytes: bytes, user_rules: Optional[Dict[str, str]] = None) -> Tuple[List[Dict[str, Any]], str]:
    """
    Extracts bank statement transactions from PDF files:
      1. First attempts structured table extraction via pdfplumber (handles HDFC, SBI, ICICI, Axis, Kotak tabular PDFs).
      2. Falls back to line-by-line narration + amount + Cr/Dr regex parsing for non-grid PDFs.
    """
    all_text_chunks: List[str] = []
    table_dfs: List[pd.DataFrame] = []

    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            txt = page.extract_text() or ""
            all_text_chunks.append(txt)
            tables = page.extract_tables() or []
            for tbl in tables:
                cleaned_rows = [[(cell or "").replace("\n", " ").strip() for cell in row] for row in tbl if any(row)]
                if len(cleaned_rows) < 2:
                    continue
                # Find header row containing 'date' and ('narration'/'description'/'particulars'/'withdrawal'/'debit'/'amount')
                header_idx = None
                for idx, r in enumerate(cleaned_rows[:5]):
                    joined = " ".join(r).lower()
                    if "date" in joined and any(k in joined for k in ["narration", "description", "particular", "debit", "withdrawal", "amount", "balance"]):
                        header_idx = idx
                        break
                if header_idx is not None and header_idx + 1 < len(cleaned_rows):
                    headers = cleaned_rows[header_idx]
                    data_rows = [r for r in cleaned_rows[header_idx + 1:] if len(r) == len(headers)]
                    if data_rows:
                        table_dfs.append(pd.DataFrame(data_rows, columns=headers))

    full_text = "\n".join(all_text_chunks)

    # Strategy 1: Structured PDF tables
    if table_dfs:
        combined_df = pd.concat(table_dfs, ignore_index=True)
        rows = _normalize_dataframe_rows(combined_df, user_rules=user_rules)
        if rows:
            return rows, full_text

    # Strategy 2: Line-by-line statement text parser
    fallback_rows: List[Dict[str, Any]] = []
    for raw_line in full_text.splitlines():
        line = re.sub(r"\s+", " ", raw_line).strip()
        m = DATE_LINE_RE.match(line)
        if not m:
            continue
        dt = parse_date_flexible(m.group(1))
        if not dt:
            continue
        rest = line[m.end():].strip()
        nums = list(AMOUNT_RE.finditer(rest))
        if not nums:
            continue

        # Typical Indian bank line ends with: <Narration> <TxnAmount> [Cr/Dr] <ClosingBalance>
        if len(nums) >= 2:
            amt_match = nums[-2]
            bal_match = nums[-1]
            amount = parse_amount_flexible(amt_match.group(1))
            bal_after = parse_amount_flexible(bal_match.group(1))
            desc = rest[:amt_match.start()].strip()
            tail_context = rest[amt_match.end():bal_match.start()].upper()
        else:
            amt_match = nums[-1]
            amount = parse_amount_flexible(amt_match.group(1))
            bal_after = None
            desc = rest[:amt_match.start()].strip()
            tail_context = rest[amt_match.end():].upper()

        if not amount or amount <= 0:
            continue
        if not desc:
            desc = "Bank Statement Entry"

        upper_full = f"{desc} {tail_context}".upper()
        if any(k in upper_full for k in [" CR", "(CR)", "CREDIT", "SALARY", "NEFT CR", "IMPS CR", "BY TRANSFER", "DEPOSIT"]):
            txn_type = "CREDIT"
        else:
            txn_type = "DEBIT"

        merchant = extract_merchant_from_narration(desc)
        category, is_transfer = categorizer.categorize(merchant, desc, txn_type, user_rules=user_rules)

        fallback_rows.append({
            "txn_date": dt,
            "description": desc[:290],
            "merchant": merchant[:140],
            "amount": round(amount, 2),
            "txn_type": txn_type,
            "category": category,
            "is_transfer": is_transfer,
            "payment_method": "UPI" if "UPI" in upper_full else ("NEFT" if "NEFT" in upper_full else "Bank Transfer"),
            "balance_after": bal_after,
        })

    return fallback_rows, full_text


def parse_bank_statement_file(
    filename: str,
    file_bytes: bytes,
    user_rules: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    lower_name = (filename or "").lower()
    raw_text = ""

    if lower_name.endswith(".pdf"):
        rows, raw_text = _parse_pdf_statement(file_bytes, user_rules=user_rules)
    elif lower_name.endswith(".csv"):
        # Find actual header row in case bank CSV has metadata banner lines on top
        text_preview = file_bytes.decode("utf-8", errors="ignore")
        raw_text = text_preview[:2500]
        lines = text_preview.splitlines()
        skip = 0
        for idx, line in enumerate(lines[:15]):
            low = line.lower()
            if "date" in low and any(k in low for k in ["narration", "description", "particular", "debit", "withdrawal", "amount", "credit"]):
                skip = idx
                break
        df = pd.read_csv(io.BytesIO(file_bytes), skiprows=skip)
        rows = _normalize_dataframe_rows(df, user_rules=user_rules)
    elif lower_name.endswith((".xlsx", ".xls")):
        df = pd.read_excel(io.BytesIO(file_bytes))
        raw_text = " ".join(str(c) for c in df.columns)
        rows = _normalize_dataframe_rows(df, user_rules=user_rules)
    else:
        raise ValueError("Unsupported file format. Please upload a .pdf, .csv, or .xlsx bank statement.")

    if not rows:
        raise ValueError(
            "No valid bank transactions could be parsed from this file. "
            "Ensure the statement contains Date, Narration/Description, and Debit/Credit or Amount columns."
        )

    # Sort chronologically and reconcile missing balance_after values
    rows.sort(key=lambda r: r["txn_date"])

    # Infer opening balance from first row if balance_after is present
    first_bal = rows[0].get("balance_after")
    if first_bal is not None:
        first_amt = rows[0]["amount"]
        opening_balance = round(
            first_bal - first_amt if rows[0]["txn_type"] == "CREDIT" else first_bal + first_amt,
            2,
        )
    else:
        opening_balance = 0.0

    running = opening_balance
    for r in rows:
        if r.get("balance_after") is not None:
            running = round(float(r["balance_after"]), 2)
        else:
            running = round(running + r["amount"], 2) if r["txn_type"] == "CREDIT" else round(running - r["amount"], 2)
            r["balance_after"] = running

    bank_name, short_code = detect_bank_name_from_text(raw_text, filename)

    return {
        "bank_name": bank_name,
        "short_code": short_code,
        "opening_balance": opening_balance,
        "closing_balance": running,
        "transactions": rows,
        "summary": {
            "total_transactions": len(rows),
            "credits_count": sum(1 for r in rows if r["txn_type"] == "CREDIT"),
            "debits_count": sum(1 for r in rows if r["txn_type"] == "DEBIT"),
            "total_credited": round(sum(r["amount"] for r in rows if r["txn_type"] == "CREDIT" and not r["is_transfer"]), 2),
            "total_debited": round(sum(r["amount"] for r in rows if r["txn_type"] == "DEBIT" and not r["is_transfer"]), 2),
            "date_from": rows[0]["txn_date"].isoformat(),
            "date_to": rows[-1]["txn_date"].isoformat(),
        },
    }
