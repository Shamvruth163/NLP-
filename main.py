"""
main.py
-------
CLI for Contract Ghostwriter (fully local, no API key).

Usage:
    python main.py --file contract.pdf
    python main.py --file contract.txt --model llama3 --rewrites 5
"""

import argparse
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(
        description="Contract Ghostwriter — local AI contract analyser (no API key)"
    )
    parser.add_argument("--file",     required=True, help="Path to .pdf or .txt contract")
    parser.add_argument("--model",    default="mistral", help="Ollama model (default: mistral)")
    parser.add_argument("--rewrites", type=int, default=3, help="Clauses to rewrite (default: 3)")
    parser.add_argument("--output",   default=None, help="Save report to this .md file")
    args = parser.parse_args()

    if not Path(args.file).exists():
        print(f"[ERROR] File not found: {args.file}")
        sys.exit(1)

    print("\n" + "=" * 55)
    print("  CONTRACT GHOSTWRITER  —  Local AI Analysis")
    print("=" * 55 + "\n")

    try:
        from contract_analyzer import analyze_contract
        report, results, rewrites = analyze_contract(
            file_path=args.file,
            model_name=args.model,
            rewrite_top_n=args.rewrites,
        )

        print("\n" + report)

        out = Path(args.output) if args.output else Path(args.file).with_suffix(".analysis.md")
        out.write_text(report, encoding="utf-8")
        print(f"\n[INFO] Report saved → {out}")

    except Exception as e:
        print(f"[ERROR] {e}")
        raise


if __name__ == "__main__":
    main()
