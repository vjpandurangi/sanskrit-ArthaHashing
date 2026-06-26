import { useState, useEffect, useRef, useCallback } from 'react'
import './App.css'

const API = 'http://localhost:8000'

const MODES = [
  { id: 'chandas',  label: 'ChandasHash',   sub: 'prosody-driven · 256-bit' },
  { id: 'artha',    label: 'ArthaHash',      sub: 'semantic · dual-mode'     },
  { id: 'sanskrit', label: 'SanskritHash',   sub: 'combined · meaning-keyed' },
]

export default function App() {
  const [mode, setMode]           = useState('chandas')
  const [text, setText]           = useState('')
  const [meter, setMeter]         = useState('ANUSTUBH')
  const [salt, setSalt]           = useState('')
  const [meters, setMeters]       = useState([])
  const [result, setResult]       = useState(null)
  const [loading, setLoading]     = useState(false)
  const [error, setError]         = useState(null)
  const [showKeyboard, setShowKeyboard] = useState(false)
  const textareaRef = useRef(null)

  const insertChar = useCallback((ch) => {
    const el = textareaRef.current
    if (!el) { setText(t => t + ch); return }
    const start = el.selectionStart
    const end   = el.selectionEnd
    setText(prev => prev.slice(0, start) + ch + prev.slice(end))
    requestAnimationFrame(() => {
      el.selectionStart = el.selectionEnd = start + ch.length
      el.focus()
    })
  }, [])

  useEffect(() => {
    fetch(`${API}/meters`)
      .then(r => r.json())
      .then(data => setMeters(data.meters))
      .catch(() => {})
  }, [])

  const switchMode = (m) => { setMode(m); setResult(null); setError(null) }

  const handleHash = async () => {
    setLoading(true)
    setError(null)
    setResult(null)
    try {
      const endpoint =
        mode === 'chandas'  ? '/hash/chandas'  :
        mode === 'artha'    ? '/hash/artha'    :
                              '/hash/sanskrit'

      const body =
        mode === 'chandas'  ? { text, meter, salt } :
        mode === 'artha'    ? { text }               :
                              { text, meter }

      const res = await fetch(`${API}${endpoint}`, {
        method:  'POST',
        headers: { 'Content-Type': 'application/json' },
        body:    JSON.stringify(body),
      })
      if (!res.ok) {
        const err = await res.json()
        throw new Error(err.detail || 'Server error')
      }
      setResult(await res.json())
    } catch (e) {
      setError(e.message === 'Failed to fetch'
        ? 'Cannot reach backend. Start it with: uvicorn app:app --reload --port 8000'
        : e.message)
    } finally {
      setLoading(false)
    }
  }

  const needsMeter = mode === 'chandas' || mode === 'sanskrit'

  return (
    <div className="app">
      <header>
        <h1>ShabdaHash</h1>
        <p>Cryptographic hashing rooted in Sanskrit linguistics · Three approaches</p>
      </header>

      <div className="main-layout">
        {/* ── Left column: tabs + input + results ── */}
        <div className="left-col">
          <div className="mode-tabs">
            {MODES.map(m => (
              <button
                key={m.id}
                className={`tab${mode === m.id ? ' active' : ''}`}
                onClick={() => switchMode(m.id)}
              >
                {m.label}
                <span className="tab-sub">{m.sub}</span>
              </button>
            ))}
          </div>

          {mode === 'sanskrit' && (
            <div className="mode-banner">
              <strong>Combined Mode</strong> — ArthaHash extracts a semantic fingerprint
              from the dependency graph, which becomes the salt for ChandasHash.
              Both meaning and prosodic structure independently influence the final digest.
            </div>
          )}

          <div className="card">
            <div className="input-label-row">
              <label className="field-label">Input text</label>
              <button
                className={`kbd-toggle${showKeyboard ? ' active' : ''}`}
                onClick={() => setShowKeyboard(v => !v)}
                title="Toggle Devanagari keyboard"
              >
                क&#8203;ख&#8203;ग {showKeyboard ? '▲' : '▼'}
              </button>
            </div>
            <textarea
              ref={textareaRef}
              value={text}
              onChange={e => setText(e.target.value)}
              placeholder={
                mode === 'chandas'  ? 'Enter Sanskrit (Devanagari) or any text…' :
                mode === 'artha'    ? 'Enter Sanskrit text (Devanagari recommended)…' :
                                      'Enter Sanskrit text for combined hashing…'
              }
              rows={5}
            />
            {showKeyboard && <DevKeyboard onInsert={insertChar} />}

            {needsMeter && (
              <div className="options">
                <div className="field">
                  <label className="field-label">Meter (Chandas)</label>
                  <select value={meter} onChange={e => setMeter(e.target.value)}>
                    {meters.length === 0
                      ? <option value="ANUSTUBH">ANUSTUBH (32 syllables)</option>
                      : meters.map(m => (
                          <option key={m.id} value={m.id}>
                            {m.id} — {m.syllables} syllables / block
                          </option>
                        ))
                    }
                  </select>
                </div>
                {mode === 'chandas' && (
                  <div className="field">
                    <label className="field-label">Salt <span className="optional">(optional)</span></label>
                    <input
                      value={salt}
                      onChange={e => setSalt(e.target.value)}
                      placeholder="domain-separation string"
                    />
                  </div>
                )}
                {mode === 'sanskrit' && (
                  <div className="field">
                    <label className="field-label">Salt</label>
                    <input value="auto (semantic hash)" disabled className="disabled-input" />
                  </div>
                )}
              </div>
            )}

            <button
              className="hash-btn"
              onClick={handleHash}
              disabled={loading || !text.trim()}
            >
              {loading ? 'Computing…' : 'Compute Hash'}
            </button>

            {error && <div className="error">{error}</div>}
          </div>

          {result && mode === 'chandas'  && <ChandasTrace  r={result} />}
          {result && mode === 'artha'    && <ArthaTrace    r={result} />}
          {result && mode === 'sanskrit' && <SanskritTrace r={result} />}
        </div>

        {/* ── Right column: algorithm explainer ── */}
        <aside className="algo-panel">
          <AlgoPanel mode={mode} />
        </aside>
      </div>

      <footer>
        ShabdaHash · Sanskrit Linguistic Hashing · Research Prototype · Not for production crypto use
      </footer>
    </div>
  )
}


/* ══════════════════════════════════════════════════════════════════════
   PIPELINE TRACE COMPONENTS
   ══════════════════════════════════════════════════════════════════════ */

/* Syllable class descriptions for tooltip */
const _SYL_DESC = [
  '∪ laghu · open · plain',
  '— guru · open · plain',
  '∪ laghu · closed',
  '— guru · closed',
  '∪ laghu · nasal/visarga',
  '— guru · nasal/visarga',
  '∪ laghu · closed · nasal',
  '— guru · closed · nasal',
]

function TraceStep({ num, title, last, children }) {
  return (
    <div className={`trace-step${last ? ' trace-step-last' : ''}`}>
      <div className="trace-step-head">
        <span className="trace-num">{num}</span>
        <span className="trace-title">{title}</span>
      </div>
      <div className="trace-body">{children}</div>
    </div>
  )
}

function SylChips({ syllables, features }) {
  return (
    <div className="syl-chips-wrap">
      <div className="syl-chips">
        {syllables.map((s, i) => {
          const f   = features[i] ?? 0
          const w   = f & 1           // weight bit
          const cl  = (f >> 1) & 1   // closure bit
          const nas = (f >> 2) & 1   // nasal bit
          const cls = `syl-chip w${w}${cl ? ' closed' : ''}${nas ? ' nasal' : ''}`
          return (
            <span key={i} className={cls} title={_SYL_DESC[f]}>
              <span className="syl-text">{s}</span>
              <span className="syl-class">{f}</span>
            </span>
          )
        })}
      </div>
      <div className="syl-legend">
        <span className="legend-laghu">∪ laghu (short)</span>
        <span className="legend-guru">— guru (long)</span>
        <span className="legend-note">dashed = closed · ~ = nasal · number = 3-bit class</span>
      </div>
    </div>
  )
}

function NodeHashList({ nodeHashes }) {
  if (!nodeHashes || nodeHashes.length === 0) return <span className="trace-dim">—</span>
  return (
    <div className="node-hash-list">
      {nodeHashes.map(n => (
        <div key={n.id} className="nh-row">
          <span className="nh-id">{n.id}</span>
          <span className="nh-token">{n.token}</span>
          <span className="nh-arr">→</span>
          <code className="nh-hash">{n.hash.slice(0, 16)}…</code>
        </div>
      ))}
    </div>
  )
}

/* ── ChandasHash trace ─────────────────────────────────────────────── */
function ChandasTrace({ r }) {
  const dataSyl  = r.syllables?.length ?? 0
  const numBlocks = r.total_blocks ?? 0

  return (
    <div className="trace-panel">
      <div className="trace-panel-title">ChandasHash · Pipeline Trace</div>

      <TraceStep num="1" title="Normalize (NFC Unicode)">
        <code className="trace-text">{r.normalized_text || r.digest}</code>
      </TraceStep>

      <TraceStep num="2" title={`Syllabify · ${dataSyl} syllables`}>
        {r.syllables?.length > 0
          ? <SylChips syllables={r.syllables} features={r.features} />
          : <span className="trace-dim">—</span>}
      </TraceStep>

      <TraceStep num="3" title={`Block Formation · ${r.meter} · ${r.block_size} syllables/block`}>
        <span className="trace-text">
          {dataSyl} data syllables → padded to {numBlocks} block{numBlocks !== 1 ? 's' : ''} × {r.block_size}
          <span className="trace-dim"> (last block = length encoding)</span>
        </span>
      </TraceStep>

      <TraceStep num="4" title="Compress + Finalize (12 diffusion rounds)" last>
        <div className="trace-digest-wrap">
          <span className="trace-digest-label">256-bit digest</span>
          <code className="digest">{r.digest}</code>
        </div>
      </TraceStep>
    </div>
  )
}

/* ── ArthaHash trace ───────────────────────────────────────────────── */
function ArthaTrace({ r }) {
  const sandhiChanged = r.resolved_text && r.resolved_text !== r.normalized_text

  return (
    <div className="trace-panel">
      <div className="trace-panel-title">ArthaHash · Pipeline Trace</div>

      <TraceStep num="1" title="Normalize (NFC · strip dandas)">
        <code className="trace-text">{r.normalized_text || '—'}</code>
      </TraceStep>

      <TraceStep num="2" title="Resolve Sandhi">
        {sandhiChanged
          ? <code className="trace-text">{r.resolved_text}</code>
          : <span className="trace-dim">no sandhi junctions detected — text unchanged</span>}
      </TraceStep>

      <TraceStep num="3" title={`Tokenize · ${r.tokens?.length ?? 0} tokens`}>
        <div className="token-chips">
          {(r.tokens || []).map((t, i) => <span key={i} className="token-chip">{t}</span>)}
        </div>
      </TraceStep>

      <TraceStep num="4" title="Morphological Analysis">
        <TokenTable analyzed={r.analyzed} />
      </TraceStep>

      <TraceStep num="5" title="Karaka Dependency Graph">
        <KarakaGraph graph={r.graph} tokens={r.tokens} analyzed={r.analyzed} compact />
      </TraceStep>

      <TraceStep num="6" title="Node Hashing (SHA-256 per token's semantic features)">
        <NodeHashList nodeHashes={r.node_hashes} />
      </TraceStep>

      <TraceStep num="7" title="Dual Hash Output" last>
        <div className="trace-digest-pair">
          <div className="trace-digest-wrap">
            <span className="trace-digest-label">Semantic Hash — Concept ID (order-independent)</span>
            <code className="digest">{r.semantic_hash}</code>
          </div>
          <div className="trace-digest-wrap">
            <span className="trace-digest-label">Hybrid Hash — Document ID (order-sensitive)</span>
            <code className="digest">{r.hybrid_hash}</code>
          </div>
        </div>
      </TraceStep>
    </div>
  )
}

/* ── SanskritHash (combined) trace ─────────────────────────────────── */
function SanskritTrace({ r }) {
  const sandhiChanged = r.resolved_text && r.resolved_text !== r.normalized_text
  const dataSyl = r.syllables?.length ?? 0
  const numBlocks = r.total_blocks ?? 0

  return (
    <div className="trace-panel">
      <div className="trace-panel-title">SanskritHash · Combined Pipeline Trace</div>

      {/* ── Stage 1: ArthaHash ─── */}
      <div className="trace-stage-label trace-stage-artha">Stage 1 · ArthaHash — Semantic Analysis</div>

      <TraceStep num="1" title="Normalize">
        <code className="trace-text">{r.normalized_text || '—'}</code>
      </TraceStep>

      <TraceStep num="2" title="Resolve Sandhi">
        {sandhiChanged
          ? <code className="trace-text">{r.resolved_text}</code>
          : <span className="trace-dim">no changes</span>}
      </TraceStep>

      <TraceStep num="3" title={`Tokenize · ${r.tokens?.length ?? 0} tokens`}>
        <div className="token-chips">
          {(r.tokens || []).map((t, i) => <span key={i} className="token-chip">{t}</span>)}
        </div>
      </TraceStep>

      <TraceStep num="4" title="Morphology + Karaka Graph">
        <TokenTable analyzed={r.analyzed} compact />
        <KarakaGraph graph={r.graph} tokens={r.tokens} analyzed={r.analyzed} compact />
      </TraceStep>

      <TraceStep num="5" title="Node Hashing">
        <NodeHashList nodeHashes={r.node_hashes} />
      </TraceStep>

      <TraceStep num="6" title="Semantic Hash → becomes ChandasHash salt">
        <div className="trace-digest-wrap">
          <span className="trace-digest-label">Semantic salt (meaning fingerprint)</span>
          <code className="digest">{r.semantic_salt}</code>
        </div>
      </TraceStep>

      {/* ── Arrow between stages ─── */}
      <div className="trace-stage-arrow">
        <span className="tsa-line" />
        <span className="tsa-label">semantic hash flows as salt ↓</span>
        <span className="tsa-line" />
      </div>

      {/* ── Stage 2: ChandasHash ─── */}
      <div className="trace-stage-label trace-stage-chandas">Stage 2 · ChandasHash — Prosodic Compression (meaning-keyed)</div>

      <TraceStep num="7" title={`Syllabify · ${dataSyl} syllables`}>
        {r.syllables?.length > 0
          ? <SylChips syllables={r.syllables} features={r.features} />
          : <span className="trace-dim">—</span>}
      </TraceStep>

      <TraceStep num="8" title={`Block Formation · ${r.meter} · ${r.block_size} syllables/block`}>
        <span className="trace-text">
          {dataSyl} syllables → {numBlocks} block{numBlocks !== 1 ? 's' : ''} × {r.block_size}
        </span>
      </TraceStep>

      <TraceStep num="9" title="Compress + Finalize" last>
        <div className="trace-digest-wrap">
          <span className="trace-digest-label">Final 256-bit digest (meaning-keyed prosodic hash)</span>
          <code className="digest highlight">{r.digest}</code>
        </div>
      </TraceStep>
    </div>
  )
}

/* ══════════════════════════════════════════════════════════════════════
   DEVANAGARI VIRTUAL KEYBOARD
   ══════════════════════════════════════════════════════════════════════ */

const _KBD_ROWS = [
  {
    label: 'स्वर · Vowels',
    keys: [
      { ch: 'अ', hint: 'a' }, { ch: 'आ', hint: 'ā' }, { ch: 'इ', hint: 'i' },
      { ch: 'ई', hint: 'ī' }, { ch: 'उ', hint: 'u' }, { ch: 'ऊ', hint: 'ū' },
      { ch: 'ए', hint: 'e' }, { ch: 'ऐ', hint: 'ai' }, { ch: 'ओ', hint: 'o' },
      { ch: 'औ', hint: 'au' }, { ch: 'ऋ', hint: 'ṛ' }, { ch: 'ॠ', hint: 'ṝ' },
    ],
  },
  {
    label: 'मात्रा · Vowel signs',
    keys: [
      { ch: 'ा', hint: 'ā' }, { ch: 'ि', hint: 'i' }, { ch: 'ी', hint: 'ī' },
      { ch: 'ु', hint: 'u' }, { ch: 'ू', hint: 'ū' }, { ch: 'ृ', hint: 'ṛ' },
      { ch: 'े', hint: 'e' }, { ch: 'ै', hint: 'ai' }, { ch: 'ो', hint: 'o' },
      { ch: 'ौ', hint: 'au' }, { ch: '्', hint: '·' }, { ch: 'ं', hint: 'ṃ' },
      { ch: 'ः', hint: 'ḥ' }, { ch: 'ऽ', hint: '\'' },
    ],
  },
  {
    label: 'क-वर्ग',
    keys: [
      { ch: 'क', hint: 'ka' }, { ch: 'ख', hint: 'kha' }, { ch: 'ग', hint: 'ga' },
      { ch: 'घ', hint: 'gha' }, { ch: 'ङ', hint: 'ṅa' },
    ],
  },
  {
    label: 'च-वर्ग',
    keys: [
      { ch: 'च', hint: 'ca' }, { ch: 'छ', hint: 'cha' }, { ch: 'ज', hint: 'ja' },
      { ch: 'झ', hint: 'jha' }, { ch: 'ञ', hint: 'ña' },
    ],
  },
  {
    label: 'ट-वर्ग',
    keys: [
      { ch: 'ट', hint: 'ṭa' }, { ch: 'ठ', hint: 'ṭha' }, { ch: 'ड', hint: 'ḍa' },
      { ch: 'ढ', hint: 'ḍha' }, { ch: 'ण', hint: 'ṇa' },
    ],
  },
  {
    label: 'त-वर्ग',
    keys: [
      { ch: 'त', hint: 'ta' }, { ch: 'थ', hint: 'tha' }, { ch: 'द', hint: 'da' },
      { ch: 'ध', hint: 'dha' }, { ch: 'न', hint: 'na' },
    ],
  },
  {
    label: 'प-वर्ग',
    keys: [
      { ch: 'प', hint: 'pa' }, { ch: 'फ', hint: 'pha' }, { ch: 'ब', hint: 'ba' },
      { ch: 'भ', hint: 'bha' }, { ch: 'म', hint: 'ma' },
    ],
  },
  {
    label: 'अन्तःस्थ · सिबिलन्त',
    keys: [
      { ch: 'य', hint: 'ya' }, { ch: 'र', hint: 'ra' }, { ch: 'ल', hint: 'la' },
      { ch: 'व', hint: 'va' }, { ch: 'श', hint: 'śa' }, { ch: 'ष', hint: 'ṣa' },
      { ch: 'स', hint: 'sa' }, { ch: 'ह', hint: 'ha' },
    ],
  },
  {
    label: 'अन्य · Other',
    keys: [
      { ch: 'ॐ', hint: 'oṃ' }, { ch: '।', hint: '।' }, { ch: '॥', hint: '॥' },
      { ch: ' ', hint: '⎵' },
    ],
  },
]

function DevKeyboard({ onInsert }) {
  return (
    <div className="dev-keyboard">
      {_KBD_ROWS.map(row => (
        <div key={row.label} className="kbd-row">
          <span className="kbd-row-label">{row.label}</span>
          <div className="kbd-keys">
            {row.keys.map(({ ch, hint }) => (
              <button
                key={ch}
                className="kbd-key"
                onClick={() => onInsert(ch)}
                title={hint}
                onMouseDown={e => e.preventDefault()}
              >
                {ch === ' ' ? '⎵' : ch}
                <span className="kbd-hint">{hint}</span>
              </button>
            ))}
          </div>
        </div>
      ))}
      <div className="kbd-hint-note">
        Click a character to insert it at the cursor · ् = virama (halant) · ं ः = anusvara / visarga
      </div>
    </div>
  )
}


/* ══════════════════════════════════════════════════════════════════════
   ALGORITHM EXPLAINER PANELS
   ══════════════════════════════════════════════════════════════════════ */

function AlgoPanel({ mode }) {
  if (mode === 'chandas')  return <ChandasAlgo />
  if (mode === 'artha')    return <ArthaAlgo />
  return <SanskritAlgo />
}

/* ── ChandasHash explainer ─────────────────────────────────────────── */
function ChandasAlgo() {
  return (
    <div className="algo-content algo-chandas">
      <div className="algo-header">
        <span className="algo-icon-big">📜</span>
        <div>
          <div className="algo-title-main">ChandasHash</div>
          <div className="algo-subtitle">The Rhythm Fingerprint</div>
        </div>
      </div>

      <p className="algo-intro">
        Sanskrit poetry has strict rules about syllable length — like music has
        short notes and held notes. This engine turns your text into a
        <strong> beat pattern</strong>, then compresses it into a unique 256-bit fingerprint.
      </p>

      <div className="algo-visual chandas-visual">
        <div className="cv-row">
          <span className="cv-syl short">ra</span>
          <span className="cv-syl long">māḥ</span>
          <span className="cv-syl short">pha</span>
          <span className="cv-syl long">lam</span>
        </div>
        <div className="cv-row cv-labels">
          <span>light ∪</span>
          <span>heavy —</span>
          <span>light ∪</span>
          <span>heavy —</span>
        </div>
        <div className="cv-bits">
          001 · 011 · 000 · 010 · …
        </div>
      </div>

      <div className="algo-steps">
        <AlgoStep accent="chandas" num="1" icon="✍️" title="Syllabify"
          desc="Every word is split into its smallest sound units (syllables)" />
        <StepArrow />
        <AlgoStep accent="chandas" num="2" icon="🏷️" title="Classify (3-bit)"
          desc="Each syllable scores 0–7 based on vowel weight, closure &amp; nasalisation" />
        <StepArrow />
        <AlgoStep accent="chandas" num="3" icon="📐" title="Form Blocks"
          desc={<>Group syllables by the chosen meter<br /><em>e.g. ANUSTUBH = 32 syllables/block</em></>} />
        <StepArrow />
        <AlgoStep accent="chandas" num="4" icon="🔄" title="Compress"
          desc="Each block is scrambled using bit-rotation and mathematical constants derived from φ, √2, √3" />
        <StepArrow />
        <AlgoStep accent="chandas" num="5" icon="🔒" title="256-bit Digest"
          desc="64 hex characters — the prosodic fingerprint of your text" />
      </div>

      <div className="algo-insight chandas-insight">
        <span className="insight-icon">💡</span>
        <div>
          <strong>Key property</strong><br />
          Swap even one syllable → completely different hash.
          Change the meter → completely different hash.
        </div>
      </div>
    </div>
  )
}

/* ── ArthaHash explainer ───────────────────────────────────────────── */
function ArthaAlgo() {
  return (
    <div className="algo-content algo-artha">
      <div className="algo-header">
        <span className="algo-icon-big">🧠</span>
        <div>
          <div className="algo-title-main">ArthaHash</div>
          <div className="algo-subtitle">The Meaning Fingerprint</div>
        </div>
      </div>

      <p className="algo-intro">
        Sanskrit grammar defines 8 <strong>karaka</strong> roles — who acts,
        who receives, what tool is used, where it happens.
        ArthaHash captures <em>relationships between words</em>, not just their order.
      </p>

      <div className="algo-visual artha-visual">
        <div className="av-node verb">गच्छति<span className="av-role">verb</span></div>
        <div className="av-edges">
          <div className="av-edge">
            <span className="av-word noun">रामः</span>
            <span className="av-arrow">──karta──▶</span>
          </div>
          <div className="av-edge">
            <span className="av-word noun">वनम्</span>
            <span className="av-arrow">──karma──▶</span>
          </div>
        </div>
      </div>

      <div className="algo-steps">
        <AlgoStep accent="artha" num="1" icon="✂️" title="Tokenize"
          desc="Split text into individual words, resolve sandhi (sound-joining rules)" />
        <StepArrow />
        <AlgoStep accent="artha" num="2" icon="🔍" title="Grammatical Analysis"
          desc="Identify part-of-speech and Paninian case for each word (agent, object, instrument…)" />
        <StepArrow />
        <AlgoStep accent="artha" num="3" icon="🕸️" title="Build Karaka Graph"
          desc="Draw relationship arrows between words based on their grammatical roles" />
        <StepArrow />
        <AlgoStep accent="artha" num="4" icon="📊" title="Two Hashes"
          desc={<><strong>Semantic:</strong> sort relations (order-independent)<br /><strong>Hybrid:</strong> keep sequence (order-sensitive)</>} />
      </div>

      <div className="algo-dual-hash">
        <div className="dh-box semantic">
          <div className="dh-label">Semantic Hash</div>
          <div className="dh-desc">Same whether you say<br />"Ram goes to forest"<br />or "To forest goes Ram"</div>
          <div className="dh-tag">= Concept ID</div>
        </div>
        <div className="dh-box hybrid">
          <div className="dh-label">Hybrid Hash</div>
          <div className="dh-desc">Changes with word order — unique to this exact phrasing</div>
          <div className="dh-tag">= Document ID</div>
        </div>
      </div>

      <div className="algo-insight artha-insight">
        <span className="insight-icon">💡</span>
        <div>
          <strong>Key property</strong><br />
          Same meaning, any word order → same Semantic Hash.
          Same words, different order → different Hybrid Hash.
        </div>
      </div>
    </div>
  )
}

/* ── SanskritHash explainer ────────────────────────────────────────── */
function SanskritAlgo() {
  return (
    <div className="algo-content algo-sanskrit">
      <div className="algo-header">
        <span className="algo-icon-big">🔗</span>
        <div>
          <div className="algo-title-main">SanskritHash</div>
          <div className="algo-subtitle">Meaning Locks the Pattern</div>
        </div>
      </div>

      <p className="algo-intro">
        The most powerful mode. Your text's <strong>meaning becomes the key</strong> and
        its <strong>sound pattern becomes the lock</strong>. Both must match for
        two hashes to be equal.
      </p>

      <div className="algo-pipeline">
        <div className="ap-block ap-input">
          <span className="ap-icon">📝</span>
          <span>Your Sanskrit text</span>
        </div>

        <div className="ap-arrow-v">↓</div>

        <div className="ap-block ap-stage artha-stage">
          <div className="ap-stage-label">Stage 1 · ArthaHash</div>
          <div className="ap-stage-desc">
            Reads the grammar.<br />
            Builds the relationship map.<br />
            Produces a <strong>meaning fingerprint</strong>.
          </div>
          <div className="ap-output">🔑 Semantic Hash = the KEY</div>
        </div>

        <div className="ap-arrow-v">↓  key flows down  ↓</div>

        <div className="ap-block ap-stage chandas-stage">
          <div className="ap-stage-label">Stage 2 · ChandasHash</div>
          <div className="ap-stage-desc">
            Reads the syllable rhythm.<br />
            Hashes the sound pattern<br />
            <strong>using the meaning key as salt</strong>.
          </div>
          <div className="ap-output">🔒 Prosodic Hash = the LOCK</div>
        </div>

        <div className="ap-arrow-v">↓</div>

        <div className="ap-block ap-final">
          <span className="ap-icon">🛡️</span>
          <span><strong>Final 256-bit Digest</strong></span>
        </div>
      </div>

      <div className="algo-sensitivity">
        <div className="sens-title">Three layers of sensitivity</div>
        <div className="sens-row"><span className="sens-dot red"></span><strong>Meaning changes</strong> — different key → new hash</div>
        <div className="sens-row"><span className="sens-dot blue"></span><strong>Word order changes</strong> — different rhythm → new hash</div>
        <div className="sens-row"><span className="sens-dot green"></span><strong>Any syllable changes</strong> — different pattern → new hash</div>
      </div>

      <div className="algo-insight sanskrit-insight">
        <span className="insight-icon">💡</span>
        <div>
          <strong>Key property</strong><br />
          Two texts that mean the same thing but differ in phrasing
          will share the same <em>key</em> but produce different <em>digests</em>.
        </div>
      </div>
    </div>
  )
}

/* ── Shared algo sub-components ────────────────────────────────────── */
function AlgoStep({ accent, num, icon, title, desc }) {
  return (
    <div className={`algo-step algo-step-${accent}`}>
      <div className="as-head">
        <span className="as-num">{num}</span>
        <span className="as-icon">{icon}</span>
        <span className="as-title">{title}</span>
      </div>
      <div className="as-desc">{desc}</div>
    </div>
  )
}

function StepArrow() {
  return <div className="step-arrow">↓</div>
}


/* ══════════════════════════════════════════════════════════════════════
   HASH RESULT COMPONENTS
   ══════════════════════════════════════════════════════════════════════ */

/* ── ChandasHash result ────────────────────────────────────────────── */
function ChandasResult({ r }) {
  return (
    <div className="result">
      <div className="result-meta">
        <Chip label="Meter"      value={r.meter} />
        <Chip label="Block size" value={`${r.block_size} syllables`} />
        <Chip label="Bits"       value={r.bits} />
        <Chip label="Salt"       value={r.salted ? 'yes' : 'none'} />
      </div>
      <DigestBlock label="256-bit digest" value={r.digest} />
    </div>
  )
}

/* ── ArthaHash result ──────────────────────────────────────────────── */
function ArthaResult({ r }) {
  return (
    <div className="result">
      <DigestBlock label="Semantic Hash — Concept ID (order-independent)" value={r.semantic_hash} />
      <DigestBlock label="Hybrid Hash — Document ID (order-sensitive)"    value={r.hybrid_hash} />
      <TokenTable analyzed={r.analyzed} />
      <KarakaGraph graph={r.graph} tokens={r.tokens} analyzed={r.analyzed} />
    </div>
  )
}

/* ── SanskritHash (combined) result ───────────────────────────────── */
function SanskritResult({ r }) {
  return (
    <div className="result">
      <div className="pipeline-steps">
        <PipelineStep num="1" title="ArthaHash — Semantic Analysis" accent="artha">
          <TokenTable analyzed={r.analyzed} compact />
          <KarakaGraph graph={r.graph} tokens={r.tokens} analyzed={r.analyzed} compact />
          <DigestBlock label="Semantic Salt (used in Stage 2)" value={r.semantic_salt} dim />
        </PipelineStep>

        <div className="pipeline-arrow">
          <span className="arrow-label">semantic hash becomes salt</span>
          <span className="arrow-icon">↓</span>
        </div>

        <PipelineStep
          num="2"
          title={`ChandasHash — Prosodic Compression  (${r.meter}, ${r.block_size} syllables/block)`}
          accent="chandas"
        >
          <div className="salt-used">
            <span className="field-label">Salt (from Stage 1)</span>
            <code className="digest dim">{r.semantic_salt}</code>
          </div>
        </PipelineStep>
      </div>

      <div className="final-digest-wrapper">
        <DigestBlock label="FINAL DIGEST — Meaning-Keyed Prosodic Hash (256-bit)" value={r.digest} highlight />
      </div>
    </div>
  )
}


/* ══════════════════════════════════════════════════════════════════════
   SHARED UI COMPONENTS
   ══════════════════════════════════════════════════════════════════════ */

function DigestBlock({ label, value, dim, highlight }) {
  return (
    <div className="digest-block">
      <span className="digest-label">{label}</span>
      <code className={`digest${dim ? ' dim' : ''}${highlight ? ' highlight' : ''}`}>{value}</code>
    </div>
  )
}

function TokenTable({ analyzed, compact }) {
  if (!analyzed || analyzed.length === 0) return null
  return (
    <div className={`analysis${compact ? ' compact' : ''}`}>
      {!compact && <span className="section-title">Token Analysis</span>}
      <table>
        <thead>
          <tr><th>Token</th><th>POS (संज्ञा)</th><th>विभक्ति / लकार</th></tr>
        </thead>
        <tbody>
          {analyzed.map((t, i) => {
            const morphSa = (t.case  && CASE_SA[t.case])
                         || (t.tense && TENSE_SA[t.tense])
                         || t.case || t.tense || '—'
            const posSa   = POS_SA[t.pos] ?? t.pos
            return (
            <tr key={i}>
              <td className="token-cell">{t.raw}</td>
              <td><span className={`pos pos-${t.pos}`}>{posSa}</span></td>
              <td className="dim">{morphSa}</td>
            </tr>
            )
          })}
        </tbody>

      </table>
    </div>
  )
}

/* ── Sanskrit morphological labels ─────────────────────────────────── */
const CASE_SA = {
  nom:  'प्रथमा',    // nominative   — कर्ता
  acc:  'द्वितीया',  // accusative   — कर्म
  inst: 'तृतीया',    // instrumental — करण
  dat:  'चतुर्थी',   // dative       — सम्प्रदान
  abl:  'पञ्चमी',    // ablative     — अपादान
  gen:  'षष्ठी',     // genitive     — सम्बन्ध
  loc:  'सप्तमी',    // locative     — अधिकरण
  voc:  'सम्बोधन',   // vocative
}

const TENSE_SA = {
  lat: 'लट्',    // present
  lit: 'लिट्',   // perfect
  lut: 'लुट्',   // 1st future
  lrt: 'लृट्',   // 2nd future
  lot: 'लोट्',   // imperative
  lan: 'लङ्',    // imperfect
  lin: 'लिङ्',   // optative
  lun: 'लुङ्',   // aorist
  lrn: 'लृङ्',   // conditional
}

const POS_SA = {
  verb:         'क्रिया',
  noun:         'संज्ञा',
  pronoun:      'सर्वनाम',
  indeclinable: 'अव्यय',
  unknown:      'अज्ञात',
}

const KARAKA_SA = {
  karta:       'कर्ता',
  karma:       'कर्म',
  karana:      'करण',
  sampradana:  'सम्प्रदान',
  apadana:     'अपादान',
  adhikarana:  'अधिकरण',
  sambandha:   'सम्बन्ध',
}

const NODE_COLORS = {
  verb:         '#16a34a',
  noun:         '#2563eb',
  pronoun:      '#7c3aed',
  indeclinable: '#d97706',
  unknown:      '#6b7280',
}

function KarakaGraph({ graph, tokens, analyzed, compact }) {
  if (!tokens || tokens.length === 0) return null

  const W       = 560
  const nodeR   = 32
  const nodeY   = 175
  const padX    = 64
  const n       = tokens.length
  const spacing = n > 1 ? (W - padX * 2) / (n - 1) : 0

  const pos = tokens.map((_, i) => ({
    x: n === 1 ? W / 2 : padX + i * spacing,
    y: nodeY,
  }))

  const nodeColor = i => NODE_COLORS[analyzed?.[i]?.pos] ?? NODE_COLORS.unknown

  return (
    <div className={`karaka-graph${compact ? ' compact' : ''}`}>
      <span className="section-title">Karaka Dependency Graph</span>
      <svg
        viewBox={`0 -10 ${W} ${nodeY + nodeR + 56}`}
        width="100%"
        style={{ overflow: 'visible', display: 'block' }}
      >
        <defs>
          <marker id="kg-arr" markerWidth="9" markerHeight="7" refX="9" refY="3.5" orient="auto">
            <polygon points="0 0, 9 3.5, 0 7" fill="var(--accent)" />
          </marker>
        </defs>

        {(graph || []).map((edge, i) => {
          const si = parseInt(edge.source.slice(1))
          const ti = parseInt(edge.target.slice(1))
          if (isNaN(si) || isNaN(ti) || si === ti || !pos[si] || !pos[ti]) return null

          const s   = pos[si]
          const t   = pos[ti]
          const sx  = s.x,  sy = s.y - nodeR
          const ex  = t.x,  ey = t.y - nodeR
          const mx  = (sx + ex) / 2
          const dist = Math.abs(ex - sx)
          const arcH = Math.min(Math.max(52, dist * 0.45), 120)
          const cy   = Math.min(sy, ey) - arcH
          const relSa = KARAKA_SA[edge.relation] ?? edge.relation

          return (
            <g key={i}>
              <path
                d={`M ${sx} ${sy} Q ${mx} ${cy} ${ex} ${ey}`}
                fill="none"
                stroke="var(--accent)"
                strokeWidth="1.8"
                markerEnd="url(#kg-arr)"
              />
              {/* Sanskrit karaka name on arc */}
              <text x={mx} y={cy - 10} textAnchor="middle" fontSize="12"
                fontWeight="700" fill="var(--accent)" fontFamily="system-ui, sans-serif">
                {relSa}
              </text>
              {/* English transliteration below in smaller muted text */}
              <text x={mx} y={cy + 3} textAnchor="middle" fontSize="9"
                fill="var(--text-muted)" fontFamily="system-ui, sans-serif" opacity="0.8">
                ({edge.relation})
              </text>
            </g>
          )
        })}

        {tokens.map((token, i) => {
          const { x, y } = pos[i]
          const a        = analyzed?.[i]
          const caseSa   = (a?.case  && CASE_SA[a.case])   || ''
          const tenseSa  = (a?.tense && TENSE_SA[a.tense]) || ''
          const morphSa  = caseSa || tenseSa
          const posSa    = POS_SA[a?.pos] ?? ''
          return (
            <g key={i}>
              <circle cx={x} cy={y} r={nodeR} fill={nodeColor(i)} stroke="#fff" strokeWidth="2" />
              <text x={x} y={y} textAnchor="middle" dominantBaseline="middle"
                fontSize="12" fontWeight="600" fill="#fff" fontFamily="system-ui, sans-serif">
                {token}
              </text>
              {/* Sanskrit vibhakti / lakara */}
              <text x={x} y={y + nodeR + 14} textAnchor="middle"
                fontSize="11" fontWeight="600" fill="var(--accent)" fontFamily="system-ui, sans-serif">
                {morphSa}
              </text>
              {/* Sanskrit POS name */}
              <text x={x} y={y + nodeR + 27} textAnchor="middle"
                fontSize="9" fill="var(--text-muted)" fontFamily="system-ui, sans-serif">
                {posSa}
              </text>
            </g>
          )
        })}
      </svg>
    </div>
  )
}

function PipelineStep({ num, title, accent, children }) {
  return (
    <div className={`pipeline-step step-${accent}`}>
      <div className="step-header">
        <span className="step-num">{num}</span>
        <span className="step-title">{title}</span>
      </div>
      <div className="step-body">{children}</div>
    </div>
  )
}

function Chip({ label, value }) {
  return (
    <div className="chip">
      <span className="chip-label">{label}</span>
      <span className="chip-value">{value}</span>
    </div>
  )
}
