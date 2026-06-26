# Sanskrit Prosody Based Hashing

A research project that uses Sanskrit linguistic structures as the foundation
for two novel hashing systems.

> **Security notice:** Both systems are research prototypes. They are **not**
> production-grade cryptographic primitives and must not be used for password
> hashing, MACs, or integrity verification in adversarial settings.

---

## Systems

### 1. ChandasHash

A 256-bit hash function whose block structure and compression behaviour are
driven by Sanskrit metrical poetry (Chandas).

**How it works:**

```
Input text
  → Normalize (NFC / Base64 for bytes)
  → Syllabify (Devanagari or Latin rules)
  → Classify each syllable into 1 of 8 classes (3-bit feature vector)
      Bit 0 — vowel weight  (Laghu/Guru)
      Bit 1 — closure       (open CV vs closed CVC/cluster)
      Bit 2 — nasalization  (Anusvara/Visarga present)
  → Form meter-sized blocks with Merkle-Damgård length padding
  → Compress each block into a 256-bit running state
  → 12 finalization rounds → 64-character hex digest
```

Available meters (block sizes):

| Meter | k (syllables) | | Meter | k |
|---|---|---|---|---|
| GAYATRI | 24 | | VASANTATILAKA | 56 |
| USNIK | 28 | | MALINI | 60 |
| ANUSTUBH | 32 | | MANDAKRANTA | 68 |
| BRIHATI | 36 | | SHARDULAVIKRIDITA | 76 |
| PANKTI | 40 | | SRAGDHARA | 84 |
| TRISTUBH | 44 | | | |
| JAGATI | 48 | | | |

**Quick start:**

```python
from chandas_hash_base_algorithm import ChandasHash

ch = ChandasHash()
print(ch.hash("ॐ भूर्भुवः स्वः", salt="mysalt", meter="GAYATRI"))
# → 64-char hex

# Interactive CLI
python chandas_hash.py
```

---

### 2. ArthaHash

Meaning-sensitive fingerprinting of Sanskrit text using a lightweight NLP
pipeline and Paninian karaka (grammatical role) theory.

**How it works:**

```
Input text
  → Normalize (NFC + danda collapse)
  → Sandhi split (V1 conservative rules)
  → Tokenize (whitespace)
  → Morphological analysis (POS, case, tense via suffix tables + pronoun lookup)
  → Dependency graph (karaka edges: karta/karma/karana/…)
  → Node & edge hashing → sorted for order-independence
  → Semantic Hash  = SHA-256(sorted graph hashes)   — order-independent
  → Hybrid Hash    = SHA-256(surface_hash ‖ semantic_hash) — order-sensitive
```

**Use cases:**

| Hash | Varies with | Does NOT vary with |
|---|---|---|
| Semantic Hash | Content / meaning | Word order, minor inflection |
| Hybrid Hash | Everything | — |

**Quick start:**

```python
from arthahash_v1_base_algorithm import compute

result = compute("रामः फलम् खादति", verbose=True)
print(result.semantic_hash)   # concept fingerprint
print(result.hybrid_hash)     # document fingerprint

# Interactive CLI
python arthaHashv1.py
```

---

## Project Structure

```
Sanskrit Prosody Based/
├── chandas_hash_base_algorithm.py   # ChandasHash canonical implementation
├── chandas_hash.py                  # Interactive CLI (imports from above)
├── arthahash_v1_base_algorithm.py   # ArthaHash canonical implementation
├── arthaHashv1.py                   # Interactive CLI (imports from above)
├── basic_prosody.py                 # DEPRECATED — see chandas_hash_base_algorithm.py
├── requirements.txt                 # Python deps (pytest)
├── tests/
│   ├── test_chandas_hash.py
│   └── test_arthahash.py
└── ArthaHash/
    ├── src/
    │   ├── App.jsx                  # React frontend
    │   └── App.css
    ├── backend/
    │   ├── app.py                   # FastAPI server
    │   └── requirements.txt         # fastapi, uvicorn, pydantic
    └── package.json
```

---

## Running the Web App

**Backend (FastAPI):**
```bash
cd ArthaHash/backend
pip install -r requirements.txt
uvicorn app:app --reload --port 8000
```

**Frontend (React + Vite):**
```bash
cd ArthaHash
npm install
npm run dev
# → http://localhost:5173
```

The frontend calls:
- `GET  /meters`       — list all available meters
- `POST /hash/chandas` — `{text, meter, salt}` → `{digest, meter, block_size}`
- `POST /hash/artha`   — `{text}` → `{semantic_hash, hybrid_hash, analyzed, graph}`

---

## Running Tests

```bash
pip install pytest
pytest tests/ -v
```

Tests cover: determinism, avalanche property, length sensitivity, all meters,
binary input, Sanskrit input, word-order invariance of Semantic Hash, and
morphological analysis.

---

## Design Notes

### Why Laghu/Guru → 3 bits?

The original design used a single bit (Laghu=0, Guru=1) per syllable, which
discards most phonetic information. Two sentences with identical gross metrical
patterns (same weight sequence) would collide even with completely different
content.

The v2 encoding captures three independent features per syllable:

```
Bit 0  vowel weight   short = 0  |  long = 1
Bit 1  closure        open CV    |  closed CVC / Virama cluster
Bit 2  nasalization   plain      |  Anusvara or Visarga present
```

This gives 8 distinct syllable classes and dramatically reduces the collision
probability for texts that share only their metrical skeleton.

### Why sorting for Semantic Hash?

Sanskrit has free word order (SOV/OVS/VSO are all grammatical). Sorting the
node and edge hash lists before the final SHA-256 pass makes the Semantic Hash
invariant to word order, so paraphrases with the same meaning and grammatical
relations hash identically.

### Sandhi

Sanskrit merges words at phonological boundaries (sandhi). V1 implements only
conservative visarga-sandhi reversal. Full sandhi resolution is planned for V2
using a dedicated parser.

---

## Known Limitations (V1)

- NLP suffix tables cover ~5% of Sanskrit morphology. Most tokens fall through
  to `pos=unknown` unless they match the implemented patterns.
- Dependency edges are heuristic (nearest-verb proximity), not parser output.
- No sandhi resolution for vowel coalescence (V2 roadmap item).
- ChandasHash has not undergone formal cryptanalysis.
