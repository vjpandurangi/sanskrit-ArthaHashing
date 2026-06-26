"""
ChandasHash — Interactive CLI
Core algorithm lives in chandas_hash_base_algorithm.py
"""

import os
import sys
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

from chandas_hash_base_algorithm import ChandasHash, METER_REGISTRY


def clear_screen() -> None:
    os.system('cls' if os.name == 'nt' else 'clear')


def print_header() -> None:
    print("=" * 70)
    print(f"{'CHANDAS HASH v2  —  PROSODY-DRIVEN 256-BIT HASH':^70}")
    print("=" * 70)


def get_multiline_text() -> str:
    print("\n[1] ENTER TEXT")
    print("Type text below. Press Enter on an empty line to finish:")
    lines = []
    while True:
        line = input()
        if line == "":
            break
        lines.append(line)
    return "\n".join(lines)


def get_meter_choice() -> str:
    print("\n[2] SELECT METER (CHANDAS)")
    print("-" * 70)
    sorted_meters = sorted(METER_REGISTRY.items(), key=lambda x: x[1])
    for idx, (name, k) in enumerate(sorted_meters, 1):
        print(f"  {idx:>2}. {name:<22}  ({k} syllables / block)")

    while True:
        choice = input("\nMeter ID (e.g. GAYATRI): ").upper().strip()
        if choice in METER_REGISTRY:
            return choice
        print("  Invalid meter. Please choose from the list above.")


def interactive_menu() -> None:
    clear_screen()
    print_header()

    chandas = ChandasHash()

    while True:
        print("\n--- NEW HASH SESSION ---")

        text = get_multiline_text()
        if not text.strip():
            print("Input was empty.")
            if input("Retry? (Y/N): ").upper() == 'Y':
                continue
            break

        mid = get_meter_choice()

        print("\n[3] SALT (optional — leave empty for none)")
        salt = input("Salt: ")

        print("\n[4] RESULT")
        print("-" * 70)
        try:
            digest = chandas.hash(text, salt=salt, meter=mid)
            k = METER_REGISTRY[mid]

            print(f"  Input size  : {len(text)} characters")
            print(f"  Meter       : {mid}  ({k} syllables / block)")
            print(f"  Salt        : {'yes' if salt else 'none'}")
            print(f"{'─'*70}")
            print(f"  CHANDAS HASH (256-bit):")
            print(f"  {digest}")
            print("=" * 70)

        except Exception as exc:
            print(f"  Error: {exc}")

        print("\nHash another input? (Y to continue, any other key to exit)")
        if input("> ").upper() != 'Y':
            print("Exiting ChandasHash.")
            break

        clear_screen()
        print_header()


if __name__ == "__main__":
    interactive_menu()
