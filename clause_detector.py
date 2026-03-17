"""
clause_detector.py - Uses local Ollama to detect legal clauses in contract paragraphs.
"""

import json
from typing import Any
from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, SystemMessage

CLAUSE_CATEGORIES = [
    "Payment Terms", "Termination", "Liability", "Confidentiality",
    "Force Majeure", "Indemnification", "Dispute Resolution",
    "Intellectual Property", "Governing Law", "Auto-Renewal",
    "Warranties", "Penalties", "Deadlines", "Scope of Work", "Other",
]

SYSTEM_PROMPT = (
    "You are a contract lawyer. Given a paragraph from a legal contract, "
    "determine if it contains a legal clause.\n\n"
    "If YES, respond with ONLY this JSON:\n"
    '{"is_clause": true, "clause_type": "<category>", "summary": "<one sentence>"}\n\n'
    "If NO (preamble, signature block, table of contents, etc), respond with ONLY:\n"
    '{"is_clause": false, "clause_type": null, "summary": null}\n\n'
    "Known categories: " + ", ".join(CLAUSE_CATEGORIES) + "\n"
    "Return raw JSON only. No markdown. No explanation."
)


def detect_clauses(paragraphs, model_name="mistral", max_paragraphs=60):
    llm = ChatOllama(model=model_name, temperature=0)
    clauses = []
    paragraphs = paragraphs[:max_paragraphs]

    for idx, para in enumerate(paragraphs):
        if len(para.split()) < 8:
            continue
        try:
            response = llm.invoke([
                SystemMessage(content=SYSTEM_PROMPT),
                HumanMessage(content=f"CONTRACT PARAGRAPH:\n{para}"),
            ])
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
            result = json.loads(raw)
            if result.get("is_clause"):
                clauses.append({
                    "clause_type": result.get("clause_type", "Other"),
                    "text": para,
                    "paragraph_id": idx,
                    "summary": result.get("summary", ""),
                })
        except json.JSONDecodeError:
            print(f"[WARNING] Non-JSON response for paragraph {idx}. Skipping.")
        except Exception as e:
            print(f"[WARNING] Error on paragraph {idx}: {e}")

    print(f"[INFO] Detected {len(clauses)} clauses from {len(paragraphs)} paragraphs.")
    return clauses
