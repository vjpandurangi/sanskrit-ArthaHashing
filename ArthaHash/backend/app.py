"""
Sanskrit Prosody Hash API — FastAPI server
Exposes ChandasHash, ArthaHash V1, and the combined SanskritHash.

Run:
    pip install -r requirements.txt
    uvicorn app:app --reload --port 8000

Endpoints:
    GET  /meters           — list all available meters
    POST /hash/chandas     — ChandasHash only  (prosodic)
    POST /hash/artha       — ArthaHash only    (semantic)
    POST /hash/sanskrit    — Combined          (meaning-keyed prosodic)
"""

import sys
import os

# Allow importing from the project root
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from chandas_hash_base_algorithm import ChandasHash, METER_REGISTRY
from arthahash_v1_base_algorithm import compute as artha_compute
from sanskrit_hash_combined import SanskritHash


app = FastAPI(
    title="Sanskrit Prosody Hash API",
    description=(
        "Three hashing modes: ChandasHash (prosodic), "
        "ArthaHash (semantic), SanskritHash (combined)"
    ),
    version="3.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://localhost:\d+",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_chandas  = ChandasHash()
_sanskrit = SanskritHash()


# ==============================================================================
# REQUEST / RESPONSE MODELS
# ==============================================================================

class ChandasRequest(BaseModel):
    text:  str
    meter: str = "ANUSTUBH"
    salt:  str = ""


class ArthaRequest(BaseModel):
    text: str


class SanskritRequest(BaseModel):
    text:  str
    meter: str = "ANUSTUBH"


# ==============================================================================
# ROUTES
# ==============================================================================

@app.get("/")
def root():
    return {"status": "ok", "service": "Sanskrit Prosody Hash API", "version": "2.0.0"}


@app.get("/meters")
def list_meters():
    """Return all available Vedic/Classical meters sorted by syllable count."""
    return {
        "meters": [
            {"id": k, "syllables": v}
            for k, v in sorted(METER_REGISTRY.items(), key=lambda x: x[1])
        ]
    }


@app.post("/hash/chandas")
def hash_chandas(req: ChandasRequest):
    """
    Compute a ChandasHash digest.

    Returns the 256-bit digest (hex), the meter used, and its block size.
    """
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="text cannot be empty")
    try:
        t = _chandas.trace(req.text, salt=req.salt, meter=req.meter)
        return {
            "digest":           t["digest"],
            "meter":            req.meter.upper(),
            "block_size":       t["block_size"],
            "bits":             256,
            "salted":           bool(req.salt),
            "normalized_text":  t["normalized_text"],
            "syllables":        t["syllables"],
            "features":         t["features"],
            "total_blocks":     t["total_blocks"],
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/hash/artha")
def hash_artha(req: ArthaRequest):
    """
    Compute ArthaHash dual fingerprints.

    Returns the Semantic Hash (order-independent) and Hybrid Hash
    (order-sensitive), plus token analysis and dependency graph edges.
    """
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="text cannot be empty")

    result = artha_compute(req.text, verbose=False)
    return {
        "semantic_hash":   result.semantic_hash,
        "hybrid_hash":     result.hybrid_hash,
        "tokens":          result.tokens,
        "token_count":     len(result.tokens),
        "analyzed":        result.analyzed,
        "graph":           result.graph_edges,
        "normalized_text": result.normalized_text,
        "resolved_text":   result.resolved_text,
        "node_hashes":     result.node_hashes,
    }


@app.post("/hash/sanskrit")
def hash_sanskrit(req: SanskritRequest):
    """
    Compute the combined Sanskrit Hash (meaning-keyed prosodic hash).

    Pipeline:
      1. ArthaHash derives a semantic hash from the NLP dependency graph.
      2. That semantic hash becomes the salt for ChandasHash.
      3. ChandasHash compresses the full text with that salt.

    Returns the final 256-bit digest plus all intermediate data for transparency.
    """
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="text cannot be empty")
    try:
        result = _sanskrit.hash(req.text, meter=req.meter)
        return {
            "digest":           result.digest,
            "semantic_salt":    result.semantic_salt,
            "hybrid_hash":      result.hybrid_hash,
            "meter":            result.meter,
            "block_size":       result.block_size,
            "tokens":           result.tokens,
            "token_count":      len(result.tokens),
            "analyzed":         result.analyzed,
            "graph":            result.graph_edges,
            "normalized_text":  result.normalized_text,
            "resolved_text":    result.resolved_text,
            "node_hashes":      result.node_hashes,
            "syllables":        result.syllables,
            "features":         result.features,
            "total_blocks":     result.total_blocks,
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


# ==============================================================================
# ENTRY POINT
# ==============================================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
