"""
Sanskrit Hash — Interactive CLI  (Combined Mode)
Core algorithm lives in sanskrit_hash_combined.py

Run individually:
  python chandas_hash.py     # ChandasHash only
  python arthaHashv1.py      # ArthaHash only
  python sanskrit_hash.py    # Combined (meaning-keyed prosodic hash)
"""

import os
import sys

if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

from sanskrit_hash_combined import SanskritHash, SanskritHashResult, _header, _section
from chandas_hash_base_algorithm import METER_REGISTRY


def clear_screen() -> None:
    os.system('cls' if os.name == 'nt' else 'clear')


def get_multiline_text() -> str:
    print("\n[1] ENTER TEXT")
    print("Type text below. Press Enter on an empty line to finish:")
    lines = []
    while True:
        try:
            line = input()
            if line == "":
                break
            lines.append(line)
        except EOFError:
            break
    return "\n".join(lines)


def get_meter_choice() -> str:
    print("\n[2] SELECT METER (for ChandasHash stage)")
    print("-" * 68)
    sorted_meters = sorted(METER_REGISTRY.items(), key=lambda x: x[1])
    for idx, (name, k) in enumerate(sorted_meters, 1):
        print(f"  {idx:>2}. {name:<22}  ({k} syllables / block)")

    while True:
        choice = input("\nMeter ID (e.g. ANUSTUBH): ").upper().strip()
        if choice in METER_REGISTRY:
            return choice
        print("  Invalid meter. Please choose from the list above.")


def print_result(result: SanskritHashResult) -> None:
    print()
    _section("STAGE 1  —  ArthaHash  (Semantic Analysis)")
    print(f"  Tokens ({len(result.tokens)})  : {' . '.join(result.tokens)}")
    print()

    if result.analyzed:
        print(f"  {'TOKEN':<18} {'POS':<14} CASE / TENSE")
        print(f"  {'-'*18} {'-'*14} {'-'*12}")
        for t in result.analyzed:
            extra = t.get('case') or t.get('tense') or '-'
            print(f"  {t['raw']:<18} {t['pos']:<14} {extra}")
        print()

    if result.graph_edges:
        print("  Karaka Relations:")
        for e in result.graph_edges:
            src_idx = int(e['source'][1:])
            tgt_idx = int(e['target'][1:])
            src = result.tokens[src_idx] if src_idx < len(result.tokens) else e['source']
            tgt = result.tokens[tgt_idx] if tgt_idx < len(result.tokens) else e['target']
            print(f"    [{src}] --({e['relation']})--> [{tgt}]  [{e['confidence']}]")
        print()
    else:
        print("  (no karaka relations detected)")
        print()

    print(f"  Semantic Salt  : {result.semantic_salt}")
    print(f"  Hybrid Hash    : {result.hybrid_hash}")

    _section(f"STAGE 2  —  ChandasHash  (Meter: {result.meter}, "
             f"Block: {result.block_size} syllables)")
    print(f"  Salt used (from Stage 1) :")
    print(f"    {result.semantic_salt}")

    _section("FINAL DIGEST  (256-bit, Meaning-Keyed Prosodic Hash)")
    print(f"  {result.digest}")
    print("=" * 68)


def interactive_menu() -> None:
    clear_screen()
    _header("SANSKRIT HASH  —  COMBINED  (Meaning-Keyed Prosodic Hash)")
    print()
    print("  Pipeline: ArthaHash (semantic) -> salt -> ChandasHash (prosodic)")
    print()
    print("  Run separately:")
    print("    python chandas_hash.py   — ChandasHash only")
    print("    python arthaHashv1.py    — ArthaHash only")

    sh = SanskritHash()

    while True:
        print()
        text = get_multiline_text()
        if not text.strip():
            print("Input was empty.")
            if input("Retry? (Y/N): ").upper() == 'Y':
                continue
            break

        meter = get_meter_choice()

        print("\n[3] PROCESSING...")
        print("=" * 68)

        try:
            result = sh.hash(text, meter=meter)
            print_result(result)
        except Exception as exc:
            print(f"\n  Error: {exc}")

        print("\nHash another input? (Y to continue, any other key to exit)")
        if input("> ").upper() != 'Y':
            print("\nExiting Sanskrit Hash.")
            break

        clear_screen()
        _header("SANSKRIT HASH  —  COMBINED  (Meaning-Keyed Prosodic Hash)")


if __name__ == "__main__":
    interactive_menu()
