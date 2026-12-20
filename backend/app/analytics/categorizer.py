from typing import Dict, List, Optional, Tuple
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline

STANDARD_CATEGORIES = [
    ("Salary", "income", "#059669", False),
    ("Freelancing", "income", "#10b981", False),
    ("Interest & Dividends", "income", "#14b8a6", False),
    ("Rent", "expense", "#1e3a8a", False),
    ("Groceries", "expense", "#0284c7", False),
    ("Food & Dining", "expense", "#f59e0b", True),
    ("Shopping", "expense", "#8b5cf6", True),
    ("Transportation", "expense", "#3b82f6", False),
    ("Electricity", "expense", "#eab308", False),
    ("Mobile Recharge", "expense", "#06b6d4", False),
    ("Internet", "expense", "#0ea5e9", False),
    ("Education", "expense", "#6366f1", False),
    ("Healthcare", "expense", "#ef4444", False),
    ("Entertainment", "expense", "#ec4899", True),
    ("Subscriptions", "expense", "#a855f7", True),
    ("EMI", "expense", "#dc2626", False),
    ("Investments", "investment", "#0d9488", False),
    ("Transfers", "transfer", "#64748b", False),
    ("Other", "expense", "#94a3b8", True),
]

KEYWORD_RULES: List[Tuple[List[str], str]] = [
    (["self transfer", "own account", "transfer to sbi", "transfer from hdfc"], "Transfers"),
    (["salary", "payroll", "techcorp india"], "Salary"),
    (["freelance", "upwork", "consulting", "reimbursement"], "Freelancing"),
    (["interest", "dividend"], "Interest & Dividends"),
    (["rent", "landlord", "residency"], "Rent"),
    (["emi", "loan", "ach debit"], "EMI"),
    (["sip", "mutual fund", "zerodha", "groww", "ppf", "nps"], "Investments"),
    (["swiggy", "zomato", "starbucks", "coffee", "restaurant", "dining", "cafe"], "Food & Dining"),
    (["dmart", "bigbasket", "blinkit", "zepto", "supermarket", "grocer"], "Groceries"),
    (["myntra", "amazon india", "flipkart", "croma", "ajio", "apparel", "electronics"], "Shopping"),
    (["uber", "ola", "petrol", "fuel", "hpcl", "metro", "irctc", "commute"], "Transportation"),
    (["electricity", "mahavitaran", "msedcl", "bescom", "tata power"], "Electricity"),
    (["jio", "vi postpaid", "airtel prepaid", "recharge"], "Mobile Recharge"),
    (["broadband", "xstream fiber", "act fibernet", "internet"], "Internet"),
    (["netflix", "spotify", "amazon prime", "cult.fit", "hotstar", "youtube premium", "subscription"], "Subscriptions"),
    (["coursera", "udemy", "tuition", "college", "education", "books"], "Education"),
    (["apollo", "pharmacy", "hospital", "clinic", "medplus", "health", "doctor"], "Healthcare"),
    (["pvr", "inox", "bookmyshow", "movie", "concert", "gaming"], "Entertainment"),
]

ML_TRAINING_SAMPLES = [
    ("neft credit monthly salary payroll", "Salary"),
    ("imps freelance client invoice payout", "Freelancing"),
    ("quarterly savings account interest credit", "Interest & Dividends"),
    ("neft house rent landlord payment", "Rent"),
    ("ach auto debit car home loan emi", "EMI"),
    ("zerodha coin nifty index mutual fund sip", "Investments"),
    ("swiggy zomato restaurant dinner lunch cafe", "Food & Dining"),
    ("dmart bigbasket blinkit supermarket groceries", "Groceries"),
    ("myntra amazon flipkart croma online shopping", "Shopping"),
    ("uber ola petrol pump fuel metro travel", "Transportation"),
    ("mahavitaran msedcl electricity utility bill", "Electricity"),
    ("jio airtel postpaid mobile recharge bill", "Mobile Recharge"),
    ("airtel xstream fiber broadband internet", "Internet"),
    ("netflix spotify amazon prime cultfit subscription", "Subscriptions"),
    ("coursera udemy online course education books", "Education"),
    ("apollo pharmacy hospital medical healthcare", "Healthcare"),
    ("pvr inox bookmyshow movie entertainment", "Entertainment"),
    ("imps self transfer between own bank accounts", "Transfers"),
]


class TransactionCategorizer:
    def __init__(self):
        self._pipeline = Pipeline([
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), lowercase=True)),
            ("clf", MultinomialNB(alpha=0.5)),
        ])
        self._pipeline.fit([t for t, _ in ML_TRAINING_SAMPLES], [l for _, l in ML_TRAINING_SAMPLES])

    def categorize(self, merchant: str, description: str, txn_type: str = "DEBIT", user_rules: Optional[Dict[str, str]] = None) -> Tuple[str, bool]:
        combined = f"{merchant or ''} {description or ''}".lower()
        if user_rules:
            for pattern, cat in user_rules.items():
                if pattern.lower() in combined:
                    return cat, (cat == "Transfers")
        for keywords, cat in KEYWORD_RULES:
            if any(k in combined for k in keywords):
                return cat, (cat == "Transfers")
        pred = str(self._pipeline.predict([combined])[0])
        if txn_type == "CREDIT" and pred not in ("Salary", "Freelancing", "Interest & Dividends", "Transfers"):
            pred = "Freelancing"
        return pred, (pred == "Transfers")


categorizer = TransactionCategorizer()
