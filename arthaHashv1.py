"""
ArthaHash V1 — Interactive CLI
Core algorithm lives in arthahash_v1_base_algorithm.py
"""

import sys
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

from arthahash_v1_base_algorithm import compute, ArthaHashResult


def get_multiline_input() -> str:
    print("\nEnter Sanskrit text (multiline supported).")
    print("Press Enter on an empty line to finish.\n")
    lines = []
    while True:
        try:
            line = input()
            if line.strip() == "":
                break
            lines.append(line)
        except EOFError:
            break
    return "\n".join(lines)


def print_result(result: ArthaHashResult) -> None:
    print("\n" + "=" * 64)
    print(f"  Tokens ({len(result.tokens)}): {' · '.join(result.tokens)}")
    print()

    if result.analyzed:
        print(f"  {'TOKEN':<18} {'POS':<14} CASE/TENSE")
        print(f"  {'─'*18} {'─'*14} {'─'*10}")
        for t in result.analyzed:
            extra = t.get('case') or t.get('tense') or '—'
            print(f"  {t['raw']:<18} {t['pos']:<14} {extra}")
        print()

    if result.graph_edges:
        print("  Dependency Relations:")
        for e in result.graph_edges:
            print(f"    {e['source']} --({e['relation']})--> {e['target']}"
                  f"  [{e['confidence']}]")
        print()

    print(f"  Semantic Hash  (Concept ID)  :")
    print(f"    {result.semantic_hash}")
    print(f"  Hybrid Hash    (Document ID) :")
    print(f"    {result.hybrid_hash}")
    print("=" * 64)


def main() -> None:
    print("=" * 64)
    print(f"{'ArthaHash V1  —  Dual-Mode Sanskrit Semantic Engine':^64}")
    print("=" * 64)

    while True:
        try:
            text = get_multiline_input()
            if not text.strip():
                print("Exiting.")
                break

            result = compute(text, verbose=False)
            print_result(result)

            print("\nHash another text? (Y to continue, any other key to exit)")
            if input("> ").upper() != 'Y':
                print("Exiting ArthaHash.")
                break

        except KeyboardInterrupt:
            print("\nExiting.")
            break


if __name__ == "__main__":
    main()
