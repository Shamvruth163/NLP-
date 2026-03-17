"""
risk_scorer.py - RAG-powered risk analysis, fully LOCAL, no API key needed.
"""

import json
from pathlib import Path
from typing import Any

from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from langchain_core.messages import HumanMessage
from langchain_ollama import ChatOllama
from pydantic import BaseModel, Field


class RiskResult(BaseModel):
    clause_type: str
    original_text: str
    risk_score: int = Field(ge=1, le=10)
    risk_level: str
    issues: list[str]
    suggested_revision: str


_BENCHMARK_PATH = Path(__file__).parent / "benchmarks" / "fair_terms_knowledge_base.txt"
_PROMPT_PATH    = Path(__file__).parent / "prompts" / "legal_analysis_prompt.txt"


def _load_vectorstore() -> FAISS:
    if not _BENCHMARK_PATH.exists():
        raise FileNotFoundError(f"Benchmark not found: {_BENCHMARK_PATH}")
    raw = _BENCHMARK_PATH.read_text(encoding="utf-8")
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=600, chunk_overlap=80,
        separators=["\n\n---\n\n", "\n\n", "\n", " "],
    )
    chunks = splitter.split_text(raw)
    docs = [Document(page_content=c) for c in chunks]
    embeddings = HuggingFaceEmbeddings(
        model_name="all-MiniLM-L6-v2",
        model_kwargs={"device": "cpu"},
    )
    store = FAISS.from_documents(docs, embeddings)
    print(f"[INFO] Vector store ready: {len(docs)} chunks.")
    return store


def _retrieve_benchmarks(store: FAISS, clause_text: str, k: int = 3) -> str:
    docs = store.similarity_search(clause_text, k=k)
    return "\n\n---\n\n".join(d.page_content for d in docs)


def _analyse_clause(llm, prompt_template, clause, benchmark_context):
    prompt = prompt_template.format(
        clause_text=clause["text"],
        benchmark_context=benchmark_context,
    )
    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        raw = response.content.strip()
        if "```" in raw:
            parts = raw.split("```")
            raw = parts[1] if len(parts) > 1 else parts[0]
            if raw.startswith("json"):
                raw = raw[4:]
        start = raw.find("{")
        end = raw.rfind("}") + 1
        if start >= 0 and end > start:
            raw = raw[start:end]
        data = json.loads(raw)
        score = max(1, min(10, int(data.get("risk_score", 5))))
        risk_level = "Low" if score <= 3 else "Moderate" if score <= 6 else "High"
        return RiskResult(
            clause_type=data.get("clause_type", clause.get("clause_type", "Other")),
            original_text=clause["text"],
            risk_score=score,
            risk_level=risk_level,
            issues=data.get("issues", []),
            suggested_revision=data.get("suggested_revision", ""),
        )
    except json.JSONDecodeError:
        print(f"[WARNING] Bad JSON for clause: {clause.get('clause_type')}")
        return None
    except Exception as e:
        print(f"[WARNING] Error scoring clause {clause.get('clause_type')}: {e}")
        return None


def score_clauses(clauses, model_name="mistral"):
    if not clauses:
        print("[INFO] No clauses to score.")
        return []
    store = _load_vectorstore()
    prompt_template = _PROMPT_PATH.read_text(encoding="utf-8")
    llm = ChatOllama(model=model_name, temperature=0)
    results = []
    for clause in clauses:
        print(f"[INFO] Scoring: {clause.get('clause_type', 'Unknown')} ...")
        context = _retrieve_benchmarks(store, clause["text"])
        result = _analyse_clause(llm, prompt_template, clause, context)
        if result:
            results.append(result)
    results.sort(key=lambda r: r.risk_score, reverse=True)
    high = sum(1 for r in results if r.risk_level == "High")
    print(f"[INFO] Scored {len(results)} clauses. High-risk: {high}.")
    return results
