from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings
#from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq # ← changed
from langchain_classic.chains import create_retrieval_chain
from langchain_classic.chains.combine_documents import create_stuff_documents_chain
from langchain_core.prompts import ChatPromptTemplate
import os
from dotenv import load_dotenv
from create_embeddings_test import (
    data_processing, vector_embedding,
    is_total_profit_question, is_ranking_question, is_category_question,
    is_month_question, is_delivery_question, is_business_advice_question,
    is_vague_overview,
    calculate_total_profit, calculate_top_products, calculate_category_summary,
    calculate_month_summary, calculate_delivery_summary, generate_business_advice,
    generate_overview,
    _extract_product_name,
    get_product_all_details,
    get_new_product_suggestion_context
)

load_dotenv()

data_processing()
vector_embedding()

FAISS_PATH = "../faiss_index"
embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
db = FAISS.load_local(FAISS_PATH, embeddings, allow_dangerous_deserialization=True)

llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0.1)  # ← changed

retriever = db.as_retriever(search_kwargs={
    "k": 6,
    "fetch_k": 25,
    "lambda_mult": 0.7
}, search_type="mmr")

SYSTEM_PROMPT = """
You are a frozen food business data assistant.

Use ONLY the provided context to answer the user's question.

STRICT RULES:
- NEVER say "Not specified" — if a field exists in context, report it exactly.
- Always report ALL batches found in context for the product — never skip any.
- For each batch always include: Date Added, Delivery Status, 
  Planned Delivery Date, Actual Delivery Date, Business Reasons.
- If a field is truly missing say "not found in retrieved records".
- Never guess or invent data.

Context: {context}
"""

prompt = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    ("human", "{input}")
])

qa_chain = create_stuff_documents_chain(llm, prompt)
rag_chain = create_retrieval_chain(retriever, qa_chain)


# ── Main Router ───────────────────────────────────────────────────────────────
def answer_query(query: str) -> str:
    
    # 1. Overview
    if is_vague_overview(query):
        return generate_overview(query)

    # 2. NEW — check BEFORE business advice  ← move this up
    new_product_keywords = ["new product", "new products", "suggest new",
                            "add new", "introduce", "launch", "expand product",
                            "what product to add", "which product to add",
                            "add in stocks", "add to stocks", "must need to add"]
    if any(k in query.lower() for k in new_product_keywords):
        context = get_new_product_suggestion_context()
        enriched_query = f"""
{context}
User Question: {query}
Suggest new frozen food products to add. Do NOT suggest existing products.
Give specific names with reasons. Consider Indian frozen food market trends.
"""
        try:
            result = llm.invoke(enriched_query)
            return result.content
        except Exception as e:
            if "429" in str(e) or "rate_limit" in str(e).lower():
                return "⚠️ Too many requests. Please wait 1 minute."
            return f"⚠️ Error: {str(e)}"

    # 3. Business advice
    if is_business_advice_question(query):
        return generate_business_advice(query)

    # 4. Delivery
    if is_delivery_question(query):
        return calculate_delivery_summary(query)

    # 5. Ranking
    if is_ranking_question(query):
        return calculate_top_products(query)

    # 6. Category
    if is_category_question(query):
        return calculate_category_summary(query)

    # 7. Month
    if is_month_question(query):
        return calculate_month_summary(query)

    # 8. Total profit
    if is_total_profit_question(query):
        product = _extract_product_name(query)
        if product is None:
            return "Please specify the product name clearly."
        total = calculate_total_profit(product)
        if total is None:
            return f"No data found for '{product}'."
        if total >= 0:
            return f"✅ Total profit for {product}: ₹{total:,.0f}"
        else:
            return f"❌ Total loss for {product}: ₹{abs(total):,.0f}"

    

    # 11. Product only → Pandas
    pandas_all = get_product_all_details(query)
    if pandas_all is not None:
        return pandas_all

    # 12. RAG fallback
    try:
        result = rag_chain.invoke({"input": query})
        return result["answer"]
    except Exception as e:
        if "429" in str(e) or "rate_limit" in str(e).lower():
            return "⚠️ Too many requests. Please wait 1 minute."
        return f"⚠️ Error: {str(e)}"

# ── CLI ───────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    
    print("=" * 55)
    print("  ❄️  Frozen Food Business Chatbot")
    print("  Type 'exit' to quit")
    print("=" * 55)
    while True:
        user_query = input("\nYou: ").strip()
        if user_query.lower() in ["exit", "quit", "bye"]:
            print("Goodbye!")
            break
        if not user_query:
            continue
        response = answer_query(user_query)
        print(f"\nAssistant:\n{response}")
