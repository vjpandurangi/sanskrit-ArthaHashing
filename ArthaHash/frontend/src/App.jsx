import React, { useState } from 'react';
import ReactFlow, { Background, Controls } from 'react-flow-renderer';
import 'react-flow-renderer/dist/style.css';

const ArthaHashUI = () => {
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);

  const handleCompute = async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await fetch('http://localhost:8000/api/compute', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: input }),
      });
      if (!response.ok) throw new Error('API Error');
      const result = await response.json();
      setData(result);
    } catch (error) {
      console.error("Error computing hash:", error);
      setError("Failed to compute hash. Please try again.");
    }
    setLoading(false);
  };

  // Transform graph data for React Flow with proper spacing
  const nodes = data?.steps.graph.nodes.map((n, idx) => {
    // Create a circle layout with nodes spread out
    const nodeCount = data?.steps.graph.nodes.length || 1;
    const angle = (idx / nodeCount) * (Math.PI * 2);
    // Radius scales with number of nodes but stays reasonable
    const radius = Math.max(150, Math.min(nodeCount * 50, 300));
    const x = Math.cos(angle) * radius;
    const y = Math.sin(angle) * radius;
    
    return {
      id: n.id,
      data: { label: `${n.data.label}\n(${n.data.features.pos})` },
      position: { x, y },
      style: { background: '#e0f2fe', border: '2px solid #0ea5e9', borderRadius: '8px', padding: 15, fontWeight: 500, minWidth: '120px', textAlign: 'center' }
    };
  }) || [];

  const edges = data?.steps.graph.edges.map(e => ({
    id: e.id,
    source: e.source,
    target: e.target,
    label: e.label,
    type: 'smoothstep',
    animated: true,
    style: { 
      stroke: '#0ea5e9', 
      strokeWidth: 2,
    },
    markerEnd: { type: 'arrowclosed', color: '#0ea5e9' }
  })) || [];

  return (
    <div className="min-h-screen bg-white">
      {/* Navigation Bar */}
      <nav className="sticky top-0 z-50 bg-white/95 backdrop-blur-md border-b border-gray-200 shadow-md">
        <div className="w-full px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <div className="text-2xl font-bold bg-gradient-to-r from-blue-600 to-indigo-600 bg-clip-text text-transparent">
                ArthaHash
              </div>
              <span className="hidden sm:inline text-sm text-gray-500 font-medium">v1.0</span>
            </div>
            <p className="hidden sm:block text-sm text-gray-600">Sanskrit Semantic Hashing</p>
          </div>
        </div>
      </nav>

      {/* Hero Header */}
      <div className="relative w-full bg-gradient-to-b from-blue-600 via-indigo-600 to-purple-600 text-white shadow-2xl">
        <div className="absolute inset-0 opacity-10">
          <div className="absolute top-0 left-0 w-96 h-96 bg-blue-400 rounded-full -translate-x-1/2 -translate-y-1/2 blur-3xl"></div>
          <div className="absolute bottom-0 right-0 w-96 h-96 bg-purple-400 rounded-full translate-x-1/2 translate-y-1/2 blur-3xl"></div>
        </div>
        <div className="relative w-full px-4 sm:px-6 lg:px-8 py-24 sm:py-32 lg:py-40">
          <div className="text-center max-w-5xl mx-auto">
            <div className="mb-6 sm:mb-8">
              <span className="inline-block px-6 py-2 bg-white/20 rounded-full text-sm sm:text-base font-semibold mb-6 backdrop-blur-sm border border-white/30">
                ✨ Advanced Semantic Hashing System
              </span>
            </div>
            <h1 className="text-5xl sm:text-6xl lg:text-7xl font-black mb-4 sm:mb-6 tracking-tight drop-shadow-lg">
              Artha Hash
              <span className="block text-4xl sm:text-5xl lg:text-6xl mt-2 font-bold text-blue-100">
                Version 1.0
              </span>
            </h1>
            <p className="text-xl sm:text-2xl lg:text-3xl font-bold text-white mb-6 sm:mb-8 leading-relaxed drop-shadow-md">
              Generate Semantic Hashes
            </p>
            <p className="text-lg sm:text-xl lg:text-2xl font-semibold text-blue-50 max-w-4xl mx-auto leading-relaxed drop-shadow-md">
              Sanskrit Language in CyberSecurity
            </p>
            <div className="mt-10 sm:mt-12 flex justify-center gap-3">
              <div className="w-2 h-2 bg-white rounded-full opacity-60 animate-pulse"></div>
              <div className="w-2 h-2 bg-white rounded-full opacity-60 animate-pulse" style={{ animationDelay: '0.2s' }}></div>
              <div className="w-2 h-2 bg-white rounded-full opacity-60 animate-pulse" style={{ animationDelay: '0.4s' }}></div>
            </div>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <main className="w-full bg-white">
        <div className="w-full px-3 sm:px-4 md:px-6 lg:px-8 py-6 sm:py-10 md:py-14 lg:py-20 mx-auto">
        
        {/* Description Section */}
        <div className="text-center mb-8 sm:mb-10 md:mb-14 lg:mb-20 w-full lg:max-w-5xl mx-auto px-0">
          <p className="text-xs sm:text-sm md:text-base lg:text-lg text-gray-700 leading-relaxed font-medium">
            🔐 Transform Sanskrit text into cryptographic semantic hashes using advanced linguistic analysis. 
            <br className="hidden sm:block" />
            Leveraging Sanskrit's rich grammatical structure for enhanced cybersecurity applications.
          </p>
        </div>

        {/* Input Section */}
        <div className="w-full lg:max-w-5xl mx-auto bg-white rounded-lg sm:rounded-xl md:rounded-2xl shadow-md sm:shadow-lg border border-gray-200 p-4 sm:p-6 md:p-8 lg:p-12 mb-6 sm:mb-8 md:mb-10">
          <div className="mb-6 sm:mb-8">
            <label className="block text-base sm:text-lg md:text-xl font-bold text-gray-800 mb-3 sm:mb-4">
              📝 Enter Sanskrit Text
            </label>
            <textarea 
              className="w-full h-40 sm:h-56 md:h-72 lg:h-96 p-4 sm:p-6 border-2 sm:border-3 border-gray-300 rounded-lg sm:rounded-xl md:rounded-2xl focus:border-blue-500 focus:ring-3 sm:focus:ring-4 focus:ring-blue-300 font-mono text-xs sm:text-sm md:text-base lg:text-lg transition-all resize-none shadow-sm hover:border-blue-400 hover:shadow-md"
              placeholder="Enter Sanskrit text here... (Example: यदा मनुष्यः धर्मं पालयति तदा सर्वे सुखिनः भवन्ति)"
              value={input}
              onChange={(e) => setInput(e.target.value)}
            />
          </div>
          
          <div className="flex flex-col gap-2 sm:gap-3 md:gap-4">
            <button 
              onClick={handleCompute}
              disabled={loading || !input.trim()}
              className="w-full bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-700 hover:to-indigo-700 disabled:from-gray-400 disabled:to-gray-400 text-white font-bold py-3 sm:py-4 md:py-5 lg:py-6 px-4 sm:px-6 md:px-8 rounded-lg sm:rounded-xl md:rounded-2xl transition-all duration-200 transform hover:scale-105 disabled:cursor-not-allowed disabled:hover:scale-100 text-xs sm:text-sm md:text-base lg:text-lg shadow-md sm:shadow-lg md:shadow-xl hover:shadow-lg sm:hover:shadow-xl md:hover:shadow-2xl"
            >
              {loading ? (
                <span className="flex items-center justify-center gap-2 sm:gap-3">
                  <span className="animate-spin text-lg sm:text-2xl">⏳</span> <span className="hidden sm:inline">Processing...</span><span className="sm:hidden">P...</span>
                </span>
              ) : (
                "✨ Generate"
              )}
            </button>
            
            {input.trim() && (
              <button
                onClick={() => setInput('')}
                className="w-full px-4 sm:px-6 md:px-8 py-3 sm:py-4 md:py-5 border-2 sm:border-3 border-gray-400 text-gray-700 font-bold rounded-lg sm:rounded-xl md:rounded-2xl hover:bg-gray-100 active:bg-gray-200 transition-all duration-200 text-xs sm:text-sm md:text-base lg:text-lg"
              >
                🗑️ Clear
              </button>
            )}
          </div>
          {error && (
            <div className="mt-4 p-4 bg-red-50 border border-red-200 rounded-lg">
              <p className="text-red-700 text-sm">{error}</p>
            </div>
          )}
        </div>

        {/* Results Section */}
        {data && (
          <div className="w-full lg:max-w-5xl mx-auto space-y-4 sm:space-y-6 md:space-y-8 animate-fadeIn px-0">
            
            {/* Step 1 & 2: Normalization & Tokens */}
            <div className="w-full bg-white rounded-lg sm:rounded-xl md:rounded-2xl shadow-md sm:shadow-lg border border-gray-200 overflow-hidden">
              <div className="bg-gradient-to-r from-blue-600 to-indigo-600 px-3 sm:px-6 md:px-8 py-3 sm:py-4 md:py-6">
                <h2 className="text-xs sm:text-sm md:text-lg lg:text-xl font-bold text-white flex items-center gap-2">
                  <span className="bg-white/20 rounded-full w-6 h-6 sm:w-7 sm:h-7 md:w-8 md:h-8 flex items-center justify-center text-xs sm:text-sm">1-2</span>
                  <span>Normalization & Morphological Analysis</span>
                </h2>
              </div>
              
              <div className="p-3 sm:p-5 md:p-8">
                <div className="bg-gradient-to-r from-blue-50 to-indigo-50 p-3 sm:p-4 md:p-5 rounded-lg sm:rounded-xl mb-4 sm:mb-6 border border-blue-200">
                  <p className="text-xs sm:text-sm text-gray-600 mb-2"><span className="font-semibold text-gray-800">Normalized Text:</span></p>
                  <p className="text-xs sm:text-sm md:text-base font-mono text-gray-800 break-words">{data.steps.normalized}</p>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-xs sm:text-sm">
                    <thead>
                      <tr className="bg-gray-100 border-b-2 border-gray-300">
                        <th className="px-2 py-2 sm:p-3 text-left font-semibold text-gray-700">Token</th>
                        <th className="px-2 py-2 sm:p-3 text-left font-semibold text-gray-700">Part of Speech</th>
                        <th className="px-2 py-2 sm:p-3 text-left font-semibold text-gray-700">Features</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.steps.tokens.map((t, i) => (
                        <tr key={i} className="border-b border-gray-200 hover:bg-gray-50 transition-colors">
                          <td className="px-2 py-2 sm:p-3 font-semibold text-gray-900">{t.raw || t}</td>
                          <td className="px-2 py-2 sm:p-3 text-gray-700">{typeof t === 'object' ? (t.pos || '-') : '-'}</td>
                          <td className="px-2 py-2 sm:p-3 text-gray-500 text-xs">{typeof t === 'object' ? (t.case || t.tense || '-') : '-'}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>

            {/* Step 3: Graph Visualization */}
            <div className="w-full bg-white rounded-lg sm:rounded-xl md:rounded-2xl shadow-md sm:shadow-lg border border-gray-200 overflow-hidden">
              <div className="bg-gradient-to-r from-purple-600 to-pink-600 px-3 sm:px-6 md:px-8 py-3 sm:py-4 md:py-6">
                <h2 className="text-xs sm:text-sm md:text-lg lg:text-xl font-bold text-white flex items-center gap-2">
                  <span className="bg-white/20 rounded-full w-6 h-6 sm:w-7 sm:h-7 md:w-8 md:h-8 flex items-center justify-center text-xs sm:text-sm">3</span>
                  Semantic Dependency Graph
                </h2>
              </div>
              
              <div className="p-3 sm:p-5 md:p-8">
                <div style={{ height: 'clamp(250px, 50vh, 500px)' }} className="border-2 border-gray-300 rounded-lg sm:rounded-xl md:rounded-2xl bg-gradient-to-br from-gray-50 to-gray-100 overflow-hidden">
                  <ReactFlow nodes={nodes} edges={edges} fitView>
                    <Background />
                    <Controls />
                  </ReactFlow>
                </div>
                <p className="text-xs text-gray-500 mt-3 sm:mt-4">Visualizing Karaka Relations & Semantic Dependencies</p>
              </div>
            </div>

            {/* Final Hashes */}
            <div className="w-full max-w-5xl mx-auto grid grid-cols-1 md:grid-cols-2 gap-4 sm:gap-6">
              <div className="bg-gradient-to-br from-green-50 to-emerald-50 rounded-lg sm:rounded-xl md:rounded-2xl shadow-md sm:shadow-lg border-2 border-green-300 p-3 sm:p-6 md:p-8 hover:shadow-lg transition-shadow">
                <div className="flex items-center gap-2 mb-3 sm:mb-4">
                  <span className="bg-green-600 rounded-full w-6 sm:w-7 md:w-8 h-6 sm:h-7 md:h-8 flex items-center justify-center text-white text-xs sm:text-sm font-bold">S</span>
                  <h3 className="font-bold text-green-900 text-xs sm:text-sm md:text-base">Semantic Hash</h3>
                </div>
                <p className="text-xs text-gray-600 mb-2 sm:mb-3">(Concept Identifier)</p>
                <div className="bg-white/60 p-2 sm:p-3 rounded-lg border border-green-200">
                  <p className="font-mono text-xs break-all text-gray-800 leading-relaxed">{data.results.semantic_hash}</p>
                </div>
              </div>

              <div className="bg-gradient-to-br from-orange-50 to-amber-50 rounded-lg sm:rounded-xl md:rounded-2xl shadow-md sm:shadow-lg border-2 border-orange-300 p-3 sm:p-6 md:p-8 hover:shadow-lg transition-shadow">
                <div className="flex items-center gap-2 mb-3 sm:mb-4">
                  <span className="bg-orange-600 rounded-full w-6 sm:w-7 md:w-8 h-6 sm:h-7 md:h-8 flex items-center justify-center text-white text-xs sm:text-sm font-bold">H</span>
                  <h3 className="font-bold text-orange-900 text-xs sm:text-sm md:text-base">Hybrid Hash</h3>
                </div>
                <p className="text-xs text-gray-600 mb-2 sm:mb-3">(Document Identifier)</p>
                <div className="bg-white/60 p-2 sm:p-3 rounded-lg border border-orange-200">
                  <p className="font-mono text-xs break-all text-gray-800 leading-relaxed">{data.results.hybrid_hash}</p>
                </div>
              </div>
            </div>

            {/* Info Cards */}
            <div className="w-full lg:max-w-5xl mx-auto grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3 sm:gap-4 mt-6 sm:mt-8 px-0">
              <div className="bg-blue-50 rounded-lg sm:rounded-xl p-3 sm:p-4 md:p-5 border border-blue-200">
                <p className="text-xs font-semibold text-blue-900 mb-1">Tokens</p>
                <p className="text-xl sm:text-2xl font-bold text-blue-600">{data.steps.tokens.length}</p>
              </div>
              <div className="bg-purple-50 rounded-lg sm:rounded-xl p-3 sm:p-4 md:p-5 border border-purple-200">
                <p className="text-xs font-semibold text-purple-900 mb-1">Graph Nodes</p>
                <p className="text-xl sm:text-2xl font-bold text-purple-600">{data.steps.graph.nodes.length}</p>
              </div>
              <div className="bg-pink-50 rounded-lg sm:rounded-xl p-3 sm:p-4 md:p-5 border border-pink-200">
                <p className="text-xs font-semibold text-pink-900 mb-1">Relations</p>
                <p className="text-xl sm:text-2xl font-bold text-pink-600">{data.steps.graph.edges.length}</p>
              </div>
            </div>
          </div>
        )}

        {/* Empty State */}
        {!data && !loading && (
          <div className="w-full lg:max-w-5xl mx-auto text-center py-12 sm:py-16 md:py-20">
            <div className="text-4xl sm:text-5xl md:text-6xl mb-4 opacity-20">📝</div>
            <p className="text-gray-500 text-xs sm:text-sm md:text-base px-4">Enter Sanskrit text above and click "Generate" to begin</p>
          </div>
        )}
        </div>
      </main>

      {/* Footer */}
      <footer className="w-full bg-gradient-to-r from-gray-900 to-gray-800 text-white shadow-2xl mt-12 sm:mt-16 md:mt-20 lg:mt-24 py-8 sm:py-10 md:py-12 lg:py-16">
        <div className="w-full px-3 sm:px-6 md:px-8">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-6 sm:gap-8 mb-6 sm:mb-8">
            <div>
              <h3 className="font-bold text-sm sm:text-base md:text-lg mb-2 sm:mb-3">ArthaHash</h3>
              <p className="text-gray-400 text-xs sm:text-sm">Semantic Sanskrit Hashing for CyberSecurity</p>
            </div>
            <div>
              <h3 className="font-bold text-sm sm:text-base md:text-lg mb-2 sm:mb-3">Technology</h3>
              <p className="text-gray-400 text-xs sm:text-sm">Advanced NLP with Sanskrit Linguistics</p>
            </div>
            <div>
              <h3 className="font-bold text-sm sm:text-base md:text-lg mb-2 sm:mb-3">Version</h3>
              <p className="text-gray-400 text-xs sm:text-sm">v1.0</p>
            </div>
          </div>
          <div className="border-t border-gray-700 pt-6 sm:pt-8">
            <p className="text-center text-xs sm:text-sm text-gray-500">
              © 2026 ArthaHash • Semantic Sanskrit Hashing Engine • All Rights Reserved
            </p>
          </div>
        </div>
      </footer>

      <style>{`
        @keyframes fadeIn {
          from { opacity: 0; transform: translateY(10px); }
          to { opacity: 1; transform: translateY(0); }
        }
        .animate-fadeIn {
          animation: fadeIn 0.3s ease-out;
        }
      `}</style>
    </div>
  );
};

export default ArthaHashUI;