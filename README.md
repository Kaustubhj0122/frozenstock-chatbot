# ⚡ EV Vehicle Sales Chatbot

A full-stack AI chatbot for querying EV sales data using:
- **LLM**: Google Gemini (via LangChain)
- **Embeddings**: HuggingFace `sentence-transformers/all-MiniLM-L6-v2`
- **Vector Store**: FAISS
- **Backend**: FastAPI
- **Frontend**: Streamlit

---

## 📁 Project Structure

```
ev_chatbot/
├── backend/
│   ├── main.py              # FastAPI app (routes)
│   └── langchain_chain.py   # LangChain + Gemini logic
├── frontend/
│   └── app.py               # Streamlit UI
├── create_embeddings.py     # Run once to build FAISS index
├── requirements.txt
├── .env                     # Your API keys
└── faiss_ev_index/          # Auto-created after embedding step
    ├── index.faiss
    └── index.pkl
```

---

## 🚀 Setup & Run

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Set your Google API key
Edit `.env`:
```
GOOGLE_API_KEY=your-actual-gemini-api-key
```
Get your key from: https://aistudio.google.com/app/apikey

### 3. Create FAISS embeddings (run once)
Make sure `ev_sales.xlsx` is in the project root, then:
```bash
python create_embeddings.py
```
This creates the `faiss_ev_index/` folder.

### 4. Start the FastAPI backend
```bash
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```
Test it: http://localhost:8000/docs

### 5. Start the Streamlit frontend (new terminal)
```bash
cd frontend
streamlit run app.py
```
Open: http://localhost:8501

---

## 🗂️ Excel File Format

Your `ev_sales.xlsx` must have these columns:

| Year | Month | State | Brand | Model | Sales |
|------|-------|-------|-------|-------|-------|
| 2023 | January | Maharashtra | Tata | Nexon EV | 1250 |

---

## 🔌 API Reference

### POST `/chat`
```json
Request:
{
  "question": "Which brand had highest sales?",
  "chat_history": []
}

Response:
{
  "answer": "Tata had the highest EV sales...",
  "sources": ["Year: 2023  Month: January  Brand: Tata..."]
}
```

### GET `/health`
Returns `{"status": "ok"}` if backend is running.

---

## ⚠️ Troubleshooting

| Issue | Fix |
|-------|-----|
| `Cannot connect to backend` | Start FastAPI with `uvicorn main:app --reload` |
| `FAISS index not found` | Run `python create_embeddings.py` first |
| `Google API error` | Check your `GOOGLE_API_KEY` in `.env` |
| `ModuleNotFoundError` | Run `pip install -r requirements.txt` |
