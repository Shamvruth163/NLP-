"""
clause_rewriter.py - Rewrites top N risky clauses using local Ollama.
"""

import json
from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, SystemMessage

SYSTEM_PROMPT = (
    "You are an expert contract lawyer. You will be given a risky contract clause.\n"
    "Your task:\n"
    "1. Identify what makes it risky or unfair.\n"
    "2. Rewrite it using balanced, professional legal language protecting BOTH parties.\n"
    "3. Explain in plain English what you changed and why.\n\n"
    "Respond ONLY with raw JSON — no markdown, no extra text:\n"
    '{"rewritten_clause": "<full rewritten text>", '
    '"changes_explanation": "<2-3 sentence plain English explanation>"}\n\n'
    "This is legal analysis only, not legal advice."
)


def rewrite_top_clauses(results, top_n=3, model_name="mistral"):
    llm = ChatOllama(model=model_name, temperature=0.1)
    candidates = [r for r in results if r.risk_score >= 4][:top_n]

    if not candidates:
        print("[INFO] No clauses above risk threshold need rewriting.")
        return []

    rewrites = []

    for result in candidates:
        print(f"[INFO] Rewriting: {result.clause_type} (score {result.risk_score}) ...")
        user_msg = (
            f"CLAUSE TYPE: {result.clause_type}\n"
            f"RISK SCORE: {result.risk_score}/10\n"
            f"ISSUES: {'; '.join(result.issues)}\n\n"
            f"ORIGINAL CLAUSE:\n{result.original_text}\n\n"
            "Rewrite this clause to be balanced and fair to both parties."
        )
        try:
            response = llm.invoke([
                SystemMessage(content=SYSTEM_PROMPT),
                HumanMessage(content=user_msg),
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
            data = json.loads(raw)
            rewrites.append({
                "clause_type": result.clause_type,
                "original_text": result.original_text,
                "risk_score": result.risk_score,
                "risk_level": result.risk_level,
                "issues": result.issues,
                "rewritten_clause": data.get("rewritten_clause", result.suggested_revision),
                "changes_explanation": data.get("changes_explanation", ""),
            })
        except Exception as e:
            print(f"[WARNING] Rewrite failed for {result.clause_type}: {e}")
            rewrites.append({
                "clause_type": result.clause_type,
                "original_text": result.original_text,
                "risk_score": result.risk_score,
                "risk_level": result.risk_level,
                "issues": result.issues,
                "rewritten_clause": result.suggested_revision,
                "changes_explanation": "Revision generated during risk analysis.",
            })

    return rewrites
