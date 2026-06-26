"""
ARTHAHASH V1 — BASE ALGORITHM  (Reference Implementation v2)
=============================================================

Meaning-sensitive fingerprinting of Sanskrit text via a lightweight
NLP pipeline (normalization → sandhi split → tokenize → morphology →
dependency graph → dual hash).

TWO OUTPUT MODES:
  Semantic Hash   SHA-256 of the sorted dependency graph — order-independent.
                  Paraphrases sharing the same karaka relations hash identically.
  Hybrid Hash     SHA-256(surface_hash ‖ semantic_hash) — order-sensitive.
                  Unique per document even when meaning is shared.

KARAKA ROLES (Paninian grammar):
  karta · karma · karana · sampradana · apadana · adhikarana · sambandha
"""

import hashlib
import json
import sys
import unicodedata
import re
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple

import sandhi_splitter

# Ensure the terminal can display Devanagari on Windows (cp1252 → utf-8)
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass


# ==============================================================================
# STAGE 1 — UNICODE NORMALIZATION
# ==============================================================================

_DANDA_RE = re.compile(r'[।॥\n\r]+')
_WS_RE    = re.compile(r'\s+')
_ZWS_RE   = re.compile(r'[​-\u200F­]')   # zero-width + soft-hyphen


def normalize(text: str) -> str:
    """
    Stage 1: NFC → strip zero-width chars → collapse dandas/newlines → single spaces.
    """
    text = unicodedata.normalize("NFC", text)
    text = _ZWS_RE.sub("", text)
    text = _DANDA_RE.sub(" ", text)
    text = _WS_RE.sub(" ", text).strip()
    return text


# ==============================================================================
# STAGE 1b — SANDHI SPLITTING (V2)
# ==============================================================================

def split_sandhi(text: str) -> str:
    """
    Stage 1b: Undo common Sanskrit sandhi before tokenization.

    Delegates to sandhi_splitter.resolve() which handles:
      Rule 1  visarga + voiced  → -o form   (रामो → रामः)
      Rule 2  avagraha          → two tokens (सोऽपि → सः अपि)
      Rule 3  -ir/-ur forms     → -iḥ/-uḥ   (अग्निर् → अग्निः)
      Rule 4  vowel sandhi in compounds     (महोत्सव → महा उत्सव)
    """
    return sandhi_splitter.resolve(text)


# ==============================================================================
# STAGE 2 — TOKENIZATION
# ==============================================================================

def tokenize(text: str) -> List[str]:
    """
    Stage 2: Whitespace tokenization after sandhi splitting.
    Punctuation is stripped from token boundaries but retained internally
    so the morphological analyzer can see the full surface form.
    """
    return [t for t in text.strip().split() if t]


# ==============================================================================
# STAGE 3 — MORPHOLOGICAL ANALYSIS
# ==============================================================================

@dataclass
class Token:
    raw:   str
    lemma: str
    pos:   str              = "unknown"
    case:  Optional[str]    = None
    tense: Optional[str]    = None


# ── Strip punctuation from token edges ────────────────────────────────────────
def _strip_punct(token: str) -> str:
    return token.strip(".,!?;।॥\"'()[]")


# ── Indeclinables (avyaya) ────────────────────────────────────────────────────
_INDECLINABLES: set = {
    # Temporal / spatial
    "यदा", "तदा", "अत्र", "तत्र", "कदा", "कुत्र", "सर्वत्र",
    # Particles
    "च", "अथ", "इति", "न", "नह", "अपि", "एव", "तु", "हि",
    "वा", "किञ्च", "परन्तु", "अथवा", "इव", "खलु", "नूनम्",
    # Conjunctions / adverbs
    "अतः", "अन्ते", "शनैः", "सर्वे", "यतः", "ततः", "सदा",
    "कदाचित्", "अचिरेण", "प्रायः",
}

# ── Pronoun table ─────────────────────────────────────────────────────────────
# Maps surface form → (lemma, case). Covers 1st/2nd/3rd person + demonstratives.
_PRONOUNS: Dict[str, Tuple[str, str, str]] = {
    # (lemma, case, number)
    # 3rd person (tat)
    "सः":    ("तद्", "nom", "sg"),
    "सा":    ("तद्", "nom", "sg"),
    "तत्":   ("तद्", "nom", "sg"),
    "तम्":   ("तद्", "acc", "sg"),
    "तान्":  ("तद्", "acc", "pl"),
    "तेन":   ("तद्", "inst", "sg"),
    "तस्य":  ("तद्", "gen", "sg"),
    "तस्मिन्": ("तद्", "loc", "sg"),
    "तेषाम्": ("तद्", "gen", "pl"),
    # Demonstrative (etat)
    "एषः":   ("एतद्", "nom", "sg"),
    "एषा":   ("एतद्", "nom", "sg"),
    "एतत्":  ("एतद्", "nom", "sg"),
    "एनम्":  ("एतद्", "acc", "sg"),
    # 1st person (asmad)
    "अहम्":  ("अस्मद्", "nom", "sg"),
    "माम्":  ("अस्मद्", "acc", "sg"),
    "मया":   ("अस्मद्", "inst", "sg"),
    "मम":    ("अस्मद्", "gen", "sg"),
    "मयि":   ("अस्मद्", "loc", "sg"),
    "वयम्":  ("अस्मद्", "nom", "pl"),
    "अस्मान्": ("अस्मद्", "acc", "pl"),
    # 2nd person (yusmad)
    "त्वम्": ("युष्मद्", "nom", "sg"),
    "त्वाम्": ("युष्मद्", "acc", "sg"),
    "त्वया": ("युष्मद्", "inst", "sg"),
    "तव":   ("युष्मद्", "gen", "sg"),
    "त्वयि": ("युष्मद्", "loc", "sg"),
    "यूयम्": ("युष्मद्", "nom", "pl"),
    # Relative / interrogative
    "यः":   ("यद्", "nom", "sg"),
    "कः":   ("किम्", "nom", "sg"),
    "किम्": ("किम्", "nom", "sg"),
}

# ── Verb suffixes: (suffix, features) — longer suffixes first ─────────────────
_VERB_SUFFIXES: List[Tuple[str, Dict]] = [
    ("न्ति",   {"tense": "lat", "person": "3", "number": "pl"}),
    ("न्तु",   {"tense": "lot", "person": "3", "number": "pl"}),  # imperative pl
    ("ताम्",   {"tense": "lot", "person": "3", "number": "du"}),
    ("तः",    {"tense": "lat", "person": "3", "number": "du"}),
    ("सि",    {"tense": "lat", "person": "2", "number": "sg"}),
    ("से",    {"tense": "lat", "person": "2", "number": "sg"}),
    ("ति",    {"tense": "lat", "person": "3", "number": "sg"}),
    ("ते",    {"tense": "lat", "person": "3", "number": "sg"}),   # ātmanepada
    ("अति",   {"tense": "lat", "person": "3", "number": "sg"}),
    ("यति",   {"tense": "lat", "person": "3", "number": "sg"}),   # causatives
    ("ामि",   {"tense": "lat", "person": "1", "number": "sg"}),
    ("ावे",   {"tense": "lat", "person": "1", "number": "du"}),
    ("ाम",    {"tense": "lat", "person": "1", "number": "pl"}),
]

# ── Noun suffixes: all 8 cases, multiple stem classes — longer first ──────────
_NOUN_SUFFIXES: List[Tuple[str, Dict]] = [
    # Trtiya (Instrumental)
    ("भिः",   {"case": "inst"}),
    ("ाभिः",  {"case": "inst"}),
    ("ेन",    {"case": "inst"}),
    ("ना",    {"case": "inst"}),
    # Chaturthi (Dative)
    ("ाय",    {"case": "dat"}),
    ("ायै",   {"case": "dat"}),
    ("भ्यः",  {"case": "dat"}),
    # Pancami (Ablative)
    ("ात्",   {"case": "abl"}),
    ("ाद्",   {"case": "abl"}),
    ("ेभ्यः", {"case": "abl"}),
    # Sasthi (Genitive)
    ("ाणाम्", {"case": "gen"}),
    ("ानाम्", {"case": "gen"}),
    ("ीनाम्", {"case": "gen"}),
    ("स्य",   {"case": "gen"}),
    ("ाया:",  {"case": "gen"}),
    # Saptami (Locative)
    ("ेषु",   {"case": "loc"}),
    ("ासु",   {"case": "loc"}),
    ("ाम्",   {"case": "loc"}),
    ("ाम",    {"case": "loc"}),
    ("ि",     {"case": "loc"}),
    # Dvitiya (Accusative)
    ("ान्",   {"case": "acc"}),
    ("ीन्",   {"case": "acc"}),
    ("म्",    {"case": "acc"}),
    ("ं",     {"case": "acc"}),
    # Prathama (Nominative) — shortest suffixes last to avoid shadowing above
    ("ाः",    {"case": "nom"}),
    ("ानि",   {"case": "nom"}),
    ("ाणि",   {"case": "nom"}),
    ("ः",     {"case": "nom"}),
    ("ा",     {"case": "nom"}),
    ("ि",     {"case": "nom"}),   # i-stem nom sg (same as loc; context disambiguates)
]


def _match_suffixes(word: str, table: List[Tuple[str, Dict]]) -> Optional[Dict]:
    for suffix, features in table:
        if word.endswith(suffix):
            return features
    return None


def analyze(token_str: str) -> Token:
    """
    Stage 3: Heuristic morphological analysis.

    Priority order:
      1. Pronoun lookup (exact surface form)
      2. Indeclinable lookup
      3. Verb suffix matching
      4. Noun suffix matching
      5. Fallback: pos='unknown'
    """
    lemma = _strip_punct(token_str)
    tok   = Token(raw=token_str, lemma=lemma)

    # 1. Pronouns
    if lemma in _PRONOUNS:
        pron_lemma, pron_case, _ = _PRONOUNS[lemma]
        tok.pos   = "pronoun"
        tok.case  = pron_case
        tok.lemma = pron_lemma
        return tok

    # 2. Indeclinables
    if lemma in _INDECLINABLES:
        tok.pos = "indeclinable"
        return tok

    # 3. Verbs
    verb_f = _match_suffixes(lemma, _VERB_SUFFIXES)
    if verb_f:
        tok.pos   = "verb"
        tok.tense = verb_f.get("tense")
        return tok

    # 4. Nouns
    noun_f = _match_suffixes(lemma, _NOUN_SUFFIXES)
    if noun_f:
        tok.pos  = "noun"
        tok.case = noun_f.get("case")
        return tok

    return tok  # unknown


# ==============================================================================
# STAGE 4 — DEPENDENCY GRAPH
# ==============================================================================

_CASE_TO_KARAKA: Dict[str, str] = {
    "nom":  "karta",
    "acc":  "karma",
    "inst": "karana",
    "dat":  "sampradana",
    "abl":  "apadana",
    "loc":  "adhikarana",
    "gen":  "sambandha",
}


@dataclass
class Node:
    id:       str
    features: Token


@dataclass
class Edge:
    source:     str
    target:     str
    relation:   str
    confidence: str = "heuristic"   # "heuristic" | "exact" — for consumer transparency


def build_graph(tokens: List[Token]) -> Tuple[List[Node], List[Edge]]:
    """
    Stage 4: Build a karaka dependency graph.

    Each token is a node. Noun/pronoun nodes are linked to the nearest
    verb via their karaka role. The 'confidence' field is marked 'heuristic'
    because Sanskrit word order is free and proximity is unreliable — a
    trained parser would set 'exact'. Consumers should treat heuristic edges
    as probable, not definitive.
    """
    nodes = [Node(id=f"N{i}", features=t) for i, t in enumerate(tokens)]
    verb_indices = [i for i, t in enumerate(tokens) if t.pos == "verb"]
    if not verb_indices:
        return nodes, []

    edges: List[Edge] = []
    for i, tok in enumerate(tokens):
        # Both nouns and pronouns can bear karaka roles
        if tok.pos not in ("noun", "pronoun") or tok.case is None:
            continue
        role = _CASE_TO_KARAKA.get(tok.case, "unknown_role")
        nearest_verb = min(verb_indices, key=lambda vi: abs(vi - i))
        edges.append(Edge(
            source=f"N{i}",
            target=f"N{nearest_verb}",
            relation=role,
        ))

    return nodes, edges


# ==============================================================================
# STAGE 5 — CANONICAL SERIALIZATION
# ==============================================================================

def _sha256(data: str) -> str:
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def _hash_node(tok: Token) -> str:
    """
    Hash the semantic features of a node, excluding the raw surface form.
    'lemma' is included (not 'raw') so minor spelling variants hash identically
    if the morphological analyzer reduces them to the same lemma.
    """
    features = {
        "lemma": tok.lemma,
        "pos":   tok.pos,
        "case":  tok.case,
        "tense": tok.tense,
    }
    return _sha256(json.dumps(features, sort_keys=True, ensure_ascii=False))


def _hash_edge(src_h: str, relation: str, tgt_h: str) -> str:
    return _sha256(f"{src_h}|{relation}|{tgt_h}")


# ==============================================================================
# STAGE 6 — DUAL HASH OUTPUT
# ==============================================================================

@dataclass
class ArthaHashResult:
    semantic_hash:   str          # order-independent concept fingerprint
    hybrid_hash:     str          # order-sensitive document fingerprint
    tokens:          List[str]  = field(default_factory=list)
    graph_edges:     List[Dict] = field(default_factory=list)
    analyzed:        List[Dict] = field(default_factory=list)
    # trace fields
    normalized_text: str        = ""
    resolved_text:   str        = ""
    node_hashes:     List[Dict] = field(default_factory=list)


def compute(raw_text: str, verbose: bool = False) -> ArthaHashResult:
    """
    Full ArthaHash V1 pipeline.

    Args:
        raw_text: Sanskrit input (Devanagari UTF-8 strongly recommended).
        verbose : Print each stage's intermediate output to stdout.

    Returns:
        ArthaHashResult containing both hashes and diagnostic data.
    """

    # ── Stage 1: Normalization ────────────────────────────────────────────────
    norm_text = normalize(raw_text)
    if verbose:
        _section("STAGE 1 — NORMALIZATION")
        print(f"  Original  : {raw_text[:80]}")
        print(f"  Normalized: {norm_text[:80]}")

    # ── Stage 1b: Sandhi splitting ────────────────────────────────────────────
    split_text = split_sandhi(norm_text)
    if verbose and split_text != norm_text:
        _section("STAGE 1b — SANDHI SPLIT")
        print(f"  After split: {split_text[:80]}")

    # ── Stage 2: Tokenization ─────────────────────────────────────────────────
    token_strings = tokenize(split_text)
    if verbose:
        _section("STAGE 2 — TOKENS")
        print(f"  {token_strings}")

    # ── Stage 3: Morphological analysis ──────────────────────────────────────
    tokens = [analyze(t) for t in token_strings]
    if verbose:
        _section("STAGE 3 — MORPHOLOGY")
        _print_table(tokens)

    # ── Stage 4: Dependency graph ─────────────────────────────────────────────
    nodes, edges = build_graph(tokens)
    if verbose:
        _section("STAGE 4 — DEPENDENCY GRAPH")
        if not edges:
            print("  (no karaka relations detected)")
        for e in edges:
            s_word = nodes[int(e.source[1:])].features.raw
            t_word = nodes[int(e.target[1:])].features.raw
            print(f"  [{s_word}] --({e.relation}, {e.confidence})--> [{t_word}]")

    # ── Stage 5: Node and edge hashing ───────────────────────────────────────
    node_hash_map = {n.id: _hash_node(n.features) for n in nodes}
    edge_hashes   = [
        _hash_edge(node_hash_map[e.source], e.relation, node_hash_map[e.target])
        for e in edges
        if e.source in node_hash_map and e.target in node_hash_map
    ]

    # Sort for order-independence
    sorted_nodes = sorted(node_hash_map.values())
    sorted_edges = sorted(edge_hashes)

    # ── Stage 6a: Semantic Hash ───────────────────────────────────────────────
    semantic_hash = _sha256("".join(sorted_nodes) + "".join(sorted_edges))

    # ── Stage 6b: Hybrid Hash ────────────────────────────────────────────────
    surface_hash  = _sha256(norm_text)
    hybrid_hash   = _sha256(surface_hash + semantic_hash)

    if verbose:
        _section("STAGE 6 — DUAL HASH OUTPUT")
        print(f"  Semantic Hash (Concept ID)  : {semantic_hash}")
        print(f"  Hybrid Hash   (Document ID) : {hybrid_hash}")

    return ArthaHashResult(
        semantic_hash    = semantic_hash,
        hybrid_hash      = hybrid_hash,
        tokens           = token_strings,
        graph_edges      = [
            {
                "source":     e.source,
                "target":     e.target,
                "relation":   e.relation,
                "confidence": e.confidence,
            }
            for e in edges
        ],
        analyzed = [
            {
                "raw":   t.raw,
                "lemma": t.lemma,
                "pos":   t.pos,
                "case":  t.case,
                "tense": t.tense,
            }
            for t in tokens
        ],
        normalized_text  = norm_text,
        resolved_text    = split_text,
        node_hashes      = [
            {"id": n.id, "token": n.features.raw, "hash": node_hash_map[n.id]}
            for n in nodes
            if n.id in node_hash_map
        ],
    )


# ==============================================================================
# VERBOSE OUTPUT HELPERS
# ==============================================================================

def _section(title: str) -> None:
    print(f"\n{'-' * 60}\n  {title}\n{'-' * 60}")


def _print_table(tokens: List[Token]) -> None:
    print(f"  {'TOKEN':<18} {'POS':<14} {'CASE/TENSE'}")
    print(f"  {'-'*18} {'-'*14} {'-'*12}")
    for t in tokens:
        extra = t.case or t.tense or "—"
        print(f"  {t.raw:<18} {t.pos:<14} {extra}")


# ==============================================================================
# SELF-TEST
# ==============================================================================

if __name__ == "__main__":
    samples = [
        ("रामः फलं खादति",   "agent + object + verb (standard order)"),
        ("फलं रामः खादति",   "same meaning, different order → same Semantic Hash?"),
        ("सः तत्र गच्छति",   "pronoun as agent"),
        ("ॐ भूर्भुवः स्वः\nतत्सवितुर्वरेण्यम्", "multi-line verse"),
    ]

    print("=" * 72)
    print("ARTHAHASH V1 — SELF-TEST")
    print("=" * 72)

    prev_sem = None
    for text, note in samples:
        result = compute(text, verbose=True)
        match = " ← MATCH" if result.semantic_hash == prev_sem else ""
        print(f"\n  Note     : {note}")
        print(f"  Semantic : {result.semantic_hash}{match}")
        print(f"  Hybrid   : {result.hybrid_hash}")
        print("=" * 72)
        prev_sem = result.semantic_hash
