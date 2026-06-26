from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import hashlib
import uvicorn

app = FastAPI()

# Allow React (running on port 5173 usually) to talk to this backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, restrict this to your domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class TextInput(BaseModel):
    text: str

@app.get("/")
def read_root():
    return {"message": "Welcome to ArthaHash Backend"}

@app.get("/api/health")
def health_check():
    return {"status": "healthy"}

@app.post("/api/compute")
def compute_arthahash(input: TextInput):
    """
    Compute ArthaHash for Sanskrit text
    """
    text = input.text
    
    # Simple normalization (placeholder)
    normalized = text.lower().strip()
    
    # Simple tokenization by spaces
    tokens = normalized.split()
    
    # Create simple graph nodes and edges
    graph_nodes = []
    graph_edges = []
    edge_id_counter = 0
    
    # Create nodes for each token
    for i, token in enumerate(tokens):
        node_hash = hashlib.sha256(token.encode()).hexdigest()[:16]
        graph_nodes.append({
            "id": f"node_{i}",
            "data": {"label": token, "features": {"pos": "NOUN", "raw": token}},
            "hash": node_hash
        })
    
    # Create edges with multiple connections for better connectivity
    # 1. Sequential connections (each node to next)
    for i in range(len(tokens) - 1):
        edge_hash = hashlib.sha256(f"{tokens[i]}->{tokens[i+1]}".encode()).hexdigest()[:16]
        graph_edges.append({
            "id": f"edge_{edge_id_counter}",
            "source": f"node_{i}",
            "target": f"node_{i+1}",
            "label": "follows",
            "hash": edge_hash
        })
        edge_id_counter += 1
    
    # 2. Add connections from first to all other nodes (hub-like structure for semantic relationships)
    if len(tokens) > 1:
        for i in range(1, len(tokens)):
            edge_hash = hashlib.sha256(f"{tokens[0]}<->{tokens[i]}".encode()).hexdigest()[:16]
            graph_edges.append({
                "id": f"edge_{edge_id_counter}",
                "source": f"node_0",
                "target": f"node_{i}",
                "label": "relates",
                "hash": edge_hash
            })
            edge_id_counter += 1
    
    # 3. Add back-references for bidirectional relationships
    if len(tokens) > 2:
        for i in range(1, len(tokens) - 1):
            edge_hash = hashlib.sha256(f"{tokens[i]}-prev-{tokens[i-1]}".encode()).hexdigest()[:16]
            graph_edges.append({
                "id": f"edge_{edge_id_counter}",
                "source": f"node_{i}",
                "target": f"node_{i-1}",
                "label": "precedes",
                "hash": edge_hash
            })
            edge_id_counter += 1
    
    # Calculate hashes
    semantic_hash = hashlib.sha256(normalized.encode()).hexdigest()
    hybrid_hash = hashlib.sha256((normalized + semantic_hash).encode()).hexdigest()
    
    return {
        "steps": {
            "original": text,
            "normalized": normalized,
            "tokens": tokens,
            "graph": {
                "nodes": graph_nodes,
                "edges": graph_edges
            }
        },
        "results": {
            "semantic_hash": semantic_hash,
            "hybrid_hash": hybrid_hash
        }
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)