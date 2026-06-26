"""
sandhi_splitter.py — Comprehensive Sanskrit Sandhi Reversal (V3)
=================================================================

Covers all three types of Sanskrit sandhi in both external form
(between space-separated tokens) and internal compound form.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SECTION 1 — VISARGA SANDHI (विसर्ग संधि)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
V1  aḥ + voiced consonant  →  -o
    रामो गच्छति            →  रामः गच्छति
    reverse: token ending ो → ः

V2  aḥ + a  →  -o + avagraha  (pūrvarūpa)
    सोऽपि                  →  सः + अपि
    reverse: split at ऽ, restore ो→ः on left, prepend अ to right

V3  iḥ/uḥ/oḥ/eḥ + vowel  →  -ir/-ur/-or/-er  (r-visarga)
    अग्निर् अत्र           →  अग्निः अत्र
    गुरोर् अत्र            →  गुरोः अत्र
    reverse: token ending [vowel-matra]+र् → restore ः

V4  ḥ + t-group  →  -s (before त/थ)
    नमः + ते → नमस् + ते  (written separately)
    reverse: token ending स् before त/थ → restore ः

V5  ḥ + sibilant  →  doubled sibilant  (within joined compound)
    रामश्शब्दः             →  रामः + शब्दः
    reverse: detect श्श / ष्ष / स्स pattern inside token

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SECTION 2 — SWARA SANDHI (स्वर संधि)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Applied to compound words (single tokens with internal sandhi junctions).

S1  Guṇa sandhi  (a/ā + i/ī → e  ;  a/ā + u/ū → o)
    महेन्द्रः               →  मह + इन्द्रः
    महोत्सवः               →  महा + उत्सवः

S1  Vṛddhi sandhi  (a/ā + e/ai → ai  ;  a/ā + o/au → au)
    महैश्वर्यम्            →  मह + ऐश्वर्यम्
    महौषधम्                →  मह + ओषधम्

S2  Savarṇa dīrgha  (i + i → ī  ;  u + u → ū)
    गिरीन्द्रः              →  गिरि + इन्द्रः
    भानूदयः                →  भानु + उदयः

S3  YaṆ sandhi  (i/ī + vowel → y + vowel)
    इत्यपि                 →  इति + अपि
    प्रत्यय                →  प्रति + अय

S4  VaV sandhi  (u/ū + vowel → v + vowel)
    गुर्वत्र               →  गुरु + अत्र

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SECTION 3 — VYANJANA SANDHI (व्यंजन संधि)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
C1  Final -t mutation before consonants  (between space-separated tokens)
    • -t + c/ch/j/jh  →  -c   (tac ca, taj jagat)
    • -t + ṭ/ṭh/ḍ/ḍh →  -ṭ   (taṭ ṭīkā)
    • -t + l          →  -l   (tal loka)
    reverse: token ending च्/ज्/ट्/ल् + matching next → restore त्
    (guard: only when char before final consonant is NOT a vowel matra,
     to protect genuine c/j/ṭ-stem words like vāc, rāj, pāṭha)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SECTION 4 — LEXICON-ASSISTED (dictionary required)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
L1  Savarṇa dīrgha, a-class  (a/ā + a/ā → ā)
    विपाटनाधिकपटु → विपाटन + अधिक + पटु
    A medial ā is ambiguous on the surface, so this is resolved ONLY when the
    token decomposes completely into known stems (see _LEXICON below).
L2  Plain samāsa concatenation (no sound change at the junction)
    अधिकपटु → अधिक + पटु

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
STILL NOT HANDLED
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• -āḥ visarga dropping before voiced (devā gacchanti ← devāḥ)
• Full nasal assimilation chains
• Samāsa segmentation of compounds whose stems are absent from the lexicon
"""

import os

# ── Devanagari Unicode constants ──────────────────────────────────────────────

VISARGA  = 'ः'   # ḥ
ANUSVARA = 'ं'   # ṃ
VIRAMA   = '्'   # halant / consonant-killer
AVAGRAHA = 'ऽ'   # dropped-a marker

# Dependent vowel matras (attach to a preceding consonant)
M_AA = 'ा'   # ā
M_I  = 'ि'   # i
M_II = 'ी'   # ī
M_U  = 'ु'   # u
M_UU = 'ू'   # ū
M_RR = 'ृ'   # ṛ
M_E  = 'े'   # e   ← guṇa product of a+i
M_AI = 'ै'   # ai  ← vṛddhi product of a+e
M_O  = 'ो'   # o   ← guṇa product of a+u  OR  aḥ+voiced sandhi
M_AU = 'ौ'   # au  ← vṛddhi product of a+o

# Independent vowels (used at word-initial position)
V_A  = 'अ'
V_AA = 'आ'
V_I  = 'इ'
V_II = 'ई'
V_U  = 'उ'
V_UU = 'ऊ'
V_E  = 'ए'
V_AI = 'ऐ'
V_O  = 'ओ'
V_AU = 'औ'
V_RR = 'ऋ'

# Individual consonants referenced by rules
C_RA = 'र'   # r  (r-visarga detector)
C_SA = 'स'   # s  (s-visarga before t)
C_YA = 'य'   # y  (yaṆ semivowel)
C_VA = 'व'   # v  (VaV semivowel)

# ── Character sets ─────────────────────────────────────────────────────────────

VOWEL_MATRAS = frozenset([
    M_AA, M_I, M_II, M_U, M_UU, M_RR, M_E, M_AI, M_O, M_AU,
])

INDEPENDENT_VOWELS = frozenset([
    V_A, V_AA, V_I, V_II, V_U, V_UU, V_E, V_AI, V_O, V_AU, V_RR,
])

ALL_VOWELS = VOWEL_MATRAS | INDEPENDENT_VOWELS

VOICED_CONSONANTS = frozenset([
    'ग', 'घ', 'ङ',   # velar voiced
    'ज', 'झ', 'ञ',   # palatal voiced
    'ड', 'ढ', 'ण',   # retroflex voiced
    'द', 'ध', 'न',   # dental voiced
    'ब', 'भ', 'म',   # labial voiced
    'य', 'र', 'ल', 'व', 'ह',  # semivowels + h
])

VOICELESS_STOPS = frozenset([
    'क', 'ख',         # velar voiceless
    'च', 'छ',         # palatal voiceless
    'ट', 'ठ',         # retroflex voiceless
    'त', 'थ',         # dental voiceless
    'प', 'फ',         # labial voiceless
])

SIBILANTS = frozenset(['श', 'ष', 'स'])

# Dental voiceless — visarga → s before these (V4)
T_GROUP = frozenset(['त', 'थ'])

# Palatal stops — -t assimilates to -c before these (C1)
PALATAL_STOPS = frozenset(['च', 'छ', 'ज', 'झ'])

# Retroflex stops — -t assimilates to -ṭ before these (C1)
RETROFLEX_STOPS = frozenset(['ट', 'ठ', 'ड', 'ढ'])

# Sibilants that double when ḥ precedes them in a compound (V5)
_DOUBLED_SIBILANTS = [
    ('श' + VIRAMA + 'श', 2),  # śś  at position idx → right starts at idx+2
    ('ष' + VIRAMA + 'ष', 2),  # ṣṣ
    ('स' + VIRAMA + 'स', 2),  # ss
]

# Guṇa/vṛddhi compound-split restorations per diphthong matra
# Each entry: (left_suffix_to_add, right_initial_vowel_to_prepend)
_DIPHTHONG_RESTORATIONS = {
    M_E:  [('',    V_I),  ('',    V_II), (M_AA, V_I),  (M_AA, V_II)],  # a/ā + i/ī
    M_O:  [(M_AA,  V_U),  (M_AA,  V_UU), ('',   V_U),  ('',   V_UU)],  # a/ā + u/ū
    M_AI: [('',    V_E),  ('',    V_AI), (M_AA, V_E),  (M_AA, V_AI)],  # a/ā + e/ai
    M_AU: [('',    V_O),  ('',    V_AU), (M_AA, V_O),  (M_AA, V_AU)],  # a/ā + o/au
}


# ==============================================================================
# LEXICON  —  for a-class savarṇa dīrgha + plain samāsa segmentation
# ==============================================================================
#
# The a-class savarṇa dīrgha (a/ā + a/ā → ā) cannot be reversed by surface rules:
# a medial ā matra is indistinguishable from an ordinary long vowel inside a word
# (विपाटनाधिकपटु has a junction ā *and* an interior ā that look identical), and the
# second member need not begin with a consonant cluster, so the heuristic
# confidence signal is absent.  We therefore resolve it with a dictionary:
# a token is split ONLY when it decomposes completely into known stems, so
# unknown words are never touched (no false positives).
#
# The list is extensible: drop a UTF-8 `sandhi_lexicon.txt` (one stem per line,
# '#' for comments) next to this file and its entries are merged in at import.

_CORE_LEXICON = frozenset({
    # — your example —
    'विपाटन', 'अधिक', 'पटु',
    # — common stems / compound members —
    'राम', 'कृष्ण', 'देव', 'नर', 'मनुष्य', 'ग्राम', 'पुत्र', 'राज',
    'धर्म', 'अर्थ', 'काम', 'मोक्ष', 'गुरु', 'शिष्य', 'ज्ञान', 'सत्य',
    'फल', 'जल', 'वन', 'गृह', 'नगर', 'पर्वत', 'नदी', 'सागर', 'सूर्य',
    'चन्द्र', 'अग्नि', 'वायु', 'आकाश', 'पृथ्वी', 'हृदय', 'मन', 'महा',
    'परम', 'उत्तम', 'अति', 'अनु', 'उप', 'सर्व', 'विश्व', 'लोक', 'शास्त्र',
    'वेद', 'मन्त्र', 'यज्ञ', 'तप', 'सुख', 'दुख', 'मित्र', 'शत्रु', 'बल',
    'सेना', 'नीति', 'विद्या', 'कला', 'ईश्वर', 'आदि', 'अन्त', 'मध्य',
    'पूर्व', 'पर', 'उत्तर', 'दक्षिण', 'काल', 'रूप', 'गुण', 'दोष', 'कर्म',
    'भक्ति', 'मुक्ति', 'शक्ति', 'प्रेम', 'करुणा', 'दया', 'क्षमा', 'शान्ति',
})

_MIN_STEM_LEN = 2   # never treat a 1-char fragment as a stem


def _load_lexicon() -> frozenset:
    """Merge the built-in core set with an optional sandhi_lexicon.txt sidecar."""
    words = set(_CORE_LEXICON)
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sandhi_lexicon.txt')
    try:
        with open(path, encoding='utf-8') as fh:
            for line in fh:
                w = line.strip()
                if w and not w.startswith('#'):
                    words.add(w)
    except OSError:
        pass
    return frozenset(words)


_LEXICON = _load_lexicon()


def _known_prefix_covers(token: str, pos: int) -> bool:
    """
    True if some known lexicon word is a prefix of `token` that extends PAST
    index `pos` — i.e. the character at `pos` lies inside a recognised word.

    Used to veto a heuristic split whose junction falls within a real word
    (the cluster त्य inside सत्य must not be mistaken for a यण् junction).
    """
    for k in range(pos + 1, len(token) + 1):
        if token[:k] in _LEXICON:
            return True
    return False


def _lexicon_segment(token: str, depth: int = 0) -> list[str] | None:
    """
    Dictionary-driven segmentation of a single token.

    Covers two junction types:
      • plain samāsa concatenation        अधिक + पटु → अधिकपटु
      • savarṇa-dīrgha a-junction (a/ā+a/ā→ā)  विपाटन + अधिक → विपाटनाधिक

    Returns the list of stems only if the WHOLE token decomposes into known
    lexicon entries; otherwise None (so unknown words are left intact).
    """
    if depth > 12:
        return None
    if token in _LEXICON:
        return [token]

    n = len(token)

    # 1) Plain concatenation: a known prefix + a fully-segmentable remainder.
    for pos in range(n - 1, _MIN_STEM_LEN - 1, -1):
        if token[:pos] in _LEXICON:
            rest = _lexicon_segment(token[pos:], depth + 1)
            if rest:
                return [token[:pos]] + rest

    # 2) Savarṇa-dīrgha junction at a medial ā (a/ā + a/ā → ā).
    #    Left member may end in inherent 'a' (drop ā) or in ā (keep it);
    #    right member may begin with अ or आ.
    for pos in range(_MIN_STEM_LEN, n - 1):
        if token[pos] != M_AA:
            continue
        tail = token[pos + 1:]
        for left in (token[:pos], token[:pos] + M_AA):
            if left not in _LEXICON:
                continue
            for init in (V_A, V_AA):
                rest = _lexicon_segment(init + tail, depth + 1)
                if rest:
                    return [left] + rest

    return None


# ==============================================================================
# PUBLIC API
# ==============================================================================

def resolve(text: str) -> str:
    """
    Main entry point.

    Phase 1 — inter-token:  visarga sandhi + consonant sandhi reversal,
                             using the next token's initial char for context.
    Phase 2 — intra-token:  compound splitting (swara + internal visarga).

    Returns single-space-separated text with sandhi reversed where safe.
    """
    tokens = text.split()
    if not tokens:
        return text

    phase1 = _phase1(tokens)

    result: list[str] = []
    for tok in phase1:
        parts = _phase2(tok)
        result.extend(parts if parts else [tok])

    return ' '.join(result)


# ==============================================================================
# PHASE 1 — INTER-TOKEN SANDHI REVERSAL
# ==============================================================================

def _phase1(tokens: list[str]) -> list[str]:
    out: list[str] = []
    n = len(tokens)

    for i, tok in enumerate(tokens):
        nxt = tokens[i + 1] if i + 1 < n else ''
        nxt_first = nxt[0] if nxt else ''

        # V2: avagraha split must precede V1 (avagraha tokens often end in -o)
        if AVAGRAHA in tok:
            out.extend(_v2_avagraha(tok))
            continue

        tok = _v1_visarga_o(tok, nxt_first)   # aḥ+voiced → -o
        tok = _v3_visarga_r(tok, nxt_first)    # iḥ/uḥ/oḥ/eḥ+V → -ir/-ur/-or/-er
        tok = _v4_visarga_s(tok, nxt_first)    # ḥ+t → -s before त/थ
        tok = _c1_consonant(tok, nxt_first)    # -t mutation → c/j/ṭ/l

        out.append(tok)

    return out


# ── V1 ─────────────────────────────────────────────────────────────────────────

def _v1_visarga_o(tok: str, nxt_first: str) -> str:
    """
    V1: aḥ + voiced consonant → -o  (the most common visarga sandhi)
    Reverse: token ending in ो → ः

    Guard: skip if next starts with a voiceless stop or sibilant
    (visarga + voiceless does not produce -o).
    """
    if not tok.endswith(M_O):
        return tok
    if len(tok) < 2:
        return tok
    # char immediately before ो must be a consonant (not another matra)
    if tok[-2] in VOWEL_MATRAS:
        return tok
    if nxt_first in VOICELESS_STOPS or nxt_first in SIBILANTS:
        return tok
    return tok[:-1] + VISARGA


# ── V2 ─────────────────────────────────────────────────────────────────────────

def _v2_avagraha(tok: str) -> list[str]:
    """
    V2: Split at avagraha (ऽ) and restore dropped initial 'a'.

    सोऽपि   → [सः,  अपि]   (aḥ+a → o+avagraha)
    तेऽपि   → [ते,  अपि]   (e+a  → e+avagraha, first part unchanged)
    रामोऽत्र→ [रामः,अत्र]
    """
    parts = tok.split(AVAGRAHA)
    result: list[str] = []

    for j, part in enumerate(parts):
        if not part:
            continue
        if j == 0:
            # Restore ः if the first part ends in ो (aḥ+a sandhi)
            if part.endswith(M_O) and len(part) >= 2 and part[-2] not in VOWEL_MATRAS:
                part = part[:-1] + VISARGA
            # Parts ending in े (e+a pūrvarūpa) stay as-is — ते stays ते
        else:
            part = V_A + part   # avagraha = dropped short 'a'
        result.append(part)

    return result or [tok]


# ── V3 ─────────────────────────────────────────────────────────────────────────

def _v3_visarga_r(tok: str, nxt_first: str) -> str:
    """
    V3: r-visarga forms (iḥ/uḥ/oḥ/eḥ + vowel → -ir/-ur/-or/-er).
    Pattern: token ends in [vowel-matra] + र + ् (virama).

    अग्निर्  → अग्निः   (agniḥ + vowel → agnir)
    गुरोर्   → गुरोः    (guroḥ + vowel → guror)
    हरेर्    → हरेः     (hareḥ + vowel → harer)
    """
    if not tok.endswith(C_RA + VIRAMA):
        return tok
    if len(tok) < 3:
        return tok
    pre = tok[-3]   # matra before र्
    if pre in (M_I, M_II, M_U, M_UU, M_E, M_O):
        # Restore only when next is a vowel (the trigger for r-visarga)
        if not nxt_first or nxt_first in INDEPENDENT_VOWELS:
            return tok[:-2] + VISARGA
    return tok


# ── V4 ─────────────────────────────────────────────────────────────────────────

def _v4_visarga_s(tok: str, nxt_first: str) -> str:
    """
    V4: ḥ + t/th → -s (the namaḥ → namas type).
    Pattern: token ends in स् (s + virama) AND next starts with त/थ.

    नमस् + ते → नमः  (from namaḥ + te → namas te)
    """
    if nxt_first not in T_GROUP:
        return tok
    if tok.endswith(C_SA + VIRAMA):
        return tok[:-2] + VISARGA
    return tok


# ── C1 ─────────────────────────────────────────────────────────────────────────

def _c1_consonant(tok: str, nxt_first: str) -> str:
    """
    C1: Reverse final -t mutations (Pāṇini 8.4.x series).

    Sanskrit final -t assimilates to place of following consonant:
      t + c/ch/j/jh → c   (तच् + च/ज...)
      t + ṭ/ṭh/ḍ/ḍh → ṭ  (तट् + ट/ड...)
      t + l         → l   (तल् + ल)

    Guard: if the char preceding the final sandhi-consonant is a vowel matra
    or independent vowel, the word is likely a genuine c/j/ṭ-stem (like vāc,
    rāj, pāṭha) — do NOT restore it.

    Examples:
      तच् + च → तत् + च
      तज् + ज → तत् + ज
      तट् + ट → तत् + ट
      तल् + ल → तत् + ल
    """
    if len(tok) < 2:
        return tok

    final2 = tok[-2:]   # final consonant + virama  (e.g. "च्")
    pre    = tok[-3] if len(tok) >= 3 else ''

    # Genuine c/j/ṭ-stem words have a vowel matra before the final consonant
    if pre in VOWEL_MATRAS or pre in INDEPENDENT_VOWELS:
        return tok

    T_VIRAMA = 'त' + VIRAMA

    if final2 == 'च' + VIRAMA and nxt_first in PALATAL_STOPS:
        return tok[:-2] + T_VIRAMA
    if final2 == 'ज' + VIRAMA and nxt_first in frozenset(['ज', 'झ']):
        return tok[:-2] + T_VIRAMA
    if final2 == 'ट' + VIRAMA and nxt_first in RETROFLEX_STOPS:
        return tok[:-2] + T_VIRAMA
    if final2 == 'ल' + VIRAMA and nxt_first == 'ल':
        return tok[:-2] + T_VIRAMA

    return tok


# ==============================================================================
# PHASE 2 — INTRA-TOKEN COMPOUND SPLITTING
# ==============================================================================

def _phase2(tok: str) -> list[str] | None:
    """
    Try to split a compound word at internal sandhi junctions.
    Priority order: LEXICON > V5 > V4i > S1 > S2 > S3/S4

    The lexicon runs first: if the token decomposes fully into known stems
    (covering a-class savarṇa dīrgha + plain samāsa), use that split. A token
    that IS a single known word short-circuits the heuristics, protecting it
    from a false positive. Unknown tokens fall through to the heuristic rules.

    Minimum token length 5 allows common 6-char compounds (इत्यपि, नमस्ते)
    while still blocking 5-char verb forms like करोति (S1 threshold=5 handles
    that case; S3/S4 has its own left-stem-≥2 guard).
    """
    seg = _lexicon_segment(tok)
    if seg is not None:
        return seg if len(seg) > 1 else None

    if len(tok) < 5:
        return None

    # V5: doubled sibilant (from ḥ + sibilant within joined compound)
    r = _v5_doubled_sibilant(tok)
    if r:
        return r

    # V4 internal: स्त / स्थ pattern inside compound (namaste type)
    r = _v4_internal_s_t(tok)
    if r:
        return r

    # S1: guṇa/vṛddhi diphthong (e/o/ai/au in middle)
    for matra in (M_AI, M_AU, M_E, M_O):
        r = _s1_diphthong(tok, matra)
        if r:
            return r

    # S2: savarṇa dīrgha (ī/ū in middle from i+i or u+u)
    for long_m, short_m, ind_v in ((M_II, M_I, V_I), (M_UU, M_U, V_U)):
        r = _s2_same_class(tok, long_m, short_m, ind_v)
        if r:
            return r

    # S3/S4: yaṆ (य) / VaV (व) semivowel junction
    r = _s3s4_yan_vav(tok)
    if r:
        return r

    return None


# ── V5 ─────────────────────────────────────────────────────────────────────────

def _v5_doubled_sibilant(tok: str) -> list[str] | None:
    """
    V5: Reverse ḥ + sibilant → doubled sibilant within a compound.
    Pattern: [ś|ṣ|s] + virama + [same sibilant] at non-initial position.

    रामश्शब्दः → रामः + शब्दः
    """
    for pattern, skip in _DOUBLED_SIBILANTS:
        idx = tok.find(pattern)
        if idx > 0:
            left  = tok[:idx] + VISARGA         # everything before first sibilant + ः
            right = tok[idx + skip:]             # from second sibilant onward
            if len(left) >= 2 and len(right) >= 2:
                return [left, right]
    return None


# ── V4 internal ────────────────────────────────────────────────────────────────

def _v4_internal_s_t(tok: str) -> list[str] | None:
    """
    V4 (compound variant): scan for स्त / स्थ inside a token → restore ः.
    नमस्ते → नमः + ते
    """
    for t_consonant in ('त', 'थ'):
        pattern = C_SA + VIRAMA + t_consonant
        idx = tok.find(pattern)
        if idx > 0:
            left  = tok[:idx] + VISARGA
            right = tok[idx + 2:]  # keep the त/थ onward
            if len(left) >= 2 and len(right) >= 1:
                return [left, right]
    return None


# ── S1 ─────────────────────────────────────────────────────────────────────────

def _s1_diphthong(tok: str, matra: str) -> list[str] | None:
    """
    S1: Guṇa/vṛddhi sandhi reversal in a compound.
    Medial diphthong matra → try to split as two words joined by vowel sandhi.

    Restoration table (from _DIPHTHONG_RESTORATIONS):
      े  (e)  ←  a/ā + i/ī
      ो  (o)  ←  a/ā + u/ū
      ै  (ai) ←  a/ā + e/ai
      ौ  (au) ←  a/ā + o/au
    """
    restorations = _DIPHTHONG_RESTORATIONS.get(matra)
    if not restorations:
        return None

    # Only scan medial positions (not final char)
    positions = [p for p, ch in enumerate(tok) if ch == matra and 0 < p < len(tok) - 1]
    best, best_score = None, 0

    for pos in positions:
        left_stem  = tok[:pos]
        right_stem = tok[pos + 1:]
        if not left_stem or not right_stem:
            continue

        for left_sfx, right_vwl in restorations:
            left_word  = left_stem + left_sfx
            right_word = right_vwl + right_stem
            sc = _score(left_stem, right_stem)
            if sc > best_score:
                best_score = sc
                best = [left_word, right_word]

    # Threshold 5 (not 4) so that 5-char verb forms like करोति (score=4, no cluster)
    # are blocked while genuine compound splits (score=6 with cluster) pass.
    return best if best_score >= 5 else None


# ── S2 ─────────────────────────────────────────────────────────────────────────

def _s2_same_class(tok: str, long_m: str, short_m: str, ind_v: str) -> list[str] | None:
    """
    S2: Savarṇa dīrgha — same-class vowel coalescence reversal.
    Medial ī → i + i  ;  medial ū → u + u

    गिरीन्द्रः → गिरि + इन्द्रः
    भानूदयः   → भानु + उदयः

    Threshold: 5 (stricter than S1) because medial ī/ū is common in
    non-sandhi words (e.g. suffix -ī as feminine marker in विशालीकृत).
    The +2 cluster bonus makes genuine splits score ≥ 6.
    """
    positions = [p for p, ch in enumerate(tok) if ch == long_m and 0 < p < len(tok) - 1]
    best, best_score = None, 0

    for pos in positions:
        left_stem  = tok[:pos]
        right_stem = tok[pos + 1:]
        if len(left_stem) < 2 or len(right_stem) < 2:
            continue
        left_word  = left_stem + short_m   # restore short vowel on left
        right_word = ind_v + right_stem    # prepend independent vowel to right
        sc = _score(left_stem, right_stem)
        if sc > best_score:
            best_score = sc
            best = [left_word, right_word]

    return best if best_score >= 5 else None


# ── S3 / S4 ────────────────────────────────────────────────────────────────────

def _s3s4_yan_vav(tok: str) -> list[str] | None:
    """
    S3 yaṆ sandhi: i/ī + vowel → y + vowel
    S4 VaV  sandhi: u/ū + vowel → v + vowel

    Detection pattern: [consonant + virama + य/व + consonant]
    The char after the semivowel must be a consonant (not a vowel matra),
    which distinguishes true yaṆ/VaV junctions from inherent clusters
    like अध्यापक (ā matra follows य) or स्वागत (ā matra follows व).

    Left stem ≥ 2 chars protects against त्व, क्व, etc.

    इत्यपि  → इति  + अपि
    गुर्वत्र → गुरु + अत्र
    प्रत्यय → प्रति + अय
    """
    for pos, ch in enumerate(tok):
        if ch not in (C_YA, C_VA):
            continue
        if pos < 2 or pos >= len(tok) - 1:
            continue
        if tok[pos - 1] != VIRAMA:
            continue
        pre = tok[pos - 2]
        if pre in ALL_VOWELS:
            continue   # impossible: matra or vowel cannot precede virama here

        right_start = tok[pos + 1]
        if right_start in VOWEL_MATRAS or right_start in INDEPENDENT_VOWELS:
            # A matra/vowel directly after य/व means the semivowel carries a vowel
            # (e.g. या, वा, यि) — this is a genuine consonant cluster, NOT a sandhi junction
            continue

        left_stem = tok[:pos - 1]   # everything before [consonant + virama]
        if len(left_stem) < 2:
            continue   # e.g. त्व, क्व — left part too short

        if _known_prefix_covers(tok, pos):
            continue   # junction lies inside a known word (e.g. सत्य in सत्यमेव)

        original_matra = M_I if ch == C_YA else M_U
        left_word  = left_stem + original_matra     # restore i/u vowel
        right_word = V_A + tok[pos + 1:]            # restore absorbed initial 'a'

        if len(right_word) >= 2:
            return [left_word, right_word]

    return None


# ==============================================================================
# SHARED HELPERS
# ==============================================================================

def _score(left_stem: str, right_stem: str) -> int:
    """
    Confidence score for a compound split attempt (max 6).

    Base signals (each +1, max 4):
    • left_stem  ≥ 2 chars
    • right_stem ≥ 2 chars
    • left_stem final char is NOT a vowel matra  (no matra-on-matra error)
    • right_stem first char is a consonant       (expected in compound 2nd member)

    Strong signal (+2):
    • right_stem contains VIRAMA in its first 4 chars → consonant cluster,
      typical of compound second members (उत्सव, न्द्र, त्र, ष्ट...).
      Absent from simple verbal suffixes (ति, सि, मि) which score only 4.
    """
    sc = 0
    if len(left_stem) >= 2:
        sc += 1
    if len(right_stem) >= 2:
        sc += 1
    if left_stem and left_stem[-1] not in VOWEL_MATRAS:
        sc += 1
    if right_stem and right_stem[0] not in VOWEL_MATRAS and right_stem[0] not in INDEPENDENT_VOWELS:
        sc += 1
    if VIRAMA in right_stem[:4]:
        sc += 2
    return sc
