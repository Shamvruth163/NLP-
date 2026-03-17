"""
contract_analyzer.py
--------------------
Orchestrates the full pipeline:
  load_contract → detect_clauses → score_clauses → rewrite → report

100% local — no API key needed.
"""

from pathlib import Path
from utils.pdf_loader import load_contract
from clause_detector import detect_clauses
from risk_scorer import score_clauses, RiskResult
from clause_rewriter import rewrite_top_clauses

CRITICAL_CLAUSE_TYPES = {
    "Payment Terms", "Termination", "Liability", "Confidentiality",
    "Force Majeure", "Indemnification", "Dispute Resolution",
    "Intellectual Property", "Governing Law",
}


def _detect_missing(results: list[RiskResult]) -> list[str]:
    found = {r.clause_type for r in results}
    return sorted(CRITICAL_CLAUSE_TYPES - found)


def _build_table(results: list[RiskResult]) -> str:
    header = (
        "| # | Clause Type | Risk Score | Risk Level | Key Issue | Suggested Revision |\n"
        "|---|-------------|:----------:|:----------:|-----------|-------------------|\n"
    )
    rows = []
    for i, r in enumerate(results, 1):
        issue = r.issues[0].replace("|", "\\|") if r.issues else "None"
        revision = r.suggested_revision[:180].replace("|", "\\|")
        if len(r.suggested_revision) > 180:
            revision += "…"
        rows.append(
            f"| {i} | **{r.clause_type}** | {r.risk_score}/10 | {r.risk_level} "
            f"| {issue} | {revision} |"
        )
    return header + "\n".join(rows)


def _build_report(
    results: list[RiskResult],
    missing: list[str],
    rewrites: list[dict],
) -> str:
    total = len(results)
    high = sum(1 for r in results if r.risk_level == "High")
    mod  = sum(1 for r in results if r.risk_level == "Moderate")
    low  = sum(1 for r in results if r.risk_level == "Low")
    avg  = sum(r.risk_score for r in results) / total if total else 0

    lines = [
        "# Contract Ghostwriter — Analysis Report",
        "",
        "> ⚠️ *This report is for analytical purposes only. Not legal advice.*",
        "",
        "---",
        "## Executive Summary",
        "",
        "| Metric | Value |",
        "|--------|-------|",
        f"| Total clauses analysed | **{total}** |",
        f"| 🔴 High-risk (7–10) | **{high}** |",
        f"| 🟡 Moderate-risk (4–6) | **{mod}** |",
        f"| 🟢 Low-risk (1–3) | **{low}** |",
        f"| Average risk score | **{avg:.1f} / 10** |",
        f"| Missing critical clauses | **{len(missing)}** |",
        "",
    ]

    if missing:
        lines += [
            "## ⛔ Missing Critical Clauses",
            "",
            "These standard protective clauses were **not found** in this contract:",
            "",
        ] + [f"- **{m}**" for m in missing] + [""]

    lines += [
        "---",
        "## Clause Risk Table",
        "",
        _build_table(results),
        "",
        "---",
        "",
    ]

    if rewrites:
        lines += ["## ✍️ Top High-Risk Clause Rewrites", ""]
        for rw in rewrites:
            preview = rw["original_text"][:350]
            if len(rw["original_text"]) > 350:
                preview += "…"
            lines += [
                f"### {rw['clause_type']} — Score: {rw['risk_score']}/10",
                "",
                "**Original:**",
                f"> {preview}",
                "",
                "**Suggested Revision:**",
                f"```\n{rw['rewritten_clause']}\n```",
                "",
                f"**What changed:** {rw['changes_explanation']}",
                "",
                "---",
                "",
            ]

    return "\n".join(lines)


def analyze_contract(
    file_path: str,
    model_name: str = "mistral",
    rewrite_top_n: int = 3,
) -> tuple[str, list[RiskResult], list[dict]]:
    """
    Full contract analysis pipeline.

    Args:
        file_path     : Path to .pdf or .txt contract.
        model_name    : Ollama model name (mistral, llama3, phi3, etc.)
        rewrite_top_n : Number of top risky clauses to rewrite.

    Returns:
        (markdown_report, risk_results, rewrites)
    """
    paragraphs = load_contract(file_path)
    clauses    = detect_clauses(paragraphs, model_name=model_name)

    if not clauses:
        return "# No clauses detected.\n\nCheck the document is text-based.", [], []

    results  = score_clauses(clauses, model_name=model_name)
    rewrites = rewrite_top_clauses(results, top_n=rewrite_top_n, model_name=model_name)
    missing  = _detect_missing(results)
    report   = _build_report(results, missing, rewrites)

    return report, results, rewrites
