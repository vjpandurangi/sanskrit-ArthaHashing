"""
Unit tests for SanskritHash (combined meaning-keyed prosodic hash).
Run:  pytest tests/ -v
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from sanskrit_hash_combined import SanskritHash, SanskritHashResult
from chandas_hash_base_algorithm import METER_REGISTRY

sh = SanskritHash()


# ==============================================================================
# Basic correctness
# ==============================================================================

def test_returns_result_object():
    r = sh.hash("रामः फलम् खादति")
    assert isinstance(r, SanskritHashResult)

def test_digest_is_64_hex():
    r = sh.hash("रामः फलम् खादति")
    assert len(r.digest) == 64
    assert all(c in "0123456789abcdef" for c in r.digest)

def test_semantic_salt_is_64_hex():
    r = sh.hash("रामः फलम् खादति")
    assert len(r.semantic_salt) == 64

def test_hybrid_hash_is_64_hex():
    r = sh.hash("रामः फलम् खादति")
    assert len(r.hybrid_hash) == 64

def test_result_contains_tokens():
    r = sh.hash("रामः फलम् खादति")
    assert len(r.tokens) > 0

def test_result_contains_analysis():
    r = sh.hash("रामः फलम् खादति")
    assert len(r.analyzed) == len(r.tokens)

def test_result_meter_is_uppercase():
    r = sh.hash("test", meter="anustubh")
    assert r.meter == "ANUSTUBH"

def test_result_block_size_matches_meter():
    for meter, k in METER_REGISTRY.items():
        r = sh.hash("hello world", meter=meter)
        assert r.block_size == k

def test_empty_input_does_not_crash():
    r = sh.hash("")
    assert len(r.digest) == 64

def test_invalid_meter_raises():
    with pytest.raises(ValueError):
        sh.hash("test", meter="INVALID_METER")


# ==============================================================================
# Determinism
# ==============================================================================

def test_deterministic_same_text():
    text = "रामः फलम् खादति"
    r1 = sh.hash(text)
    r2 = sh.hash(text)
    assert r1.digest       == r2.digest
    assert r1.semantic_salt == r2.semantic_salt

def test_deterministic_english():
    r1 = sh.hash("The quick brown fox", meter="TRISTUBH")
    r2 = sh.hash("The quick brown fox", meter="TRISTUBH")
    assert r1.digest == r2.digest

def test_deterministic_all_meters():
    for meter in METER_REGISTRY:
        r1 = sh.hash("sample text", meter=meter)
        r2 = sh.hash("sample text", meter=meter)
        assert r1.digest == r2.digest, f"Non-deterministic for meter {meter}"


# ==============================================================================
# THE KEY SECURITY PROPERTY
# Meaning changes → semantic_salt changes → digest changes
# even if the prosodic (syllable weight) structure is identical.
# ==============================================================================

def test_meaning_change_changes_semantic_salt():
    """Different verbs → different karaka graph → different salt."""
    r_eat  = sh.hash("रामः फलम् खादति")   # Ram eats fruit
    r_give = sh.hash("रामः फलम् ददाति")   # Ram gives fruit
    assert r_eat.semantic_salt != r_give.semantic_salt

def test_meaning_change_changes_digest():
    r_eat  = sh.hash("रामः फलम् खादति")
    r_give = sh.hash("रामः फलम् ददाति")
    assert r_eat.digest != r_give.digest

def test_same_meaning_same_salt():
    """Same meaning, different word order → same semantic salt (ArthaHash invariant)."""
    r_sov = sh.hash("रामः फलम् खादति")   # SOV
    r_osv = sh.hash("फलम् रामः खादति")   # OSV
    assert r_sov.semantic_salt == r_osv.semantic_salt

def test_same_meaning_different_word_order_changes_digest():
    """
    Same meaning → same salt, BUT ChandasHash receives the full text
    which has a different syllable sequence → different digest.
    The combined hash is word-order-SENSITIVE even though it is meaning-aware.
    """
    r_sov = sh.hash("रामः फलम् खादति")
    r_osv = sh.hash("फलम् रामः खादति")
    assert r_sov.digest != r_osv.digest


# ==============================================================================
# Meter sensitivity
# ==============================================================================

def test_different_meters_produce_different_digests():
    r1 = sh.hash("रामः फलम् खादति", meter="GAYATRI")
    r2 = sh.hash("रामः फलम् खादति", meter="TRISTUBH")
    assert r1.digest != r2.digest

def test_all_meters_valid():
    for meter in METER_REGISTRY:
        r = sh.hash("Sanskrit prosody hash test", meter=meter)
        assert len(r.digest) == 64


# ==============================================================================
# Independence from individual components
# ==============================================================================

def test_digest_differs_from_chandas_alone():
    """The combined digest must not equal ChandasHash with empty salt."""
    from chandas_hash_base_algorithm import ChandasHash
    text = "रामः फलम् खादति"
    r_combined = sh.hash(text, meter="ANUSTUBH")
    r_chandas  = ChandasHash().hash(text, salt="", meter="ANUSTUBH")
    assert r_combined.digest != r_chandas

def test_digest_differs_from_semantic_hash():
    """The combined digest must not equal the ArthaHash semantic hash."""
    r = sh.hash("रामः फलम् खादति")
    assert r.digest != r.semantic_salt

def test_digest_differs_from_hybrid_hash():
    r = sh.hash("रामः फलम् खादति")
    assert r.digest != r.hybrid_hash


# ==============================================================================
# Structural change sensitivity (ChandasHash layer)
# ==============================================================================

def test_different_texts_same_meaning_class_differ():
    """Two completely different texts should produce different digests."""
    r1 = sh.hash("cat dog")
    r2 = sh.hash("boat train")
    assert r1.digest != r2.digest

def test_longer_text_differs():
    r1 = sh.hash("hello")
    r2 = sh.hash("hello world")
    assert r1.digest != r2.digest
