from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from app_test import answer_query, data_processing
from create_embeddings_test import vector_embedding
app = FastAPI(title="Frozen Food Chatbot API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

# Initialize on startup
data_processing()
vector_embedding()

class Query(BaseModel):
    text: str

@app.get("/")
def home():
    return {"message": "Frozen Food Chatbot API is running!"}

@app.post("/query")
def query_chat(query: Query):
    try:
        response = answer_query(query.text)
        return {"answer": response}
    except Exception as e:
        return {"answer": f"Error: {str(e)}"}

@app.get("/health")
def health():
    return {"status": "ok"}
