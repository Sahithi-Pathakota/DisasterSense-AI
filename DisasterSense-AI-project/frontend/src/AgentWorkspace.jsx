import React, { useState } from "react";

const API = "http://127.0.0.1:8000/api";

async function post(path, payload) {
  const response = await fetch(API + path, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const body = await response.json();
  if (!response.ok) throw new Error(typeof body.detail === "string" ? body.detail : "Request failed.");
  return body;
}

export default function AgentWorkspace() {
  const [report, setReport] = useState("Flooding near Visakhapatnam. Families need rescue.");
  const [results, setResults] = useState(null);
  const [image, setImage] = useState("");
  const [vision, setVision] = useState(null);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");

  async function analyze(event) {
    event.preventDefault();
    setBusy("report"); setError(""); setResults(null);
    try {
      const nlp = await post("/nlp/analyze", { report });
      const geo = await post("/geo/locate", { report });
      const rag = await post("/rag/guidance", { query: report, hazard: nlp.disaster_type });
      setResults({ nlp, geo, rag });
    } catch (err) { setError(err.message || "Start the backend first."); }
    finally { setBusy(""); }
  }

  function readImage(event) {
    const file = event.target.files?.[0];
    setImage(""); setVision(null); setError("");
    if (!file) return;
    if (file.size > 3 * 1024 * 1024 || !["image/jpeg", "image/png", "image/webp", "image/gif"].includes(file.type)) {
      setError("Choose a JPG, PNG, WebP or GIF up to 3 MB."); return;
    }
    const reader = new FileReader();
    reader.onload = () => setImage(String(reader.result));
    reader.onerror = () => setError("Could not read the image.");
    reader.readAsDataURL(file);
  }

  async function analyzeVision() {
    setBusy("vision"); setError(""); setVision(null);
    try { setVision(await post("/vision/analyze", { data_url: image })); }
    catch (err) { setError(err.message || "Vision service unavailable."); }
    finally { setBusy(""); }
  }

  return <section className="panel nlp-panel agent-workspace">
    <p className="eyebrow">AGENT WORKSPACE</p><h3>Report analysis and guidance</h3>
    <p className="muted">Run NLP, city lookup and source retrieval together. Results require human review.</p>
    <form onSubmit={analyze}>
      <label>Emergency report<textarea value={report} onChange={e => setReport(e.target.value)} minLength={5} maxLength={2000} required rows={3} /></label>
      <button className="submit" disabled={!!busy}> {busy === "report" ? "Analyzing…" : "Run report agents"} </button>
    </form>
    {results && <div className="analysis-result" aria-live="polite">
      <h4>NLP Agent</h4><p>{results.nlp.disaster_type} · {results.nlp.urgency} urgency · {results.nlp.reason}</p>
      <h4>Geo Agent</h4>
      {results.geo.locations.length ? results.geo.locations.map(p => <p key={p.name}>
        {p.name}, {p.state} · {p.latitude}, {p.longitude} · {p.precision} ·
        {" "}<a href={`https://www.openstreetmap.org/?mlat=${p.latitude}&mlon=${p.longitude}#map=10/${p.latitude}/${p.longitude}`} target="_blank" rel="noreferrer">Open map</a>
      </p>) : <p>No supported city found. Enter a city from the documented list.</p>}
      <h4>RAG guidance</h4><p>{results.rag.answer}</p>
      {results.rag.sources.map(s => <p key={s.citation}><a href={s.url} target="_blank" rel="noreferrer">[{s.citation}] {s.title}</a></p>)}
      <small>{results.rag.method}</small>
    </div>}
    <hr /><h4>Vision Agent</h4>
    <p className="muted">Optional CLIP image comparison. Install the vision requirements first. The first run downloads model files.</p>
    <label>Disaster image<input type="file" accept="image/jpeg,image/png,image/webp,image/gif" onChange={readImage} /></label>
    {image && <img className="upload-preview" src={image} alt="Selected image" />}
    <button type="button" className="submit" disabled={!image || !!busy} onClick={analyzeVision}>{busy === "vision" ? "Analyzing…" : "Analyze image"}</button>
    {vision && <div className="analysis-result" aria-live="polite"><strong>{vision.model}</strong>
      {vision.predictions.map(p => <p key={p.label}>{p.label} · {p.score}</p>)}
      <small>{vision.note}</small></div>}
    {error && <div className="notice" role="alert">{error}</div>}
  </section>;
}
