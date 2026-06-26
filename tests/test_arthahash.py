"""
Unit tests for ArthaHash V1 base algorithm.
Run:  pytest tests/ -v
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from arthahash_v1_base_algorithm import (
    normalize,
    split_sandhi,
    tokenize,
    analyze,
    build_graph,
    compute,
    ArthaHashResult,
    _INDECLINABLES,
    _PRONOUNS,
)


# ==============================================================================
# Normalize
# ==============================================================================

def test_normalize_strips_danda():
    assert "।" not in normalize("रामः।")

def test_normalize_collapses_whitespace():
    assert normalize("a   b") == "a b"

def test_normalize_strips_zwsp():
    # Zero-width space (U+200B) should be removed
    assert "​" not in normalize("a​b")

def test_normalize_nfc():
    import unicodedata
    decomp = unicodedata.normalize("NFD", "Ā")
    result = normalize(decomp)
    assert result == unicodedata.normalize("NFC", "Ā")


# ==============================================================================
# Sandhi split
# ==============================================================================

def test_sandhi_split_is_idempotent_on_clean_text():
    text = "रामः गच्छति"
    assert split_sandhi(text) == split_sandhi(split_sandhi(text))

def test_sandhi_split_returns_string():
    assert isinstance(split_sandhi("any text"), str)


# ==============================================================================
# Tokenize
# ==============================================================================

def test_tokenize_basic():
    assert tokenize("a b c") == ["a", "b", "c"]

def test_tokenize_empty():
    assert tokenize("") == []

def test_tokenize_extra_spaces():
    assert tokenize("  a  b  ") == ["a", "b"]


# ==============================================================================
# Morphological analysis
# ==============================================================================

def test_analyze_known_indeclinable():
    t = analyze("च")
    assert t.pos == "indeclinable"

def test_analyze_known_pronoun():
    t = analyze("सः")
    assert t.pos == "pronoun"
    assert t.case == "nom"

def test_analyze_verb_suffix():
    t = analyze("खादति")
    assert t.pos == "verb"
    assert t.tense is not None

def test_analyze_nominative_noun():
    t = analyze("रामः")
    assert t.pos == "noun"
    assert t.case == "nom"

def test_analyze_accusative_noun():
    t = analyze("फलम्")
    assert t.pos == "noun"
    assert t.case == "acc"

def test_analyze_unknown_token():
    t = analyze("qwerty")
    assert t.pos == "unknown"

def test_analyze_preserves_raw():
    t = analyze("रामः")
    assert t.raw == "रामः"

def test_pronoun_table_coverage():
    for form in _PRONOUNS:
        t = analyze(form)
        assert t.pos == "pronoun", f"'{form}' should be pronoun"

def test_indeclinable_table_coverage():
    for word in _INDECLINABLES:
        t = analyze(word)
        assert t.pos == "indeclinable", f"'{word}' should be indeclinable"


# ==============================================================================
# Dependency graph
# ==============================================================================

def test_build_graph_no_verb_no_edges():
    from arthahash_v1_base_algorithm import analyze, build_graph
    tokens = [analyze(t) for t in ["रामः", "फलम्"]]
    _, edges = build_graph(tokens)
    assert edges == []

def test_build_graph_verb_noun_creates_edge():
    tokens = [analyze(t) for t in ["रामः", "खादति"]]
    nodes, edges = build_graph(tokens)
    assert len(edges) == 1
    assert edges[0].relation == "karta"

def test_build_graph_accusative_creates_karma_edge():
    tokens = [analyze(t) for t in ["खादति", "फलम्"]]
    nodes, edges = build_graph(tokens)
    karma_edges = [e for e in edges if e.relation == "karma"]
    assert len(karma_edges) == 1

def test_build_graph_confidence_is_heuristic():
    tokens = [analyze(t) for t in ["रामः", "खादति"]]
    _, edges = build_graph(tokens)
    for e in edges:
        assert e.confidence == "heuristic"


# ==============================================================================
# compute() — dual hash output
# ==============================================================================

def test_compute_returns_result():
    r = compute("रामः फलं खादति")
    assert isinstance(r, ArthaHashResult)

def test_compute_semantic_hash_is_64_hex():
    r = compute("रामः फलं खादति")
    assert len(r.semantic_hash) == 64
    assert all(c in "0123456789abcdef" for c in r.semantic_hash)

def test_compute_hybrid_hash_is_64_hex():
    r = compute("रामः फलं खादति")
    assert len(r.hybrid_hash) == 64

def test_compute_semantic_ne_hybrid():
    r = compute("रामः फलं खादति")
    assert r.semantic_hash != r.hybrid_hash

def test_compute_deterministic():
    text = "रामः फलं खादति"
    r1 = compute(text)
    r2 = compute(text)
    assert r1.semantic_hash == r2.semantic_hash
    assert r1.hybrid_hash   == r2.hybrid_hash

def test_compute_tokens_populated():
    r = compute("रामः फलं खादति")
    assert len(r.tokens) > 0

def test_compute_analyzed_populated():
    r = compute("रामः फलं खादति")
    assert len(r.analyzed) == len(r.tokens)

def test_compute_empty_does_not_crash():
    r = compute("")
    assert len(r.semantic_hash) == 64

def test_compute_different_texts_differ():
    r1 = compute("रामः फलं खादति")
    r2 = compute("सः तत्र गच्छति")
    assert r1.hybrid_hash != r2.hybrid_hash


# ==============================================================================
# Word-order invariance of Semantic Hash
# ==============================================================================

def test_word_order_semantic_hash():
    """
    Two sentences with the same words in different order should produce
    the same Semantic Hash IF the morphological analyzer tags them identically.
    (V1 heuristic limit: only guaranteed for simple SOV / OSV patterns.)
    """
    r1 = compute("रामः फलम् खादति")
    r2 = compute("फलम् रामः खादति")
    # Semantic hash must be equal (graph is unordered)
    assert r1.semantic_hash == r2.semantic_hash, (
        "Word-order-permuted sentences should share Semantic Hash"
    )

def test_word_order_hybrid_hash_differs():
    """Hybrid Hash should distinguish word order."""
    r1 = compute("रामः फलम् खादति")
    r2 = compute("फलम् रामः खादति")
    assert r1.hybrid_hash != r2.hybrid_hash, (
        "Hybrid Hash must change with word order"
    )
