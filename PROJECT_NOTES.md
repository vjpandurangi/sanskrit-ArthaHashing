# Project Notes — Sanskrit Prosody Based Hashing
> Analysis date: 2026-06-19

---

## What This Project Is

Two interdisciplinary systems that use Sanskrit linguistics as the structural
foundation for cryptographic fingerprinting:

| System | File(s) | Core Idea |
|---|---|---|
| **ChandasHash** | `basic_prosody.py`, `chandas_hash.py` | Classify each syllable as Laghu (0) or Guru (1), use the binary stream to drive a custom 256-bit compression function keyed to a Vedic meter's block size |
| **ArthaHash V1** | `arthaHashv1.py`, `ArthaHash/` | Parse Sanskrit tokens into a karaka dependency graph; hash the graph structure for a meaning-sensitive (order-independent) fingerprint |

---

## Pros

### Concept & Originality
- **Genuinely novel** — no known prior work uses Sanskrit chandas as a cryptographic primitive. Strong research paper / publication potential.
- **Dual hash modes in ArthaHash** (Semantic Hash + Hybrid Hash) map cleanly to real use cases: concept deduplication vs. document identity.
- **Karaka framework** (karta, karma, karana, etc.) is linguistically authentic — a direct application of Panini's Ashtadhyayi grammar theory.
- **11-meter registry** in `chandas_hash.py` (up from 4 in `basic_prosody.py`) shows active iteration and thinking about parameter diversity.

### Code Quality
- Clean OOP design with clear pipeline stages: `Normalizer → Syllabifier → Classifier → Engine → Orchestrator`.
- Unicode-aware from the start — proper NFC normalization and Devanagari-specific Unicode ranges.
- Interactive CLI in `chandas_hash.py` is user-friendly and pedagogically clear.
- Both Latin and Devanagari script paths are handled explicitly.

---

## Cons

### Critical — Cryptographic Correctness

**1. Catastrophic information loss (ChandasHash)**
Reducing every syllable to a single bit (Laghu/Guru) discards nearly all of the
input. Two entirely different sentences with the same syllable-weight pattern
will produce the **same pre-hash weight sequence** and therefore **collide**.
For example, all short English monosyllables ending in a consonant (cat, dog,
hat, man…) produce the same pattern `[1]` under the current classifier.

**2. IV is only 128-bit wide** (`chandas_hash.py:170`)
`0x6A09E667F3BCC908B2FB1366EA957D3E` is 128 bits. State `S` is 256 bits, so
the upper 128 bits of the initial state are always zero — a known-prefix
weakness that trivially reduces the effective state space.

**3. f1 recomputes SHA-256 on every single syllable** (`chandas_hash.py:185`)
`hashlib.sha256(mid.encode())` is called once per syllable in the inner loop.
For a long poem this could be thousands of SHA-256 invocations for a value that
never changes within one hash call. Should be precomputed once.

**4. Padding carries no length encoding** (`chandas_hash.py:244`)
Padding with all-1s (Guru) without encoding the original syllable count allows
inputs of different lengths to collide if their weight sequences share the same
suffix pattern. Standard Merkle-Damgård encodes the bit length in the final
block to prevent this.

**5. Finalization processes a constant zero-block** (`chandas_hash.py:260`)
`compress(S, [0]*k, mid)` repeated 10 times adds no entropy — the same
operation is applied every time, deterministically. This is equivalent to
just running the compress function 10×k more times with no new data, which
doesn't improve avalanche properties.

**6. Rotation constants too small** (r1=7, r2=11 on a 256-bit state)
With only 7 or 11-bit rotations on a 256-bit word, a single iteration moves
fewer than 5% of the bits. Avalanche requires rotations that are coprime to
the word width and span a large fraction of it.

### Significant — NLP / Sanskrit

**7. ArthaHash NLP engine is severely limited** (`arthaHashv1.py:10–89`)
Only ~15 indeclinables and 2 verb suffixes are recognized. Sanskrit has
8 cases × 3 numbers × many declension classes. Most tokens classify as
`"unknown"`, so most sentences produce nearly identical semantic hashes.

**8. Dependency heuristic is linguistically wrong** (`arthaHashv1.py:74`)
Connecting nouns to the *nearest* verb by token index is incorrect in Sanskrit,
which has free word order. Paninian kāraka relations are determined by semantic
roles, not proximity.

**9. No sandhi handling** (`arthaHashv1.py:105`)
Sanskrit phonological merging (sandhi) at word boundaries is not resolved before
tokenization. Classical Sanskrit text often joins words across whitespace; simple
`split()` will produce fused tokens that the morphological analyzer cannot parse.

**10. `'y'` treated as a vowel in Latin syllabification**
The regex vowel class `[aeiouy]` causes incorrect syllabification for English
words where `y` is a consonant (e.g., "yet", "yellow").

### Structural

**11. Duplicate codebase**
`basic_prosody.py` and `chandas_hash.py` are ~80% identical. This creates a
maintenance burden and version confusion — which one is canonical?

**12. `.venv` directories committed to git**
Both `.venv/` and `ArthaHash/backend/venv/` are tracked. These are large,
platform-specific, and should be in `.gitignore`.

**13. Frontend is an unmodified Vite scaffold** (`ArthaHash/src/App.jsx`)
The React app still shows the default Vite counter template. No actual
ArthaHash UI has been built.

**14. No backend API**
`ArthaHash/backend/` contains only a Python venv. There is no Flask or FastAPI
server to connect the Python hashing logic to the React frontend.

**15. No tests, no `requirements.txt`**
Dependencies and correctness are entirely undocumented and unvalidated.

---

## Suggestions for Improvement

### Fix the Core Algorithm (ChandasHash)

| Problem | Solution |
|---|---|
| Binary reduction discards data | Map each syllable to a 3–4 bit encoding: (vowel length, position in pada, sandhi state). This preserves more entropy. |
| Weak IV | Derive the full 256-bit IV from `SHA-256(salt \|\| meter \|\| "chandasv1")`. |
| f1 recomputes SHA-256 each call | Precompute `meter_seed = SHA-256(meter)` once before the compression loop. |
| No length encoding | Use Merkle-Damgård style: append a `1` separator bit, then pad with `0`s, then append the original syllable count as a k-bit binary number in the final block. |
| Finalization is entropy-free | Replace the all-zeros finalization block with an alternating `[0,1,0,1,…]` block, which exercises both mixing paths. |
| Small rotation constants | Choose r1, r2 to be coprime to 256 and close to 256/4 (e.g., 61, 109). |

### Fix the NLP Engine (ArthaHash)

1. **Extend suffix tables** — add all 8 cases × a/i/u-stem paradigms. The
   suffix lists in the base algorithm file show the expanded structure.
2. **Sandhi splitting** — implement a basic external sandhi splitter or
   integrate `indic-nlp-library` before tokenization.
3. **Dependency parsing** — for V1, proximity is acceptable as a fallback, but
   add a `confidence` field so consumers know when the parse is uncertain.
4. **Pronoun table** — add common pronouns (सः, सा, तत्, एषः…) so they are
   recognized as agents rather than falling to "unknown".
5. **Sanskrit NLP libraries** — for V2, consider `vidyut-prakriya` (Rust,
   Python bindings) for morphological generation/recognition.

### Architecture

1. **Delete `basic_prosody.py`** — it is superseded by `chandas_hash.py`.
   Keep the canonical files: `chandas_hash_base_algorithm.py` and
   `arthahash_v1_base_algorithm.py`.
2. **Add `.gitignore`** entries: `.venv/`, `ArthaHash/backend/venv/`,
   `__pycache__/`, `*.pyc`.
3. **Add `requirements.txt`** (root + `ArthaHash/backend/`).
4. **Build the ArthaHash backend** — FastAPI is recommended:
   - `POST /hash/chandas` — accepts `{text, meter, salt}`, returns hex digest
   - `POST /hash/artha`   — accepts `{text}`, returns `{semantic_hash, hybrid_hash, graph}`
5. **Wire the React frontend** to the backend API.
6. **Write unit tests** — minimum coverage:
   - Determinism (same input → same output every run)
   - Avalanche sensitivity (flip one character → >50% of hash bits change)
   - Empty input handling
   - All meters produce distinct digests for the same input

### Documentation

- Add a `README.md` explaining the conceptual basis (what chandas are, why
  Laghu/Guru maps to 0/1, what karaka roles are).
- **Explicitly state security scope**: ChandasHash and ArthaHash are research
  prototypes, not production cryptographic primitives. Do not use them for
  password hashing, MACs, or integrity verification in production systems.

---

## Summary

| Dimension | Status |
|---|---|
| Originality | Excellent — novel interdisciplinary concept with publication potential |
| Cryptographic security | Not yet — binary reduction is a fundamental design gap |
| Sanskrit linguistics | Shallow in v1 — NLP rules cover <5% of Sanskrit grammar |
| Code structure | Good foundation, but has duplicate files and no tests |
| Frontend / Backend | Scaffolded but entirely unimplemented |

**The strongest next step** is fixing the information-loss problem in
ChandasHash: replacing the single-bit Laghu/Guru encoding with a richer
syllable feature vector before compression. This is the change that would
elevate ChandasHash from a linguistic fingerprint to a genuine hash function
candidate. That, combined with formalizing the design in writing, is what
would make this project publication-worthy.
