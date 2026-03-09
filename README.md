# ❄️ FrozenStock — Business Intelligence Chatbot

> An AI-powered GenAI chatbot that answers natural language business queries on frozen food sales data using RAG pipeline, LangChain, and Groq LLaMA.

---

## 🚀 Demo

![Chatbot Demo](assets/demo.png)

**Sample Queries:**
```
📊 "Show business overview 2025"
🏆 "Top 3 products with highest profit in 2025"
📅 "Which month had highest profit in 2025?"
🚚 "Show delivery performance 2025"
💡 "Suggest new products for business growth"
❄️ "What happened to Frozen Rasmalai in December 2025?"
```

---

## 🏗️ Project Architecture

```
User Query (Streamlit)
        ↓
FastAPI Backend (/query)
        ↓
answer_query() Router
        ↓
┌─────────────────────────────────────┐
│  Intent Detection (10+ handlers)    │
│                                     │
│  Overview     → Pandas              │
│  Ranking      → Pandas              │
│  Category     → Pandas              │
│  Monthly      → Pandas              │
│  Delivery     → Pandas              │
│  Advice       → Pandas + LLM        │
│  New Products → LLM (with context)  │
│  Product+Month→ Pandas              │
│  Product only → Pandas              │
│  Everything   → RAG → LLM           │
└─────────────────────────────────────┘
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| LLM | Groq LLaMA 3.3-70B |
| RAG Framework | LangChain |
| Vector Store | FAISS |
| Embeddings | HuggingFace sentence-transformers/all-MiniLM-L6-v2 |
| Backend | FastAPI |
| Frontend | Streamlit |
| Data Processing | Pandas |
| Data Source | Excel (.xlsx) — 151 records, 66 products, 5 categories |

---

## 📁 Project Structure

```
FrozenStock-Chatbot/
│
├── create_embeddings.py    # Data processing, FAISS index creation,
│                           # all pandas handlers & intent detectors
├── app.py                  # answer_query() router + RAG chain setup
├── api.py                  # FastAPI backend (REST endpoints)
├── frontend.py             # Streamlit chat UI
│
├── Frozen_food_data.xlsx   # Source data (not uploaded - add your own)
├── faiss_index/            # Auto-generated FAISS vector index
│   ├── index.faiss
│   └── index.pkl
│
├── .env                    # API keys (not uploaded)
├── requirements.txt        # Python dependencies
└── README.md
```

---

## ⚙️ Setup & Installation

### 1. Clone the repository
```bash
git clone https://github.com/Kaustubhj0122/frozenstock-chatbot.git
cd frozenstock-chatbot
```

### 2. Create virtual environment
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Mac/Linux
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Set up API keys
Create a `.env` file in root folder:
```
GROQ_API_KEY=your_groq_api_key_here
```
Get free Groq API key: https://console.groq.com

### 5. Add your Excel data
Place your `Frozen_food_data.xlsx` in the root folder with columns:
```
Product Name | Category | Date Added | Stock Quantity (kg) |
Base Price (₹ per kg) | Selling Price (₹ per kg) | Profit/Loss per kg (₹) |
Planned Delivery Date | Actual Delivery Date | Delivery Status |
Combined Business Reason
```

### 6. Create FAISS embeddings (run once)
```bash
python create_embeddings.py
```

### 7. Run the application

**Terminal 1 — Backend:**
```bash
uvicorn api:app --reload --port 8000
```

**Terminal 2 — Frontend:**
```bash
streamlit run frontend.py
```

Open browser: `http://localhost:8501`

---

## 💬 Supported Query Types

| Query Type | Example | Handler |
|---|---|---|
| Business Overview | "Show overview 2025" | Pandas |
| Ranking | "Top 3 profitable products 2025" | Pandas |
| Category Summary | "Category wise summary 2025" | Pandas |
| Monthly Analysis | "Best month in 2025" | Pandas |
| Delivery Performance | "Delivery performance 2025" | Pandas |
| Total Profit | "Total profit for Frozen Rasmalai" | Pandas |
| Business Advice | "Suggest improvements" | Pandas + LLM |
| New Products | "Suggest new products" | LLM |
| Product Details | "What happened to Frozen Rasmalai in Dec 2025?" | Pandas |
| Open Questions | "Why was Frozen Paneer Tikka delayed?" | RAG + LLM |

---

## 📦 Requirements

```
langchain
langchain-community
langchain-groq
langchain-huggingface
faiss-cpu
sentence-transformers
fastapi
uvicorn
streamlit
pandas
openpyxl
python-dotenv
requests
```

---

## 🔑 Environment Variables

| Variable | Description | Get from |
|---|---|---|
| `GROQ_API_KEY` | Groq LLaMA API key | console.groq.com |

---

## 👨‍💻 Author

**Kaustubh Joshi**
- LinkedIn: [linkedin.com/in/kaustubh-joshi](https://linkedin.com/in/kaustubh-joshi)
- GitHub: [github.com/Kaustubhj0122](https://github.com/Kaustubhj0122)
- Email: kaustubhj0122@gmail.com

---

## 📄 License

MIT License — free to use and modify.
