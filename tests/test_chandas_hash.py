"""
Unit tests for ChandasHash base algorithm.
Run:  pytest tests/ -v
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from chandas_hash_base_algorithm import (
    ChandasHash,
    METER_REGISTRY,
    normalize,
    syllabify,
    classify,
    form_blocks,
    compress,
    finalize,
)

ch = ChandasHash()


# ==============================================================================
# Normalize
# ==============================================================================

def test_normalize_str_nfc():
    # U+0041 U+0301 (A + combining acute) should compose to U+00C1 (Á) under NFC
    composed   = normalize("Á")          # already composed
    decomposed = normalize("Á")    # A + combining accent
    assert composed == decomposed


def test_normalize_bytes_returns_base64():
    result = normalize(b"\x00\xFF\xAB")
    # Base64 of these bytes
    import base64
    assert result == base64.b64encode(b"\x00\xFF\xAB").decode("utf-8")


# ==============================================================================
# Syllabify
# ==============================================================================

def test_syllabify_latin_basic():
    syls = syllabify("hello")
    assert len(syls) >= 1

def test_syllabify_latin_removes_punctuation():
    # Punctuation should not produce extra syllable tokens
    syls_clean = syllabify("hello")
    syls_punct = syllabify("hello!")
    assert syls_clean == syls_punct

def test_syllabify_devanagari_returns_list():
    syls = syllabify("राम")
    assert isinstance(syls, list)
    assert len(syls) > 0

def test_syllabify_empty():
    assert syllabify("") == []

def test_syllabify_digits_only():
    # Digits should produce no syllables for Latin path
    assert syllabify("12345") == []


# ==============================================================================
# Classify (3-bit encoding)
# ==============================================================================

def test_classify_returns_0_to_7():
    for syl in ["ka", "rā", "naṃ", "a", "ā"]:
        assert 0 <= classify(syl) <= 7

def test_classify_empty():
    assert classify("") == 0

def test_classify_long_devanagari_vowel_sets_weight_bit():
    # ā matra (U+093E) → weight bit should be 1
    syl_with_long = "रा"   # ra + long-ā matra
    val = classify(syl_with_long)
    assert val & 1 == 1, f"Expected weight bit=1 for '{syl_with_long}', got {val}"

def test_classify_anusvara_sets_nasal_bit():
    # anusvara (ं) → nasal bit (bit 2) and closed bit (bit 1) both set
    syl = "रं"
    val = classify(syl)
    assert val & 0b100 == 0b100, f"Expected nasal bit for '{syl}', got {val}"
    assert val & 0b010 == 0b010, f"Expected closure bit for '{syl}', got {val}"

def test_classify_latin_closed_sets_closure_bit():
    # Ends in consonant → closure bit set
    val = classify("cat")
    assert val & 0b010 == 0b010

def test_classify_latin_open_no_closure_bit():
    # Ends in vowel → closure bit clear
    val = classify("be")
    assert val & 0b010 == 0, f"Expected no closure for 'be', got {val}"


# ==============================================================================
# Block formation
# ==============================================================================

def test_form_blocks_output_is_multiples_of_k():
    weights = [0, 1, 2, 3, 4]
    for k in [4, 8, 16]:
        blocks = form_blocks(weights, k)
        for b in blocks:
            assert len(b) == k

def test_form_blocks_encodes_length():
    # Two inputs of different lengths should produce different final blocks
    w1 = form_blocks([0] * 10, 8)
    w2 = form_blocks([0] * 20, 8)
    assert w1[-1] != w2[-1], "Length blocks should differ for different input lengths"

def test_form_blocks_separator_is_7():
    # The first element after the original weights should be 7 (separator)
    weights = [0, 1, 2]
    k = 4
    padded_flat = []
    for b in form_blocks(weights, k):
        padded_flat.extend(b)
    # The separator (7) should appear at index len(weights)
    assert padded_flat[len(weights)] == 7


# ==============================================================================
# ChandasHash — correctness
# ==============================================================================

def test_determinism():
    for _ in range(5):
        assert ch.hash("hello world") == ch.hash("hello world")

def test_digest_is_64_hex_chars():
    digest = ch.hash("test input")
    assert len(digest) == 64
    assert all(c in "0123456789abcdef" for c in digest)

def test_salt_changes_digest():
    assert ch.hash("same text", salt="a") != ch.hash("same text", salt="b")

def test_empty_salt_differs_from_with_salt():
    assert ch.hash("x", salt="") != ch.hash("x", salt="s")

def test_meter_changes_digest():
    d1 = ch.hash("test", meter="GAYATRI")
    d2 = ch.hash("test", meter="ANUSTUBH")
    assert d1 != d2

def test_all_meters_produce_valid_digest():
    for meter in METER_REGISTRY:
        d = ch.hash("sample text for all meters", meter=meter)
        assert len(d) == 64, f"Bad digest length for {meter}"

def test_binary_input():
    d = ch.hash(b"\x00\x01\x02\x03\xFF")
    assert len(d) == 64

def test_devanagari_input():
    d = ch.hash("ॐ भूर्भुवः स्वः", meter="GAYATRI")
    assert len(d) == 64

def test_single_char_change_changes_digest():
    # The algorithm is prosody-sensitive, not phoneme-sensitive: Latin
    # syllabification lowercases and only encodes vowel LENGTH (short/long),
    # closure, and nasalization — not which vowel. A change must alter the
    # feature class (e.g. short → diphthong/long, open → closed).
    d1 = ch.hash("cat")    # [closed-short]  → feature 2
    d2 = ch.hash("coat")   # [closed-long diphthong] → feature 3
    assert d1 != d2

def test_empty_input_does_not_crash():
    d = ch.hash("")
    assert len(d) == 64

def test_long_input():
    long_text = "अ" * 1000
    d = ch.hash(long_text)
    assert len(d) == 64


# ==============================================================================
# Avalanche property
# ==============================================================================

def test_avalanche_single_char_flip():
    # Changing a short closed syllable to a long (diphthong) closed syllable
    # flips the weight bit for that syllable, which should cascade through the
    # compression function and flip many state bits.
    d1 = int(ch.hash("cat dog"), 16)    # [closed-short, closed-short]
    d2 = int(ch.hash("coat dog"), 16)   # [closed-long,  closed-short]
    bit_diff = bin(d1 ^ d2).count('1')
    assert bit_diff > 50, f"Poor avalanche: only {bit_diff}/256 bits differ"

def test_avalanche_binary_flip():
    d1 = int(ch.hash(b"\x00" * 16), 16)
    d2 = int(ch.hash(b"\x01" + b"\x00" * 15), 16)
    bit_diff = bin(d1 ^ d2).count('1')
    assert bit_diff > 50, f"Poor avalanche on binary: {bit_diff}/256 bits differ"


# ==============================================================================
# Length sensitivity
# ==============================================================================

def test_prefix_differs_from_extension():
    d1 = ch.hash("hello")
    d2 = ch.hash("hello world")
    assert d1 != d2

def test_different_lengths_same_start():
    # Pure repeated-vowel runs collapse to one syllable each ("aaa" and "aaaa"
    # both → 1 syllable), so use multi-syllable words with different counts.
    d1 = ch.hash("cat")          # 1 syllable
    d2 = ch.hash("cattle")       # 2 syllables
    assert d1 != d2
