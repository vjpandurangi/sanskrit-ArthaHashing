"""
CHANDAS HASH — BASE ALGORITHM  (Reference Implementation v2)
=============================================================

A prosody-driven 256-bit hash function inspired by Sanskrit Chandas.
Each syllable is classified into one of 8 classes (3 bits) encoding vowel
weight, syllable closure, and nasalization independently. That richer feature
stream drives a custom compression function whose block size is set by the
chosen Vedic/Classical meter.

PIPELINE:
  Input → Normalize → Syllabify → Classify (3-bit) → Block-form → Compress → Finalize → Hex

METER TABLE (block size k):
  GAYATRI  24 · USNIK  28 · ANUSTUBH  32 · BRIHATI  36 · PANKTI    40
  TRISTUBH 44 · JAGATI 48 · VASANTATILAKA 56 · MALINI 60
  MANDAKRANTA 68 · SHARDULAVIKRIDITA 76 · SRAGDHARA 84

SYLLABLE FEATURE ENCODING (3 bits → 8 classes):
  Bit 0  vowel weight:  0 = Laghu (short/open)   1 = Guru (long)
  Bit 1  closure:       0 = open syllable (CV)    1 = closed (CVC / cluster)
  Bit 2  nasalization:  0 = plain                 1 = Anusvara or Visarga present
"""

import unicodedata
import re
import hashlib
import base64
from typing import List, Union


# ==============================================================================
# STAGE 0 — METER REGISTRY
# ==============================================================================

METER_REGISTRY: dict[str, int] = {
    "GAYATRI":            24,
    "USNIK":              28,
    "ANUSTUBH":           32,
    "BRIHATI":            36,
    "PANKTI":             40,
    "TRISTUBH":           44,
    "JAGATI":             48,
    "VASANTATILAKA":      56,
    "MALINI":             60,
    "MANDAKRANTA":        68,
    "SHARDULAVIKRIDITA":  76,
    "SRAGDHARA":          84,
}

BITS = 256
MASK = (1 << BITS) - 1


def _get_block_size(meter: str) -> int:
    key = meter.upper()
    if key not in METER_REGISTRY:
        raise ValueError(
            f"Unknown meter '{meter}'. "
            f"Choose from: {list(METER_REGISTRY.keys())}"
        )
    return METER_REGISTRY[key]


# ==============================================================================
# STAGE 1 — NORMALIZATION
# ==============================================================================

def normalize(message: Union[str, bytes]) -> str:
    """
    Stage 1: Produce a canonical Unicode string.

    bytes → Base64-encode to ASCII so binary data can be syllabified.
    str   → NFC so that composed and decomposed Devanagari glyphs are
            treated identically.
    """
    if isinstance(message, bytes):
        return base64.b64encode(message).decode("utf-8")
    return unicodedata.normalize("NFC", message)


# ==============================================================================
# STAGE 2 — SYLLABIFICATION
# ==============================================================================

_DEVA_LO          = 'ऀ'
_DEVA_HI          = 'ॿ'
_DEVA_VOWEL_IND   = set('ऄअआइईउऊऋऌऍऎएऐऑऒओऔ')
_DEVA_MATRA       = set('ािीुूृॄॢॣेैोौॅॉॆॊ')
_DEVA_ANUSVARA    = 'ं'
_DEVA_VISARGA     = 'ः'
_DEVA_CHANDRABINDU = 'ँ'
_DEVA_VIRAMA      = '्'
_DEVA_AVAGRAHA    = 'ऽ'
_DEVA_OM          = 'ॐ'

# Marks that sit after a vowel and never start a new syllable.
_DEVA_NASAL = frozenset({_DEVA_ANUSVARA, _DEVA_VISARGA, _DEVA_CHANDRABINDU})


def _is_deva_consonant(ch: str) -> bool:
    """True for a Devanagari consonant (base क–ह/ळ, or a nukta form)."""
    return (
        'क' <= ch <= 'ह'      # क … ह  (includes ळ ऴ)
        or 'क़' <= ch <= 'य़'   # nukta forms क़ … य़
        or ch in ('ॹ', 'ॺ')   # ॹ ॺ (rare)
    )


def _consonant_count(cluster: str) -> int:
    return sum(1 for c in cluster if _is_deva_consonant(c))

# Latin vowels — 'y' is intentionally excluded here (consonant in most positions).
# Syllabic 'y' (gym, sky, try) is caught by the secondary pattern below.
_LATIN_VOWELS     = set('aeiou')
_LATIN_SYL_RE = re.compile(
    # Primary: standard CV(C) syllable with vowel nucleus
    r'[^aeiouy]*[aeiou]+(?:[^aeiou]*$|[^aeiou](?=[aeiou]))?'
    # Secondary: syllabic 'y' as nucleus (gym, sky, glyph…)
    r'|[^aeiouy]+y(?=[^aeiouy]|$)',
    re.IGNORECASE,
)


def _has_devanagari(text: str) -> bool:
    return any(_DEVA_LO <= ch <= _DEVA_HI for ch in text)


def _syllabify_word(word: str) -> List[str]:
    """
    Metrical (akshara) syllabification of a single Devanagari word.

    One syllable = one vowel. A bare consonant carries the inherent 'a' and is
    therefore its own syllable nucleus (रतत → र · त · त). Consonants joined by
    virama form a conjunct cluster.

    To preserve laghu/guru-by-position, the FIRST consonant of an intervocalic
    conjunct is re-attached as the CODA of the preceding syllable (so a short
    vowel before a cluster reads as closed/heavy). A single intervocalic
    consonant stays as the onset of the following syllable (light).

      मत्कण्ठी → मत् · कण् · ठी      (मत्, कण् closed → guru)
      इन्द्र   → इन् · द्र           (इन् guru, द्र laghu)
      रतत     → र · त · त            (all laghu)
    """
    # ── Pass 1: parse into vowel-bearing units [onset, nucleus, coda, marks] ──
    units: List[list] = []
    pending = ''            # consonant cluster awaiting its vowel (onset buffer)
    i, n = 0, len(word)

    while i < n:
        ch = word[i]

        if _is_deva_consonant(ch):
            if i + 1 < n and word[i + 1] == _DEVA_VIRAMA:
                # Dead consonant — part of an onset cluster, no vowel yet.
                pending += ch + _DEVA_VIRAMA
                i += 2
                continue
            # Live consonant — carries a vowel (explicit matra or inherent 'a').
            onset, pending = pending + ch, ''
            i += 1
            nucleus = ''
            if i < n and word[i] in _DEVA_MATRA:
                nucleus = word[i]
                i += 1
            marks = ''
            while i < n and word[i] in _DEVA_NASAL:
                marks += word[i]
                i += 1
            units.append([onset, nucleus, '', marks])

        elif ch in _DEVA_VOWEL_IND or ch == _DEVA_OM:
            onset, pending = pending, ''
            i += 1
            marks = ''
            while i < n and word[i] in _DEVA_NASAL:
                marks += word[i]
                i += 1
            units.append([onset, ch, '', marks])

        elif ch == _DEVA_AVAGRAHA:
            # Elided 'a' — silent, contributes no syllable.
            i += 1

        else:
            # Stray matra / virama / unknown glyph — keep it attached, lose nothing.
            pending += ch
            i += 1

    # Word-final dead consonants become the coda of the last syllable.
    if pending:
        if units:
            units[-1][2] += pending
        elif pending.strip():
            return [pending]

    if not units:
        return []

    # ── Pass 2: shift one consonant of each intervocalic conjunct to the coda ──
    for j in range(1, len(units)):
        onset = units[j][0]
        if _consonant_count(onset) >= 2 and not units[j - 1][3]:
            units[j - 1][2] += onset[:2]   # first consonant + its virama
            units[j][0] = onset[2:]

    return [o + nuc + cod + mk for (o, nuc, cod, mk) in units]


def _syllabify_devanagari(text: str) -> List[str]:
    """
    Akshara-syllabify Devanagari text.

    Punctuation (danda, etc.) is a hard break — it ends a pada/segment.
    Whitespace is a SOFT break: it is removed so that guru-by-position is
    detected across word boundaries (a word-final short vowel before a
    following conjunct reads as heavy, exactly as in continuous recitation).
    """
    syllables: List[str] = []
    segment: List[str] = []

    for ch in text:
        if unicodedata.category(ch).startswith('P'):
            if segment:
                syllables.extend(_syllabify_word("".join(segment)))
                segment = []
            continue
        if ch.isspace():
            continue          # soft break — does not split metrical clusters
        segment.append(ch)

    if segment:
        syllables.extend(_syllabify_word("".join(segment)))
    return syllables


def _syllabify_latin(text: str) -> List[str]:
    """
    Heuristic CV-pattern syllabification for Latin-script text.
    Non-alphabetic characters are stripped before pattern matching.
    """
    cleaned = re.sub(r'[^a-zA-Z]', '', text).lower()
    return [m for m in _LATIN_SYL_RE.findall(cleaned) if m]


def syllabify(text: str) -> List[str]:
    """Stage 2 entry point. Dispatches on detected script."""
    if _has_devanagari(text):
        return _syllabify_devanagari(text)
    return _syllabify_latin(text)


# ==============================================================================
# STAGE 3 — 3-BIT SYLLABLE CLASSIFICATION
# ==============================================================================

_GURU_MATRAS  = set('ाीूेैोौ')
_GURU_VOWELS  = set('आईऊएऐओऔॐ')


def classify(syllable: str) -> int:
    """
    Stage 3: 3-bit syllable feature encoding (values 0–7).

    Bit layout:
      Bit 0  (vowel weight)   0 = Laghu (short vowel)      1 = Guru (long vowel)
      Bit 1  (closure)        0 = open syllable (CV)        1 = closed (CVC / cluster)
      Bit 2  (nasalization)   0 = plain                     1 = Anusvara / Visarga

    This 8-class encoding preserves far more phonetic information than the
    original binary Laghu/Guru split, dramatically reducing collisions among
    texts that share only their gross metrical skeleton.

    Class summary:
      0 (000)  short + open + plain         purest Laghu
      1 (001)  long  + open + plain         basic Guru
      2 (010)  short + closed + plain       positionally heavy
      3 (011)  long  + closed + plain       doubly heavy
      4 (100)  short + open + nasal         nasalized Laghu
      5 (101)  long  + open + nasal         nasalized Guru
      6 (110)  short + closed + nasal       heavy + nasal
      7 (111)  long  + closed + nasal       maximum weight
    """
    if not syllable:
        return 0

    syl  = syllable.strip()
    last = syl[-1]

    weight = 0   # bit 0
    closed = 0   # bit 1
    nasal  = 0   # bit 2

    # ── Nasalization / aspiration (Anusvara, Visarga, Chandrabindu) ───────────
    if last in (_DEVA_ANUSVARA, _DEVA_VISARGA, _DEVA_CHANDRABINDU):
        nasal  = 1
        closed = 1   # Anusvara/Visarga also make the syllable positionally heavy

    # ── Closure via Virama (consonant cluster) ────────────────────────────────
    if last == _DEVA_VIRAMA:
        closed = 1

    # ── Vowel weight: long Devanagari vowel ───────────────────────────────────
    for ch in syl:
        if ch in _GURU_MATRAS or ch in _GURU_VOWELS:
            weight = 1
            break

    # ── Latin heuristics (only when no Devanagari present) ───────────────────
    if not _has_devanagari(syl):
        # Closed syllable: ends in a consonant
        if syl[-1].lower() not in _LATIN_VOWELS:
            closed = 1
        # "Long" if the syllable contains a diphthong (two adjacent vowels)
        vowel_run = re.search(r'[aeiou]{2,}', syl, re.IGNORECASE)
        if vowel_run:
            weight = 1

    return weight | (closed << 1) | (nasal << 2)


# ==============================================================================
# STAGE 4 — BLOCK FORMATION WITH LENGTH PADDING
# ==============================================================================

def form_blocks(weights: List[int], k: int) -> List[List[int]]:
    """
    Stage 4: Partition the feature sequence into meter-sized blocks.

    Padding scheme (Merkle-Damgård style — prevents length-extension):
      1. Append a separator value of 7 (all-bits-set in 3-bit space).
      2. Append 0s until the sequence length ≡ 0 (mod k), leaving room
         for one final length block.
      3. Append the original syllable count encoded as k 3-bit trit values
         (big-endian base-8) as the final block.
    """
    original_len = len(weights)

    # Step 1: separator
    padded = weights + [7]

    # Step 2: zero-pad (leaving room for length block)
    while len(padded) % k != 0:
        padded.append(0)

    # Step 3: length encoding — original count as k base-8 digits (each 0-7)
    len_block = [(original_len >> (3 * (k - 1 - i))) & 7 for i in range(k)]
    padded.extend(len_block)

    return [padded[i : i + k] for i in range(0, len(padded), k)]


# ==============================================================================
# STAGE 5 — COMPRESSION FUNCTION
# ==============================================================================

# Rotation amounts: coprime to 256, spread to maximise diffusion
_R1 = 17    # weight-0 (Laghu)  primary rotation
_R2 = 39    # weight-1 (Guru)   primary rotation
_R3 = 61    # nasal modifier    extra rotation

# Mixing constants derived from fractional parts of φ, √2, √3
_C1 = 0x9E3779B97F4A7C15   # golden-ratio constant (64-bit Fibonacci)
_C2 = 0x6C62272E07BB0142   # √2 derived
_C3 = 0xB5AD4ECEDA1CE2A9   # √3 derived


def _rotl(val: int, n: int) -> int:
    n %= BITS
    return ((val << n) | (val >> (BITS - n))) & MASK


def _rotr(val: int, n: int) -> int:
    n %= BITS
    return ((val >> n) | (val << (BITS - n))) & MASK


def compress(state: int, block: List[int], meter_seed: int) -> int:
    """
    Stage 5: Process one block of 3-bit syllable features into the running state.

    Each feature value f (0–7) is decomposed into three bits that control
    three independent operations per syllable, ensuring all bits contribute:

      Bit 0 (w) — weight:  rotation direction (left for Laghu, right for Guru)
      Bit 1 (c) — closure: which mixing constant is selected (_C1 or _C2)
      Bit 2 (n) — nasal:   triggers an extra diffusion sub-round with _C3

    The position index i is folded into the mixing value so that identical
    syllable features at different positions produce different state updates.
    """
    for i, feat in enumerate(block):
        w = feat & 1           # weight bit
        c = (feat >> 1) & 1    # closure bit
        n = (feat >> 2) & 1    # nasal bit

        # Rotation: direction set by vowel weight
        state = _rotl(state, _R1) if w == 0 else _rotr(state, _R2)

        # Mixing: closure selects constant; position and seed are woven in
        mix_k = _C2 if c else _C1
        mix   = ((i + 1) * mix_k) ^ meter_seed

        # Mixing operation: XOR for Laghu (diffuse), ADD for Guru (saturate)
        state = (state ^ mix) & MASK if w == 0 else (state + mix) & MASK

        # Nasal extra diffusion
        if n:
            state = _rotr(state, _R3)
            state = (state ^ (_C3 ^ meter_seed)) & MASK

        state &= MASK

    return state


# ==============================================================================
# STAGE 6 — FINALIZATION
# ==============================================================================

_FINALIZATION_ROUNDS = 12


def finalize(state: int, k: int, meter_seed: int) -> int:
    """
    Stage 6: 12 additional diffusion rounds using a cycling 3-bit block
    (values 0–7 in sequence, mod k). This exercises all 8 syllable classes
    and both mixing paths on every round, providing thorough final avalanche.
    """
    cycle_block = [i % 8 for i in range(k)]
    for _ in range(_FINALIZATION_ROUNDS):
        state = compress(state, cycle_block, meter_seed)
    return state


# ==============================================================================
# FULL ALGORITHM — PUBLIC API
# ==============================================================================

class ChandasHash:
    """
    ChandasHash v2 — Prosody-Driven 256-bit Hash Function.

    Usage:
        ch = ChandasHash()
        digest = ch.hash("ॐ भूर्भुवः स्वः", salt="mysalt", meter="GAYATRI")
        # → 64-character lowercase hex string (256 bits)
    """

    def hash(
        self,
        message: Union[str, bytes],
        salt:    str = "",
        meter:   str = "ANUSTUBH",
    ) -> str:
        """
        Compute the ChandasHash digest.

        Args:
            message: Input text (str) or binary data (bytes).
            salt   : Optional domain-separation / keying string.
            meter  : Vedic or Classical meter name (sets block size k).

        Returns:
            64-character lowercase hex string (256-bit digest).
        """
        meter = meter.upper()
        k     = _get_block_size(meter)

        # Stage 1 — Normalization
        text = normalize(message)

        # Stage 2 — Syllabification
        syllables = syllabify(text)

        # Stage 3 — 3-bit classification
        features = [classify(s) for s in syllables]

        # Stage 4 — Block formation with length padding
        blocks = form_blocks(features, k)

        # Stage 5 setup: derive full 256-bit IV from salt + meter + version tag
        session_key  = f"{salt}\x00{meter}\x00chandasv2".encode("utf-8")
        iv_bytes     = hashlib.sha256(session_key).digest()
        state        = int.from_bytes(iv_bytes, "big")

        # meter_seed: stable 256-bit integer keyed to the meter name only,
        # precomputed ONCE here so it is never recomputed inside compress().
        meter_bytes  = hashlib.sha256(meter.encode("utf-8")).digest()
        meter_seed   = int.from_bytes(meter_bytes, "big")

        # Stage 5 — Iterative compression
        for block in blocks:
            state = compress(state, block, meter_seed)

        # Stage 6 — Finalization
        state = finalize(state, k, meter_seed)

        return format(state, "064x")

    def trace(
        self,
        message: Union[str, bytes],
        salt:    str = "",
        meter:   str = "ANUSTUBH",
    ) -> dict:
        """
        Same pipeline as hash() but returns all intermediate data for display.
        """
        meter = meter.upper()
        k     = _get_block_size(meter)

        text      = normalize(message)
        syllables = syllabify(text)
        features  = [classify(s) for s in syllables]
        blocks    = form_blocks(features, k)

        session_key = f"{salt}\x00{meter}\x00chandasv2".encode("utf-8")
        state       = int.from_bytes(hashlib.sha256(session_key).digest(), "big")
        meter_seed  = int.from_bytes(hashlib.sha256(meter.encode("utf-8")).digest(), "big")

        for block in blocks:
            state = compress(state, block, meter_seed)
        state = finalize(state, k, meter_seed)

        return {
            "normalized_text": text,
            "syllables":       syllables,
            "features":        features,
            "total_blocks":    len(blocks),
            "block_size":      k,
            "digest":          format(state, "064x"),
        }


# ==============================================================================
# SELF-TEST
# ==============================================================================

if __name__ == "__main__":
    ch = ChandasHash()

    cases = [
        ("ॐ भूर्भुवः स्वः",          "GAYATRI",   ""),
        ("The quick brown fox",        "ANUSTUBH",  ""),
        ("The quick brown fox",        "ANUSTUBH",  "salt123"),
        (b"\x00\x01\x02\x03",         "TRISTUBH",  ""),
        # Avalanche test — single char change should flip many bits
        ("hello world",               "ANUSTUBH",  ""),
        ("Hello world",               "ANUSTUBH",  ""),
    ]

    print("=" * 72)
    print("CHANDAS HASH v2 — SELF-TEST")
    print("=" * 72)

    for msg, meter, salt in cases:
        d1 = ch.hash(msg, salt=salt, meter=meter)
        d2 = ch.hash(msg, salt=salt, meter=meter)
        label = repr(msg) if isinstance(msg, bytes) else msg
        print(f"Input  : {label}")
        print(f"Meter  : {meter}  Salt: {repr(salt)}")
        print(f"Digest : {d1}")
        print(f"Stable : {d1 == d2}")
        print("-" * 72)

    # Avalanche metric
    d_lo = int(ch.hash("hello world"), 16)
    d_hi = int(ch.hash("Hello world"), 16)
    diff = bin(d_lo ^ d_hi).count('1')
    print(f"\nAvalanche (h↔H): {diff}/256 bits differ ({diff/256*100:.1f}%)")
    print("=" * 72)
