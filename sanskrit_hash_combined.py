"""
SANSKRIT HASH — COMBINED  (Meaning-Keyed Prosodic Hash)
========================================================

Combines ArthaHash V1 and ChandasHash into a single, stronger fingerprint
using a two-stage pipeline:

  Stage 1 — ArthaHash (Semantic Analysis)
      Text → NLP pipeline → karaka dependency graph
      → semantic_hash  (SHA-256 of the sorted graph, order-independent)

  Stage 2 — ChandasHash (Prosodic Compression, keyed by meaning)
      Text + semantic_hash (as salt) → syllabify → 3-bit classify
      → meter-blocked compression → 256-bit digest

WHY THIS IS STRONGER THAN EITHER ALONE:
  • ChandasHash alone   — sensitive to prosodic structure, blind to meaning.
                          Two texts with the same syllable-weight pattern collide.
  • ArthaHash alone     — sensitive to meaning, uses standard SHA-256 internally.
                          Word order doesn't change the Semantic Hash.
  • Combined            — the compression function is *keyed* to the meaning.
                          A collision now requires fooling BOTH the NLP graph AND
                          the prosodic compression simultaneously.
                          Word order, prosodic structure, AND semantic content
                          all independently contribute to the final digest.

PROPERTIES:
  ✓ Deterministic           same text + meter → same digest every time
  ✓ Meaning-sensitive       change one karaka relation → completely different digest
  ✓ Structure-sensitive     change syllable weight → completely different digest
  ✓ Word-order-sensitive    ChandasHash sees the full text, not the sorted graph
  ✓ Salt-free by design     the semantic hash IS the salt (auto-derived from content)
  ✓ Meter-parameterised     11 Vedic/Classical meters available

STANDALONE USAGE:
  python chandas_hash.py     # ChandasHash only
  python arthaHashv1.py      # ArthaHash only
  python sanskrit_hash.py    # Combined (this module's CLI)
"""

import sys
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

from dataclasses import dataclass
from typing import List, Dict, Optional

from chandas_hash_base_algorithm import ChandasHash, METER_REGISTRY
from arthahash_v1_base_algorithm import compute as _artha_compute, ArthaHashResult


# ==============================================================================
# RESULT TYPE
# ==============================================================================

@dataclass
class SanskritHashResult:
    """Full output of the combined Sanskrit Hash pipeline."""
    digest:          str
    semantic_salt:   str
    hybrid_hash:     str
    meter:           str
    block_size:      int
    tokens:          List[str]
    graph_edges:     List[Dict]
    analyzed:        List[Dict]
    # artha trace
    normalized_text: str       = ""
    resolved_text:   str       = ""
    node_hashes:     List[Dict] = None
    # chandas trace
    syllables:       List[str]  = None
    features:        List[int]  = None
    total_blocks:    int        = 0

    def __post_init__(self):
        if self.node_hashes is None:
            self.node_hashes = []
        if self.syllables is None:
            self.syllables = []
        if self.features is None:
            self.features = []


# ==============================================================================
# COMBINED HASH ENGINE
# ==============================================================================

class SanskritHash:
    """
    Meaning-Keyed Prosodic Hash.

    Usage:
        sh = SanskritHash()
        result = sh.hash("रामः फलम् खादति", meter="ANUSTUBH")
        print(result.digest)      # 64-char hex (256 bits)
        print(result.semantic_salt)  # the ArthaHash semantic hash used as salt
    """

    def __init__(self) -> None:
        self._chandas = ChandasHash()

    def hash(self, text: str, meter: str = "ANUSTUBH") -> SanskritHashResult:
        """
        Compute the combined Sanskrit Hash digest.

        Pipeline:
          1. Run ArthaHash on `text` to get a meaning-derived semantic hash.
          2. Use that semantic hash as the salt for ChandasHash.
          3. ChandasHash compresses the full text with that salt.

        Args:
            text  : Input Sanskrit (or any) text.
            meter : Vedic/Classical meter that sets the ChandasHash block size.

        Returns:
            SanskritHashResult with the final digest and all intermediate data.
        """
        meter = meter.upper()
        if meter not in METER_REGISTRY:
            raise ValueError(
                f"Unknown meter '{meter}'. "
                f"Choose from: {list(METER_REGISTRY.keys())}"
            )

        # ── Stage 1: ArthaHash — derive the semantic salt ─────────────────────
        artha: ArthaHashResult = _artha_compute(text, verbose=False)
        semantic_salt = artha.semantic_hash

        # ── Stage 2: ChandasHash — prosodic compression keyed by meaning ──────
        chandas_trace = self._chandas.trace(text, salt=semantic_salt, meter=meter)

        return SanskritHashResult(
            digest           = chandas_trace["digest"],
            semantic_salt    = semantic_salt,
            hybrid_hash      = artha.hybrid_hash,
            meter            = meter,
            block_size       = METER_REGISTRY[meter],
            tokens           = artha.tokens,
            graph_edges      = artha.graph_edges,
            analyzed         = artha.analyzed,
            normalized_text  = artha.normalized_text,
            resolved_text    = artha.resolved_text,
            node_hashes      = artha.node_hashes,
            syllables        = chandas_trace["syllables"],
            features         = chandas_trace["features"],
            total_blocks     = chandas_trace["total_blocks"],
        )

    def hash_verbose(self, text: str, meter: str = "ANUSTUBH") -> SanskritHashResult:
        """
        Same as hash() but prints a detailed stage-by-stage breakdown.
        """
        meter = meter.upper()

        _header("SANSKRIT HASH  —  COMBINED PIPELINE")

        # ── Stage 1 ───────────────────────────────────────────────────────────
        _section("STAGE 1  —  ArthaHash  (Semantic Analysis)")
        artha: ArthaHashResult = _artha_compute(text, verbose=False)

        print(f"  Tokens ({len(artha.tokens)})  : {' . '.join(artha.tokens)}")
        print()

        if artha.analyzed:
            print(f"  {'TOKEN':<18} {'POS':<14} CASE / TENSE")
            print(f"  {'-'*18} {'-'*14} {'-'*12}")
            for t in artha.analyzed:
                extra = t.get('case') or t.get('tense') or '-'
                print(f"  {t['raw']:<18} {t['pos']:<14} {extra}")
            print()

        if artha.graph_edges:
            print("  Karaka Relations:")
            for e in artha.graph_edges:
                src = artha.tokens[int(e['source'][1:])]
                tgt = artha.tokens[int(e['target'][1:])]
                print(f"    [{src}] --({e['relation']})--> [{tgt}]  [{e['confidence']}]")
            print()

        print(f"  Semantic Salt  : {artha.semantic_hash}")
        print(f"  Hybrid Hash    : {artha.hybrid_hash}")

        # ── Stage 2 ───────────────────────────────────────────────────────────
        _section(f"STAGE 2  —  ChandasHash  (Meter: {meter}, "
                 f"Block: {METER_REGISTRY[meter]} syllables)")
        print(f"  Salt (from Stage 1 semantic hash) :")
        print(f"    {artha.semantic_hash}")
        print()

        digest = self._chandas.hash(text, salt=artha.semantic_hash, meter=meter)

        _section("FINAL DIGEST  (256-bit)")
        print(f"  {digest}")
        print("=" * 68)

        return SanskritHashResult(
            digest        = digest,
            semantic_salt = artha.semantic_hash,
            hybrid_hash   = artha.hybrid_hash,
            meter         = meter,
            block_size    = METER_REGISTRY[meter],
            tokens        = artha.tokens,
            graph_edges   = artha.graph_edges,
            analyzed      = artha.analyzed,
        )


# ==============================================================================
# PRINT HELPERS
# ==============================================================================

def _header(title: str) -> None:
    print("=" * 68)
    print(f"  {title}")
    print("=" * 68)


def _section(title: str) -> None:
    print(f"\n{'-' * 68}")
    print(f"  {title}")
    print(f"{'-' * 68}")


# ==============================================================================
# SELF-TEST
# ==============================================================================

if __name__ == "__main__":
    sh = SanskritHash()

    samples = [
        ("रामः फलम् खादति",   "ANUSTUBH",  "Agent eats object (SOV)"),
        ("फलम् रामः खादति",   "ANUSTUBH",  "Same meaning, OSV order"),
        ("सः तत्र गच्छति",    "GAYATRI",   "Pronoun as agent"),
        ("The quick brown fox", "TRISTUBH",  "English text"),
    ]

    for text, meter, note in samples:
        print()
        result = sh.hash_verbose(text, meter=meter)
        print(f"\n  Note: {note}")
        print(f"  Digest : {result.digest}")
        print(f"  Salt   : {result.semantic_salt[:32]}...")
        print()

    # ── Demonstrate the key security property ─────────────────────────────
    _header("SECURITY PROPERTY DEMO")

    r1 = sh.hash("रामः फलम् खादति",  meter="ANUSTUBH")  # Ram eats fruit
    r2 = sh.hash("फलम् रामः खादति",  meter="ANUSTUBH")  # same meaning, diff order
    r3 = sh.hash("रामः फलम् ददाति",  meter="ANUSTUBH")  # Ram gives fruit (diff verb)

    print(f"\n  Text 1 (SOV)         : रामः फलम् खादति")
    print(f"  Text 2 (OSV, same)   : फलम् रामः खादति")
    print(f"  Text 3 (diff meaning): रामः फलम् ददाति")
    print()
    print(f"  Digest 1 : {r1.digest}")
    print(f"  Digest 2 : {r2.digest}")
    print(f"  Digest 3 : {r3.digest}")
    print()
    print(f"  Salt 1   : {r1.semantic_salt[:32]}...")
    print(f"  Salt 2   : {r2.semantic_salt[:32]}...  <- same as Salt 1 (meaning matches)")
    print(f"  Salt 3   : {r3.semantic_salt[:32]}...  <- different (verb changed)")
    print()
    print(f"  Digest 1 == Digest 2 (same meaning, different word order) : {r1.digest == r2.digest}")
    print(f"  Digest 1 == Digest 3 (different meaning)                  : {r1.digest == r3.digest}")
    print("=" * 68)
