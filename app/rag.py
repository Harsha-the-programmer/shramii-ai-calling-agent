"""RAG: answers customer questions only from data/faq.json."""
import json
import re
from functools import lru_cache

from fastembed import TextEmbedding
from langchain_core.embeddings import Embeddings
from langchain_core.vectorstores import InMemoryVectorStore

from app import mongo
from app.config import MODEL_FOLDER, PROJECT_FOLDER
from app.llm import ModelError
from app.models import FaqAnswer

EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
THRESHOLD = 0.20     # blocks unrelated questions; see scripts/check_threshold.py
TOP_RESULTS = 3

SYSTEM_PROMPT = """Answer the customer's question using only the FAQ entries given.
First decide if an entry directly answers this exact question. A similar topic is not enough:
the visit charge is not the cost of a repair. If no entry answers it, set answer_found to false
and answer to null. Never invent a price or a policy. Reply in the customer's language."""


class LocalEmbeddings(Embeddings):
    """Lets LangChain use the small fastembed model, which runs on this computer."""

    def __init__(self):
        self.model = TextEmbedding(EMBEDDING_MODEL, cache_dir=str(MODEL_FOLDER))

    def embed_documents(self, texts):
        return [vector.tolist() for vector in self.model.embed(texts)]

    def embed_query(self, text):
        return self.embed_documents([text])[0]


@lru_cache      # load the model and the FAQ only once
def get_vector_store():
    entries = json.loads((PROJECT_FOLDER / "data" / "faq.json").read_text(encoding="utf-8"))
    store = InMemoryVectorStore(LocalEmbeddings())
    store.add_texts([entry["text"] for entry in entries], ids=[entry["id"] for entry in entries])
    return store


def search_faq(question):
    """Return the closest FAQ entries with their similarity scores."""
    return get_vector_store().similarity_search_with_score(question, k=TOP_RESULTS)


def numbers_in(text):
    return {int(number) for number in re.findall(r"\d+", text)}


def find_answer(question, llm):
    """Return (answer, reason). The answer is None when the FAQ does not contain it."""
    results = search_faq(question)
    best_score = results[0][1]
    if best_score < THRESHOLD:
        return None, f"No similar FAQ entry (best score {best_score:.2f})"

    faq_text = "\n".join(f"- {document.page_content}" for document, _ in results)
    result = llm.ask(FaqAnswer, SYSTEM_PROMPT, f"FAQ entries:\n{faq_text}\n\nQuestion: {question}")
    if not result.answer_found or not result.answer:
        return None, f"FAQ entries were similar (best score {best_score:.2f}) but do not answer the question"
    if not numbers_in(result.answer) <= numbers_in(faq_text):
        return None, "The answer contained a number that is not in the FAQ"
    return result.answer, f"Answered from the FAQ (best score {best_score:.2f})"


def answer_question(state, phone, llm):
    """Graph node: answer the question, or say that we do not know."""
    visit = state["visit"]
    question = state["details"]["customer_question"]
    try:
        answer, reason = find_answer(question, llm)
        error = None
    except ModelError as model_error:
        answer, reason, error = None, "The model failed", str(model_error)

    mongo.log_decision(visit, "faq", "answered" if answer else "not answered", reason, {"question": question, "error": error})
    if answer:
        phone.say(answer)
        return {"question_unanswered": False}
    phone.say("I am sorry, I do not know the answer to that. I will pass your question to our team.")
    return {"question_unanswered": True, "model_error": error}
