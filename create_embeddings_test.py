import pandas as pd
import os
import re
from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings

load_dotenv()
df = None
documents = []

# ─────────────────────────────────────────────
# CATEGORY MAP  (user words → exact DB values)
# ─────────────────────────────────────────────
CATEGORY_MAP = {
    "veg": "Vegetables/Snacks",
    "vegetable": "Vegetables/Snacks",
    "vegetables": "Vegetables/Snacks",
    "snack": "Vegetables/Snacks",
    "snacks": "Vegetables/Snacks",
    "non-veg": "Non-Veg",
    "nonveg": "Non-Veg",
    "non veg": "Non-Veg",
    "chicken": "Non-Veg",
    "meat": "Non-Veg",
    "fish": "Non-Veg",
    "seafood": "Non-Veg",
    "dessert": "Dessert",
    "sweet": "Dessert",
    "ice cream": "Dessert",
    "dairy": "Dairy",
    "milk": "Dairy",
    "cheese": "Dairy",
    "paneer": "Dairy",
    "ready-to-eat": "Ready-to-Eat",
    "ready to eat": "Ready-to-Eat",
    "rte": "Ready-to-Eat",
    "instant": "Ready-to-Eat",
}

MONTH_MAP = {
    "january": 1, "jan": 1,
    "february": 2, "feb": 2,
    "march": 3, "mar": 3,
    "april": 4, "apr": 4,
    "may": 5,
    "june": 6, "jun": 6,
    "july": 7, "jul": 7,
    "august": 8, "aug": 8,
    "september": 9, "sep": 9, "sept": 9,
    "october": 10, "oct": 10,
    "november": 11, "nov": 11,
    "december": 12, "dec": 12,
}

# ─────────────────────────────────────────────
# DATA PROCESSING
# ─────────────────────────────────────────────
def data_processing():
    global df, documents
    documents = []
    df = pd.read_excel('Frozen_food_data.xlsx')
    df['Date Added'] = pd.to_datetime(df['Date Added'])
    df['Planned Delivery Date'] = pd.to_datetime(df['Planned Delivery Date'])
    df['Actual Delivery Date'] = pd.to_datetime(df['Actual Delivery Date'])

    for _, row in df.iterrows():
        month_year = row['Date Added'].strftime("%B %Y")
        planned_month_year = row['Planned Delivery Date'].strftime("%B %Y")
        profit_per_kg = row['Profit/Loss per kg (₹)']

        if profit_per_kg >= 0:
            profit_text = f"The profit per kg for this batch is ₹{profit_per_kg}."
        else:
            profit_text = (
                f"The loss per kg for this batch is ₹{abs(profit_per_kg)} because the "
                f"selling price (₹{row['Selling Price (₹ per kg)']}/kg) was lower than "
                f"the base price (₹{row['Base Price (₹ per kg)']}/kg)."
            )

        if row["Delivery Status"].lower() == "delayed":
            delivery_text = (
                f"The delivery was delayed. Planned: {row['Planned Delivery Date'].date()}, "
                f"Actual: {row['Actual Delivery Date'].date()}."
            )
        else:
            delivery_text = "The delivery was completed on time."

        reasons = str(row['Combined Business Reason']).split("|")
        reason_text = "\n".join([f"- {r.strip()}" for r in reasons])

        text = f"""
        Product Name: {row['Product Name']}
        Category: {row['Category']}
        Date Added: {row['Date Added'].date()}
        Month and Year: {month_year}
        Stock Quantity: {row['Stock Quantity (kg)']} kg
        Base Price per kg: ₹{row['Base Price (₹ per kg)']}
        Selling Price per kg: ₹{row['Selling Price (₹ per kg)']}
        Profit or Loss per kg: ₹{profit_per_kg}
        {profit_text}
        Planned Delivery Date: {row['Planned Delivery Date'].date()}
        Planned Delivery Month-Year: {planned_month_year}
        Actual Delivery Date: {row['Actual Delivery Date'].date()}
        Delivery Status: {row['Delivery Status']}
        {delivery_text}
        Business Reasons:
        {reason_text}
        """
        documents.append(text)


# ─────────────────────────────────────────────
# HELPER EXTRACTORS
# ─────────────────────────────────────────────

def _get_enriched_df():
    """Return df with Year, Month_Num, Month_Name, Row Profit columns."""
    d = df.copy()
    d['Year'] = d['Date Added'].dt.year
    d['Month_Num'] = d['Date Added'].dt.month
    d['Month_Name'] = d['Date Added'].dt.strftime('%B')
    d['Row Profit'] = d['Profit/Loss per kg (₹)'] * d['Stock Quantity (kg)']
    return d


def _extract_year(query):
    m = re.search(r'\b(202\d)\b', query)
    return int(m.group(1)) if m else None


def _extract_month(query):
    q = query.lower()
    for name, num in MONTH_MAP.items():
        if name in q:
            return num, name.capitalize()
    return None, None


def _extract_category(query):
    q = query.lower()
    # multi-word first
    for key in sorted(CATEGORY_MAP, key=len, reverse=True):
        if key in q:
            return CATEGORY_MAP[key]
    return None


def _extract_n(query, default=3):
    # catch "top N" and "worst N" and "bottom N"
    m = re.search(r'\b(?:top|worst|bottom)\s*(\d+)\b', query.lower())
    return int(m.group(1)) if m else default


def _extract_product_name(query):
    q = query.lower()
    for product in df['Product Name'].unique():
        original = product
        cleaned = str(product).lower()
        if "frozen" in cleaned:
            cleaned = cleaned.replace("frozen", "").strip()
        if cleaned in q:
            return original
    return None


def _apply_filters(d, query):
    """Apply year, month, category filters from query to dataframe d."""
    year = _extract_year(query)
    month_num, _ = _extract_month(query)
    category = _extract_category(query)

    if year:
        d = d[d['Year'] == year]
    if month_num:
        d = d[d['Month_Num'] == month_num]
    if category:
        d = d[d['Category'].str.lower() == category.lower()]
    return d, year, month_num, category


def _format_profit(val):
    if val >= 0:
        return f"Profit ₹{val:,.0f}"
    return f"Loss ₹{abs(val):,.0f}"


# ─────────────────────────────────────────────
# INTENT DETECTORS
# ─────────────────────────────────────────────
def is_total_profit_question(query):
    q = query.lower()
    keywords = ["total profit", "overall profit", "total loss", "profit generated",
                "total earnings", "net profit", "net loss", "how much profit",
                "how much loss", "total revenue"]
    return any(k in q for k in keywords)


def is_ranking_question(query):
    q = query.lower()

    # If asking about months — let is_month_question() handle it
    month_words = ["which month", "what month", "best month", "worst month",
                   "monthly", "month had", "month was"]
    if any(m in q for m in month_words):
        return False

    keywords = ["top ", "highest", "most profit", "most loss", "best performing",
                "worst performing", "rank", "maximum profit", "minimum profit",
                "biggest loss", "biggest profit", "least profit",
                "worst 3", "worst 5", "worst 3", "worst 5",
                "bottom 3", "bottom 5", "lowest profit",
                "most profitable", "most loss making",   # ← specific, not just "most"
                "worst product", "worst performing"]     # ← specific, not just "worst"
    return any(k in q for k in keywords)


def is_category_question(query):
    q = query.lower()
    triggers = ["category", "categories", "how many products", "which category",
                "category wise", "category-wise", "by category", "per category",
                "segment", "all products in", "products under", "summary of"]
    return any(t in q for t in triggers)


def is_month_question(query):
    q = query.lower()
    month_triggers = ["which month", "best month", "worst month", "monthly",
                      "month wise", "month-wise", "by month", "per month",
                      "peak month", "lowest month", "highest month"]
    has_month_trigger = any(t in q for t in month_triggers)
    # also catch "profit in november" style
    _, month_name = _extract_month(q)
    is_month_detail = month_name is not None and _extract_product_name(q) is None
    return has_month_trigger or is_month_detail


def is_delivery_question(query):
    q = query.lower()
    
    # If a specific product is mentioned — use pandas/RAG instead
    if _extract_product_name(query) is not None:
        return False   # ← let get_product_month_details() or RAG handle it
    
    keywords = ["delivery performance", "delivery rate", "delay rate",
                "how many delayed", "how many shipments", "shipments were delayed",
                "delivery status", "delayed shipments", "on time shipments",
                "delivery summary", "show delivery", "delivery performance"]
    
    return any(k in q for k in keywords)

# please give me worst category which make  highest loss
def is_business_advice_question(query):
    q = query.lower()
    keywords = ["suggest", "advice", "recommend", "should i", "what should",
                "improve", "strategy", "avoid", "stop selling", "focus on",
                "invest", "which product to", "help me", "what can i do",
                "business insight", "insight", "action", "plan"]
    return any(k in q for k in keywords)


def is_vague_overview(query):
    q = query.lower()
    keywords = ["overview", "summary", "how is my business", "overall performance",
                "business performance", "report", "status", "dashboard",
                "how are we doing", "general", "tell me about my business"]
    return any(k in q for k in keywords)


# ─────────────────────────────────────────────
# CALCULATION FUNCTIONS
# ─────────────────────────────────────────────
def calculate_total_profit(product_name):
    d = _get_enriched_df()
    rows = d[d["Product Name"].str.lower() == product_name.lower()]
    if rows.empty:
        return None
    return rows["Row Profit"].sum()



def calculate_top_products(query):
    d = _get_enriched_df()
    q = query.lower()
    d, year, month_num, category = _apply_filters(d, query)
    n = _extract_n(query)

    if d.empty:
        return "No data found for the given filters."

    # ── Detect if user asking about CATEGORIES not products ──
    category_words = ["category", "categories", "segment", "type"]
    group_by_category = any(w in q for w in category_words)

    if group_by_category:
        grouped = d.groupby('Category')['Row Profit'].sum()
    else:
        grouped = d.groupby('Product Name')['Row Profit'].sum()

    is_loss = any(k in q for k in ["loss", "lowest", "worst", "least profit",
                                    "minimum", "bad", "poor"])
    top = grouped.sort_values(ascending=is_loss).head(n)
    label = "loss" if is_loss else "profit"
    group_label = "categories" if group_by_category else "products"

    # filter description
    parts = []
    if year: parts.append(str(year))
    if month_num:
        parts.append(list(MONTH_MAP.keys())[
            list(MONTH_MAP.values()).index(month_num)].capitalize())
    if category: parts.append(category)
    filter_desc = f" ({', '.join(parts)})" if parts else " (all time)"

    lines = [f"📊 Top {n} {group_label} by {label}{filter_desc}:\n"]
    for i, (name, val) in enumerate(top.items(), 1):
        lines.append(f"  {i}. {name} — {_format_profit(val)}")

    return "\n".join(lines)


def calculate_category_summary(query):
    d = _get_enriched_df()
    d, year, month_num, category = _apply_filters(d, query)
    q = query.lower()

    if d.empty:
        return "No data found for the given filters."

    # If specific category asked — show products inside it
    if category:
        grouped = d.groupby('Product Name')['Row Profit'].sum().sort_values(ascending=False)
        lines = [f"📦 Products in '{category}' category:\n"]
        for name, val in grouped.items():
            lines.append(f"  • {name}: {_format_profit(val)}")
        total = grouped.sum()
        lines.append(f"\n  Total: {_format_profit(total)}")
        return "\n".join(lines)

    # Else — category-wise summary
    cat_summary = d.groupby('Category').agg(
        Total_Profit=('Row Profit', 'sum'),
        Products=('Product Name', 'nunique'),
        Records=('Product Name', 'count')
    ).sort_values('Total_Profit', ascending=False)

    year_label = f" in {year}" if year else ""
    lines = [f"📦 Category-wise Summary{year_label}:\n"]
    for cat, row in cat_summary.iterrows():
        lines.append(
            f"  • {cat}: {_format_profit(row['Total_Profit'])} "
            f"| {row['Products']} products | {row['Records']} records"
        )

    overall = cat_summary['Total_Profit'].sum()
    lines.append(f"\n  Overall Business: {_format_profit(overall)}")
    return "\n".join(lines)


def calculate_month_summary(query):
    d = _get_enriched_df()
    year = _extract_year(query)
    month_num, month_name = _extract_month(query)
    category = _extract_category(query)
    q = query.lower()

    if year:
        d = d[d['Year'] == year]
    if category:
        d = d[d['Category'].str.lower() == category.lower()]

    if d.empty:
        return "No data found for the given filters."

    # Specific month asked
    if month_num:
        md = d[d['Month_Num'] == month_num]
        if md.empty:
            year_str = str(year) if year else "the dataset"
            return f"No data found for {month_name} in {year_str}."
        total = md['Row Profit'].sum()
        top3 = md.groupby('Product Name')['Row Profit'].sum().sort_values(ascending=False).head(3)
        lines = [f"📅 {month_name}{' ' + str(year) if year else ''} Summary:\n",
                 f"  Total: {_format_profit(total)}",
                 f"  Records: {len(md)}",
                 f"\n  Top products:"]
        for name, val in top3.items():
            lines.append(f"    • {name}: {_format_profit(val)}")
        return "\n".join(lines)

    # Monthly breakdown
    monthly = d.groupby(['Month_Num', 'Month_Name'])['Row Profit'].sum().sort_index()

    is_worst = any(k in q for k in ["worst", "lowest", "loss", "bad"])
    is_best = any(k in q for k in ["best", "highest", "peak", "top"])

    year_label = f" in {year}" if year else ""
    lines = [f"📅 Monthly Profit Breakdown{year_label}:\n"]
    for (num, name), val in monthly.items():
        lines.append(f"  • {name}: {_format_profit(val)}")

    if is_best:
        best = monthly.idxmax()
        lines.append(f"\n  🏆 Best Month: {best[1]} ({_format_profit(monthly.max())})")
    elif is_worst:
        worst = monthly.idxmin()
        lines.append(f"\n  ⚠️ Worst Month: {worst[1]} ({_format_profit(monthly.min())})")
    else:
        best = monthly.idxmax()
        worst = monthly.idxmin()
        lines.append(f"\n  🏆 Best: {best[1]} ({_format_profit(monthly.max())})")
        lines.append(f"  ⚠️ Worst: {worst[1]} ({_format_profit(monthly.min())})")

    return "\n".join(lines)


def calculate_delivery_summary(query):
    d = _get_enriched_df()
    d, year, month_num, category = _apply_filters(d, query)

    if d.empty:
        return "No data found for the given filters."

    total = len(d)
    delayed = len(d[d['Delivery Status'].str.lower() == 'delayed'])
    on_time = len(d[d['Delivery Status'].str.lower() == 'on time'])
    delay_rate = (delayed / total * 100) if total > 0 else 0

    year_label = f" in {year}" if year else ""
    lines = [
        f"🚚 Delivery Performance{year_label}:\n",
        f"  Total Shipments : {total}",
        f"  On Time         : {on_time} ({100 - delay_rate:.1f}%)",
        f"  Delayed         : {delayed} ({delay_rate:.1f}%)",
    ]

    # Top delayed products
    delayed_df = d[d['Delivery Status'].str.lower() == 'delayed']
    if not delayed_df.empty:
        top_delayed = delayed_df['Product Name'].value_counts().head(3)
        lines.append("\n  Most Delayed Products:")
        for name, count in top_delayed.items():
            lines.append(f"    • {name}: {count} times")

    # Common delay reasons
    reasons = []
    for r in d[d['Delivery Status'].str.lower() == 'delayed']['Combined Business Reason'].dropna():
        reasons.extend([x.strip() for x in str(r).split('|')])
    if reasons:
        from collections import Counter
        top_reasons = Counter(reasons).most_common(3)
        lines.append("\n  Common Delay Reasons:")
        for reason, count in top_reasons:
            lines.append(f"    • {reason} ({count}x)")

    return "\n".join(lines)


def generate_business_advice(query):
    d = _get_enriched_df()
    q = query.lower()
    year = _extract_year(query)
    category = _extract_category(query)

    if year:
        d = d[d['Year'] == year]
    if category:
        d = d[d['Category'].str.lower() == category.lower()]

    if d.empty:
        return "No data found for advice generation."

    product_perf = d.groupby('Product Name')['Row Profit'].sum().sort_values(ascending=False)
    total = product_perf.sum()
    top3 = product_perf.head(3)
    bottom3 = product_perf.tail(3)

    # Delivery pain points
    delayed_df = d[d['Delivery Status'].str.lower() == 'delayed']
    delay_rate = len(delayed_df) / len(d) * 100

    # Common loss reasons
    loss_reasons = []
    loss_df = d[d['Row Profit'] < 0]
    for r in loss_df['Combined Business Reason'].dropna():
        loss_reasons.extend([x.strip() for x in str(r).split('|')])

    from collections import Counter
    top_loss_reasons = Counter(loss_reasons).most_common(3)

    year_label = f" ({year})" if year else ""
    lines = [f"💼 Business Insights & Recommendations{year_label}:\n"]

    lines.append(f"  Overall Business: {_format_profit(total)}\n")

    lines.append("  ✅ TOP PERFORMERS — Focus & Scale:")
    for name, val in top3.items():
        lines.append(f"    • {name}: {_format_profit(val)} → Increase stock & marketing")

    lines.append("\n  ❌ UNDERPERFORMERS — Review or Discontinue:")
    for name, val in bottom3.items():
        lines.append(f"    • {name}: {_format_profit(val)} → Revisit pricing or cut")

    lines.append(f"\n  🚚 Delivery Alert:")
    if delay_rate > 50:
        lines.append(f"    • {delay_rate:.1f}% shipments delayed — Fix logistics urgently")
    elif delay_rate > 25:
        lines.append(f"    • {delay_rate:.1f}% shipments delayed — Moderate risk, review supply chain")
    else:
        lines.append(f"    • {delay_rate:.1f}% delay rate — Good delivery performance")

    if top_loss_reasons:
        lines.append("\n  ⚠️ Main Causes of Loss:")
        for reason, count in top_loss_reasons:
            lines.append(f"    • {reason} ({count} times)")

    lines.append("\n  📌 Action Items:")
    lines.append("    1. Increase stock of top-performing products before peak months")
    lines.append("    2. Renegotiate pricing for loss-making products")
    lines.append("    3. Address supply chain issues causing delays")

    return "\n".join(lines)


def generate_overview(query):
    d = _get_enriched_df()
    year = _extract_year(query)
    if year:
        d = d[d['Year'] == year]

    if d.empty:
        return "No data found."

    total_profit = d['Row Profit'].sum()
    profitable = len(d[d['Row Profit'] > 0])
    loss_making = len(d[d['Row Profit'] < 0])
    total_records = len(d)
    delayed = len(d[d['Delivery Status'].str.lower() == 'delayed'])
    delay_rate = delayed / total_records * 100

    best_product = d.groupby('Product Name')['Row Profit'].sum().idxmax()
    worst_product = d.groupby('Product Name')['Row Profit'].sum().idxmin()
    best_cat = d.groupby('Category')['Row Profit'].sum().idxmax()

    year_label = f" {year}" if year else " (All Time)"
    lines = [
        f"📊 Business Overview{year_label}:\n",
        f"  Total Records     : {total_records}",
        f"  Overall P&L       : {_format_profit(total_profit)}",
        f"  Profitable Batches: {profitable}",
        f"  Loss Batches      : {loss_making}",
        f"  Delay Rate        : {delay_rate:.1f}% ({delayed}/{total_records})\n",
        f"  🏆 Best Product   : {best_product}",
        f"  ⚠️ Worst Product  : {worst_product}",
        f"  🏷️ Best Category  : {best_cat}",
    ]
    return "\n".join(lines)

def _format_record(row):
    profit = row['Profit/Loss per kg (₹)'] * row['Stock Quantity (kg)']
    lines = [
        f"  Date Added        : {pd.to_datetime(row['Date Added']).date()}",
        f"  Stock Quantity    : {row['Stock Quantity (kg)']} kg",
        f"  Base Price        : ₹{row['Base Price (₹ per kg)']} /kg",
        f"  Selling Price     : ₹{row['Selling Price (₹ per kg)']} /kg",
        f"  Profit/Loss per kg: ₹{row['Profit/Loss per kg (₹)']}",
        f"  Total P&L         : {_format_profit(profit)}",
        f"  Delivery Status   : {row['Delivery Status']}",
        f"  Planned Delivery  : {pd.to_datetime(row['Planned Delivery Date']).date()}",
        f"  Actual Delivery   : {pd.to_datetime(row['Actual Delivery Date']).date()}",
        f"  Business Reasons  : {str(row['Combined Business Reason']).replace('|', ', ')}",
        ""
    ]
    return "\n".join(lines)

def get_product_all_details(query):
    product = _extract_product_name(query)
    if product is None:
        return None

    # Only handle if NO specific month mentioned
    _, month_name = _extract_month(query)
    if month_name is not None:
        return None  # let get_product_month_details() handle it

    d = df.copy()
    d['Date Added'] = pd.to_datetime(d['Date Added'])
    d['Planned Delivery Date'] = pd.to_datetime(d['Planned Delivery Date'])
    d['Actual Delivery Date'] = pd.to_datetime(d['Actual Delivery Date'])
    d['Row Profit'] = d['Profit/Loss per kg (₹)'] * d['Stock Quantity (kg)']

    rows = d[d['Product Name'].str.lower() == product.lower()]

    if rows.empty:
        return f"No data found for '{product}'."

    lines = [f"📦 All records for {product}:\n"]
    for _, row in rows.iterrows():
        lines.append(_format_record(row))

    return "\n".join(lines)

def get_new_product_suggestion_context():
    d = _get_enriched_df()
    best_cat = d.groupby('Category')['Row Profit'].sum().idxmax()
    worst_cat = d.groupby('Category')['Row Profit'].sum().idxmin()
    top3 = d.groupby('Product Name')['Row Profit'].sum().sort_values(ascending=False).head(3)
    bottom3 = d.groupby('Product Name')['Row Profit'].sum().sort_values().head(3)
    best_month = d.groupby('Month_Name')['Row Profit'].sum().idxmax()
    existing = d['Product Name'].unique().tolist()

    return f"""
    Best category: {best_cat}
    Worst category: {worst_cat}
    Best month: {best_month}
    Top products: {', '.join(top3.index.tolist())}
    Loss products: {', '.join(bottom3.index.tolist())}
    Existing products: {', '.join(existing)}
    """
# ─────────────────────────────────────────────
# VECTOR EMBEDDING
# ─────────────────────────────────────────────
def vector_embedding():
    FAISS_PATH = "../faiss_index"
    if not os.path.exists(os.path.join(FAISS_PATH, "index.faiss")):
        docs = [Document(page_content=text.strip()) for text in documents]
        # AFTER — each product record fits in one chunk
        text_splitter = RecursiveCharacterTextSplitter(chunk_size=2000, chunk_overlap=200)
        docs = text_splitter.split_documents(docs)
        print("Creating embeddings ...")
        embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
        db = FAISS.from_documents(docs, embeddings)
        db.save_local(FAISS_PATH)
        print("FAISS index created successfully and saved locally!")
