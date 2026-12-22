"""Local retrieval and extractive answer generation from a small curated corpus."""
import json
import os
import re
from functools import lru_cache
from pathlib import Path

DOCUMENTS = json.loads(Path(__file__).with_name("knowledge.json").read_text(encoding="utf-8"))


def tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z]+", text.lower()))


@lru_cache(maxsize=1)
def semantic_store():
    """Build a local Chroma index with Sentence Transformers embeddings."""
    import chromadb
    from sentence_transformers import SentenceTransformer
    encoder = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    client = chromadb.PersistentClient(path=str(Path(__file__).resolve().parents[1] / "chroma_data"))
    collection = client.get_or_create_collection("disaster_guidance_v1")
    texts = [d["title"] + ". " + d["text"] for d in DOCUMENTS]
    vectors = encoder.encode(texts).tolist()
    collection.upsert(ids=[d["id"] for d in DOCUMENTS], documents=texts,
                      embeddings=vectors, metadatas=[{"hazards": "|".join(d["hazards"])} for d in DOCUMENTS])
    return encoder, collection


@lru_cache(maxsize=1)
def generator():
    from transformers import pipeline
    return pipeline("text2text-generation", model="google/flan-t5-small", device=-1)


def semantic_guidance(query: str, hazard: str) -> dict:
    encoder, collection = semantic_store()
    result = collection.query(query_embeddings=[encoder.encode(query).tolist()], n_results=len(DOCUMENTS))
    by_id = {d["id"]: d for d in DOCUMENTS}
    docs = [by_id[i] for i in result["ids"][0]
            if i in by_id and (not hazard or hazard.lower() in {h.lower() for h in by_id[i]["hazards"]})][:2]
    if not docs:
        return {"answer": "No matching guidance found. Consult the relevant local authority.",
                "sources": [], "method": "Chroma semantic retrieval"}
    context = " ".join(f'[{i}] {d["text"]}' for i, d in enumerate(docs, 1))
    answer = context
    method = "Chroma semantic retrieval with extractive response"
    if os.getenv("RAG_GENERATE") == "1":
        prompt = f"Using only this guidance, briefly answer the question. Guidance: {context} Question: {query}"
        answer = generator()(prompt, max_new_tokens=120, do_sample=False)[0]["generated_text"]
        method = "Chroma retrieval with FLAN-T5 generated draft; verify against sources"
    return {"answer": answer, "sources": [{"citation": i, "title": d["title"], "url": d["url"]}
            for i, d in enumerate(docs, 1)], "method": method}


def retrieve_guidance(query: str, hazard: str = "") -> dict:
    if os.getenv("RAG_MODE") == "semantic":
        return semantic_guidance(query, hazard)
    query_tokens = tokens(query)
    ranked = []
    for doc in DOCUMENTS:
        if hazard and hazard.lower() not in {h.lower() for h in doc["hazards"]}:
            continue
        overlap = len(query_tokens & tokens(doc["title"] + " " + doc["text"] + " " + " ".join(doc["hazards"])))
        if overlap or hazard:
            ranked.append((overlap, doc))
    ranked.sort(key=lambda entry: -entry[0])
    sources = [doc for _, doc in ranked[:3]]
    return {"answer": " ".join(f'{doc["text"]} [{i}]' for i, doc in enumerate(sources, 1))
            if sources else "No matching guidance found. Consult the relevant local authority.",
            "sources": [{"citation": i, "title": doc["title"], "url": doc["url"]}
                        for i, doc in enumerate(sources, 1)],
            "method": "Local keyword retrieval with extractive response"}
