import AgentWorkspace from "./AgentWorkspace";
import React, { useEffect, useMemo, useRef, useState } from "react";

const API = "http://127.0.0.1:8000/api";
const API_ORIGIN = "http://127.0.0.1:8000";
const demoReports = [
  { id: "demo-flood-001", title: "Sample: rising river near a market", hazard_type: "Flood", severity: "High", location: "Hyderabad, Telangana", description: "Fictional demonstration scenario set in Hyderabad. This does not describe a current event.", source_name: "Fictional sample", latitude: 17.385, longitude: 78.4867, created_at: new Date().toISOString() },
  { id: "demo-storm-002", title: "Sample: strong winds on the coast", hazard_type: "Cyclone", severity: "Medium", location: "Visakhapatnam, Andhra Pradesh", description: "Fictional demonstration scenario set in Visakhapatnam. This does not describe a current event.", source_name: "Fictional sample", latitude: 17.6868, longitude: 83.2185, created_at: new Date(Date.now() - 3600000).toISOString() },
];
const storedReports = () => {
  try {
    const saved = JSON.parse(localStorage.getItem("disastersense.reports") || "null");
    if (!saved) return null;
    return saved.map((report) => demoReports.find((sample) => sample.id === report.id) ? { ...report, ...demoReports.find((sample) => sample.id === report.id), image: report.image || "" } : report);
  }
  catch { return null; }
};
const emptyForm = {
  title: "",
  hazard_type: "Flood",
  severity: "Medium",
  location: "",
  description: "",
  source_name: "User submitted",
  latitude: "",
  longitude: "",
  image: "",
  image_url: "",
};

function responseSuggestion(severity) {
  if (severity === "Critical") return "Urgently verify the report and location with local emergency services; escalate through the established response channel.";
  if (severity === "High") return "Contact the local response team promptly and confirm whether anyone needs rescue or medical help.";
  if (severity === "Medium") return "Verify the details, monitor updates, and check whether the situation is worsening.";
  return "Record the report and monitor for changes; escalate if new evidence indicates rising danger.";
}

function App() {
  const [incidents, setIncidents] = useState([]);
  const [form, setForm] = useState(emptyForm);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const [demoMode, setDemoMode] = useState(false);
  const [weatherAssessment, setWeatherAssessment] = useState(null);
  const [weatherAssessmentState, setWeatherAssessmentState] = useState("loading");
  const [weatherCoordinates, setWeatherCoordinates] = useState({ latitude: "17.6868", longitude: "83.2185" });
  const [cyclone, setCyclone] = useState(null);
  const [cycloneState, setCycloneState] = useState("loading");
  const [filter, setFilter] = useState("All");
  const [selectedMapIncidentId, setSelectedMapIncidentId] = useState("");
  const [analysisText, setAnalysisText] = useState("Heavy rainfall has caused flooding near the main road in Hyderabad. Several families need rescue.");
  const [analysis, setAnalysis] = useState(null);
  const [analysisError, setAnalysisError] = useState("");
  const [analyzing, setAnalyzing] = useState(false);
  const weatherRequestId = useRef(0);
  const mappedIncidents = useMemo(() => incidents.filter((item) => item.latitude != null && item.longitude != null), [incidents]);
  const mappedIncident = mappedIncidents.find((item) => item.id === selectedMapIncidentId) || mappedIncidents[0];
  const urgentCount = incidents.filter((item) => ["High", "Critical"].includes(item.severity)).length;
  const hazardCount = new Set(incidents.map((item) => item.hazard_type)).size;
  const severityCounts = Object.fromEntries(["Critical", "High", "Medium", "Low"].map((severity) => [severity, incidents.filter((item) => item.severity === severity).length]));
  const visibleIncidents = filter === "All" ? incidents : incidents.filter((item) => item.severity === filter);
  const weatherAtVizagFocus = Math.abs(Number(weatherCoordinates.latitude) - 17.6868) < 0.001 && Math.abs(Number(weatherCoordinates.longitude) - 83.2185) < 0.001;

  async function loadWeatherAssessment(latitude, longitude) {
    const requestId = ++weatherRequestId.current;
    setWeatherAssessmentState("loading");
    try {
      const query = new URLSearchParams({ latitude, longitude });
      const response = await fetch(`${API}/weather/assessment?${query}`);
      if (!response.ok) throw new Error("Weather source unavailable");
      const assessment = await response.json();
      if (requestId !== weatherRequestId.current) return;
      setWeatherAssessment(assessment);
      setWeatherAssessmentState("live");
    } catch {
      if (requestId !== weatherRequestId.current) return;
      setWeatherAssessment(null);
      setWeatherAssessmentState("error");
    }
  }

  async function loadSampleWeather() {
    const requestId = ++weatherRequestId.current;
    setWeatherAssessmentState("loading");
    try {
      const response = await fetch(`${API}/weather/sample`);
      if (!response.ok) throw new Error("Sample unavailable");
      if (requestId !== weatherRequestId.current) return;
      setWeatherAssessment(await response.json());
      setWeatherAssessmentState("sample");
    } catch {
      if (requestId !== weatherRequestId.current) return;
      setWeatherAssessmentState("error");
    }
  }

  function checkWeather(event) {
    event.preventDefault();
    loadWeatherAssessment(Number(weatherCoordinates.latitude), Number(weatherCoordinates.longitude));
  }

  async function loadIncidents() {
    setError("");
    try {
      const response = await fetch(`${API}/incidents`);
      if (!response.ok) throw new Error("Could not load incidents.");
      setIncidents((await response.json()).map((item) => ({
        ...item,
        image: item.image || (item.image_url ? (item.image_url.startsWith("http") ? item.image_url : `${API_ORIGIN}${item.image_url}`) : ""),
      })));
    } catch {
      setDemoMode(true);
      setIncidents(storedReports() || demoReports);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadIncidents();
  }, []);

  useEffect(() => {
    loadWeatherAssessment(17.6868, 83.2185);
  }, []);

  async function loadCycloneAdvisory() {
    setCycloneState("loading");
    try {
      const response = await fetch(`${API}/cyclone/latest`);
      if (!response.ok) throw new Error("Official bulletin unavailable");
      setCyclone(await response.json());
      setCycloneState("ready");
    } catch {
      setCycloneState("error");
    }
  }

  useEffect(() => { loadCycloneAdvisory(); }, []);

  function updateForm(event) {
    setForm({ ...form, [event.target.name]: event.target.value });
  }

  function updateImage(event) {
    const file = event.target.files?.[0];
    if (!file) return;
    if (!["image/jpeg", "image/png", "image/webp", "image/gif"].includes(file.type)) { setError("Choose a JPG, PNG, WebP, or GIF image."); return; }
    if (file.size > 3 * 1024 * 1024) { setError("Choose an image smaller than 3 MB."); return; }
    const reader = new FileReader();
    reader.onload = () => setForm((current) => ({ ...current, image: String(reader.result) }));
    reader.readAsDataURL(file);
  }

  async function analyzeReport(event) {
    event.preventDefault();
    setAnalyzing(true);
    setAnalysisError("");
    setAnalysis(null);
    try {
      const response = await fetch(`${API}/nlp/analyze`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ report: analysisText }),
      });
      if (!response.ok) {
        const body = await response.json().catch(() => ({}));
        throw new Error(body.detail?.[0]?.msg || "The NLP service could not analyze this report.");
      }
      setAnalysis(await response.json());
    } catch {
      setAnalysisError("Start the Python API to run the rule-based NLP analysis. See README.md for the backend steps.");
    } finally {
      setAnalyzing(false);
    }
  }

  async function submitIncident(event) {
    event.preventDefault();
    setSaving(true);
    setError("");
    try {
      let imageUrl = "";
      if (form.image) {
        const imageResponse = await fetch(`${API}/images`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ data_url: form.image }),
        });
        if (!imageResponse.ok) {
          const body = await imageResponse.json().catch(() => ({}));
          throw new Error(body.detail || "Could not save the attached image.");
        }
        imageUrl = (await imageResponse.json()).image_url;
      }
      const response = await fetch(`${API}/incidents`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ...Object.fromEntries(Object.entries(form).filter(([key]) => !["image", "image_url"].includes(key))),
          latitude: form.latitude === "" ? null : Number(form.latitude),
          longitude: form.longitude === "" ? null : Number(form.longitude),
          image_url: imageUrl || null,
        }),
      });
      if (!response.ok) {
        const body = await response.json();
        throw new Error(body.detail?.[0]?.msg || "Please check the incident details.");
      }
      setForm(emptyForm);
      setDemoMode(false);
      await loadIncidents();
    } catch (err) {
      if (!(err instanceof TypeError)) {
        setError(err.message || "The report could not be saved.");
        return;
      }
      const report = {
        ...form,
        id: `local-${Date.now()}`,
        latitude: form.latitude === "" ? null : Number(form.latitude),
        longitude: form.longitude === "" ? null : Number(form.longitude),
        created_at: new Date().toISOString(),
      };
      const next = [report, ...(storedReports() || demoReports)];
      localStorage.setItem("disastersense.reports", JSON.stringify(next));
      setIncidents(next);
      setDemoMode(true);
      setForm(emptyForm);
      setError(err.message ? `Saved in this browser demo. ${err.message}` : "Saved in this browser demo.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <main className="shell">
      <header className="topbar">
        <div className="brand-mark" aria-hidden="true">DS</div>
        <div>
          <p className="eyebrow">DISASTER INTELLIGENCE</p>
          <h1>Major Project - DisasterAI</h1>
        </div>
        <div className="live-status"><i /> {demoMode ? "Browser demo" : "Monitoring workspace"}</div>
      </header>

      <section className="intro">
        <div>
          <p className="eyebrow">SITUATION OVERVIEW</p>
          <h2>Incident monitoring</h2>
          <p className="muted">Review reports alongside location and local weather context.</p>
        </div>
      </section>

      <section className="stats-grid" aria-label="Situation summary">
        <div className="stat-card"><span>Reports tracked</span><strong>{incidents.length}</strong><small>Community and agency submissions</small></div>
        <div className="stat-card urgent"><span>High priority</span><strong>{urgentCount}</strong><small>High or critical reports to review</small></div>
        <div className="stat-card"><span>Hazard types</span><strong>{hazardCount}</strong><small>Types represented in this report set</small></div>
        <div className="stat-card weather-stat"><span>{weatherAtVizagFocus ? "Weather at Visakhapatnam" : "Weather at selected coordinates"}</span><strong>{weatherAssessment ? `${weatherAssessment.temperature_c}°C` : weatherAssessmentState === "loading" ? "…" : "—"}</strong><small>{weatherAssessment ? `Now: rain ${weatherAssessment.current_rain_mm} mm · wind ${weatherAssessment.wind_speed_kmh} km/h` : "Enter coordinates or use sample data"}</small><small>{weatherAssessment ? `24h forecast: ${weatherAssessment.rainfall_mm_24h} mm · ${weatherAssessment.risk_category} prototype risk (${weatherAssessment.rainfall_class} rain)` : "Weather lookup unavailable"}</small></div>
      </section>

      <section className="severity-strip" aria-label="Report counts by severity">
        {["Critical", "High", "Medium", "Low"].map((severity) => <div key={severity}><span className={`badge ${severity.toLowerCase()}`}>{severity}</span><strong>{severityCounts[severity]}</strong></div>)}
      </section>

      {urgentCount > 0 && <section className="priority-note"><span className="priority-icon">!</span><div><strong>Review high-priority reports first</strong><p>{urgentCount} high or critical report{urgentCount === 1 ? "" : "s"} in the current list. Confirm details with the reporting source and local response authority.</p></div><span className="rule-label">RULE-BASED PROMPT</span></section>}

      {error && <div className="notice" role="alert">{error}</div>}

      <div className="content-grid">
        <AgentWorkspace />
        <section className="panel cyclone-panel">
          <div className="panel-heading"><div><p className="eyebrow">OFFICIAL CYCLONE FORECAST</p><h3>{cyclone?.storm_name ? `Cyclone ${cyclone.storm_name}` : "Latest IMD advisory"}</h3></div><button className="refresh" onClick={loadCycloneAdvisory} type="button" disabled={cycloneState === "loading"}>{cycloneState === "loading" ? "Refreshing…" : "Refresh bulletin"}</button></div>
          {cycloneState === "loading" && <p className="muted">Loading the current advisory from IMD…</p>}
          {cycloneState === "error" && <div className="notice">The live IMD bulletin could not be loaded. Check your connection or open the <a href="https://mausam.imd.gov.in/responsive/cycloneinformation.php" target="_blank" rel="noreferrer">official cyclone information page</a>.</div>}
          {cycloneState === "ready" && <>
            <div className="cyclone-alert"><strong>{cyclone.status}</strong><span>Advisory {cyclone.advisory_number || "latest"} · issued {cyclone.issued_at_utc}</span></div>
            <p className="cyclone-summary">{cyclone.forecast_summary}</p>
            {cyclone.forecast_track?.length > 0 && <div className="track-table-wrap"><table className="track-table"><thead><tr><th>Forecast time (IST)</th><th>Position</th><th>Wind / gust</th><th>Category</th></tr></thead><tbody>{cyclone.forecast_track.slice(0, 6).map((point) => <tr key={point.valid_ist}><td>{point.valid_ist}</td><td>{point.latitude}°N, {point.longitude}°E</td><td>{point.wind_kmph} / {point.gust_kmph} km/h</td><td>{point.category}</td></tr>)}</tbody></table></div>}
            <p className="cyclone-source">Source: {cyclone.source_name}. <a href={cyclone.source_url} target="_blank" rel="noreferrer">Open latest IMD advisory PDF</a> · <a href={cyclone.archive_url} target="_blank" rel="noreferrer">IMD bulletin archive</a></p>
          </>}
          <p className="result-disclaimer">This is the official agency forecast copied for awareness, not a DisasterSense prediction. Follow current IMD and local authority instructions.</p>
        </section>
        <section className="panel nlp-panel">
          <div className="panel-heading"><div><p className="eyebrow">MODULE 1 · PYTHON BASELINE</p><h3>NLP emergency report analyzer</h3></div><span className="rule-label">KEYWORD RULES</span></div>
          <p className="muted nlp-intro">Extract a hazard, location, and urgency from a written report. Results are a prototype for human review.</p>
          <form onSubmit={analyzeReport}>
            <label>Emergency report<textarea value={analysisText} onChange={(event) => setAnalysisText(event.target.value)} required minLength="5" maxLength="2000" rows="4" placeholder="Describe the emergency and where it happened." /></label>
            <button className="submit" disabled={analyzing}>{analyzing ? "Analyzing…" : "Analyze report"}</button>
          </form>
          {analysisError && <div className="notice" role="alert">{analysisError}</div>}
          {analysis && <div className="analysis-result" aria-live="polite">
            <div className="result-header"><strong>Prototype result</strong><span>{analysis.method}</span></div>
            <dl><div><dt>Disaster type</dt><dd>{analysis.disaster_type}</dd></div><div><dt>Location</dt><dd>{analysis.location}</dd></div><div><dt>Urgency</dt><dd><span className={`badge ${analysis.urgency.toLowerCase()}`}>{analysis.urgency}</span></dd></div><div><dt>Reason</dt><dd>{analysis.reason}</dd></div></dl>
            {analysis.matched_keywords.length > 0 && <p className="matched-keywords"><b>Matched words:</b> {analysis.matched_keywords.join(", ")}</p>}
            <p className="result-disclaimer">Rule-based baseline only. It can miss context or misunderstand a report; verify with a responder.</p>
          </div>}
        </section>
        <section className="panel weather-agent-panel">
          <div className="panel-heading"><div><p className="eyebrow">MODULE 2 · WEATHER AGENT</p><h3>Rainfall and local weather</h3></div><span className={`weather-source-badge ${weatherAssessmentState === "sample" ? "sample" : "live"}`}>{weatherAssessmentState === "sample" ? "SAMPLE DATA" : weatherAssessmentState === "live" ? "LIVE FORECAST" : weatherAssessmentState === "loading" ? "LOADING" : "UNAVAILABLE"}</span></div>
          <p className="muted">Default focus: Visakhapatnam, Andhra Pradesh, near the coast named in the IMD Arnab forecast. Enter other coordinates to inspect another location.</p>
          <form className="weather-coordinate-form" onSubmit={checkWeather}>
            <label>Latitude<input type="number" min="-90" max="90" step="any" required value={weatherCoordinates.latitude} onChange={(event) => setWeatherCoordinates({ ...weatherCoordinates, latitude: event.target.value })} /></label>
            <label>Longitude<input type="number" min="-180" max="180" step="any" required value={weatherCoordinates.longitude} onChange={(event) => setWeatherCoordinates({ ...weatherCoordinates, longitude: event.target.value })} /></label>
            <button className="submit" type="submit" disabled={weatherAssessmentState === "loading"}>Get live weather</button>
            <button className="refresh" type="button" onClick={loadSampleWeather}>Use sample data</button>
          </form>
          {weatherAssessmentState === "loading" && <p className="weather-message">Loading weather for these coordinates…</p>}
          {weatherAssessmentState === "error" && <p className="weather-message" role="alert">Weather service is unavailable. Try again or use the built-in sample data.</p>}
          {weatherAssessment && <>
            <div className="weather-readings">
              <div><span>Temperature</span><strong>{weatherAssessment.temperature_c ?? "—"}°C</strong></div>
              <div><span>Humidity</span><strong>{weatherAssessment.humidity_percent ?? "—"}%</strong></div>
              <div><span>Current rain</span><strong>{weatherAssessment.current_rain_mm ?? "—"} mm</strong></div>
              <div><span>Wind</span><strong>{weatherAssessment.wind_speed_kmh ?? "—"} km/h</strong></div>
            </div>
            <div className="rainfall-result"><div><span>Next 24 hours rainfall</span><strong>{weatherAssessment.rainfall_mm_24h} mm</strong></div><div><span>Rainfall band</span><strong>{weatherAssessment.rainfall_class}</strong></div><div><span>Prototype weather risk</span><strong className={`risk-${weatherAssessment.risk_category.toLowerCase()}`}>{weatherAssessment.risk_category}</strong></div></div>
            <p className="weather-source-note">Location: {weatherAtVizagFocus ? "Visakhapatnam, Andhra Pradesh (cyclone-area context)" : "Custom coordinates"}. Source: {weatherAssessment.source}{weatherAssessment.source_url ? <> · <a href={weatherAssessment.source_url} target="_blank" rel="noreferrer">API details</a></> : null}. Coordinates: {weatherAssessment.latitude}, {weatherAssessment.longitude}.</p>
          </>}
          <p className="result-disclaimer">This is Open-Meteo local weather context at the selected coordinates, not cyclone rainfall or impact prediction. Prototype thresholds: Low &lt;64.5 mm, Moderate 64.5–115.5 mm, High ≥115.6 mm of forecast rain over 24 hours. Rainfall alone cannot determine flood danger; this is not an official warning.</p>
        </section>
        <section className="panel map-panel">
          <div className="panel-heading"><div><p className="eyebrow">GEOGRAPHICAL CONTEXT</p><h3>Incident map</h3></div>{mappedIncidents.length > 0 && <select className="map-location-select" aria-label="Select report location" value={mappedIncident.id} onChange={(event) => setSelectedMapIncidentId(event.target.value)}>{mappedIncidents.map((incident) => <option key={incident.id} value={incident.id}>{incident.location}</option>)}</select>}</div>
          {mappedIncident ? <iframe title="OpenStreetMap incident location" className="map-frame" loading="lazy" src={`https://www.openstreetmap.org/export/embed.html?bbox=${Number(mappedIncident.longitude)-0.12}%2C${Number(mappedIncident.latitude)-0.08}%2C${Number(mappedIncident.longitude)+0.12}%2C${Number(mappedIncident.latitude)+0.08}&layer=mapnik&marker=${mappedIncident.latitude}%2C${mappedIncident.longitude}`} /> : <div className="map-empty">Add latitude and longitude to a report to show its map location.</div>}
          <p className="map-caption">Map data © <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">OpenStreetMap contributors</a>. Weather from <a href="https://open-meteo.com/" target="_blank" rel="noreferrer">Open-Meteo</a>.</p>
        </section>
        <section className="panel dataset-panel">
          <p className="eyebrow">HISTORICAL DATA · PROVENANCE</p><h3>NOAA NCEI IBTrACS v04r01 · North Indian basin</h3>
          <p className="muted">The project includes the official North Indian Ocean cyclone-track CSV for exploring historical storms. It is for historical context, not a live forecast or a model that predicts Arnab.</p>
          <p className="dataset-links"><a href="https://www.ncei.noaa.gov/products/international-best-track-archive" target="_blank" rel="noreferrer">NOAA NCEI dataset page</a> · <a href="https://doi.org/10.25921/82ty-9e16" target="_blank" rel="noreferrer">Dataset DOI</a> · File: <code>datasets/ibtracs.NI.list.v04r01.csv</code></p>
        </section>
        <section className="panel reports">
          <div className="panel-heading">
            <div><p className="eyebrow">INCOMING INFORMATION</p><h3>Recent reports</h3></div>
            <div className="report-actions"><select aria-label="Filter by severity" value={filter} onChange={(event) => setFilter(event.target.value)}><option>All</option><option>Critical</option><option>High</option><option>Medium</option><option>Low</option></select><button className="refresh" onClick={loadIncidents} type="button">Refresh</button></div>
          </div>
          {loading ? <p className="muted">Loading reports…</p> : visibleIncidents.length === 0 ? (
            <p className="muted">No reports yet. Add the first one using the form.</p>
          ) : (
            <div className="incident-list">
              {visibleIncidents.map((incident) => (
                <article className="incident" key={incident.id}>
                  <div className="incident-top">
                    <span className={`badge ${incident.severity.toLowerCase()}`}>{incident.severity}</span>
                    <span className="hazard">{incident.hazard_type}</span>
                  </div>
                  <h4>{incident.title}</h4>
                  <p className="location">⌖ {incident.location}</p>
                  <p className="description">{incident.description}</p>
                  {incident.image && <img className="report-image" src={incident.image} alt={`Evidence uploaded for ${incident.title}`} />}
                  <div className="response-suggestion"><strong>Suggested review step</strong><p>{responseSuggestion(incident.severity)}</p></div>
                  <p className="source">Source: {incident.source_name}{incident.latitude != null && incident.longitude != null ? ` · ${incident.latitude.toFixed(4)}, ${incident.longitude.toFixed(4)}` : ""}</p>
                  <time>{new Date(incident.created_at).toLocaleString()}</time>
                </article>
              ))}
            </div>
          )}
        </section>

        <section className="panel form-panel">
          <p className="eyebrow">MANUAL INTAKE {demoMode && "· BROWSER DEMO"}</p>
          <h3>Add a report</h3>
          <p className="muted form-help">{demoMode ? "Demo mode: reports are saved in this browser on this computer." : "Submit a report for review by your response team."}</p>
          <form onSubmit={submitIncident}>
            <label>Report title<input name="title" value={form.title} onChange={updateForm} required minLength="3" maxLength="120" placeholder="e.g. Water entering homes" /></label>
            <div className="form-row">
              <label>Hazard<select name="hazard_type" value={form.hazard_type} onChange={updateForm}><option>Flood</option><option>Cyclone</option><option>Earthquake</option><option>Wildfire</option><option>Landslide</option><option>Other</option></select></label>
              <label>Severity<select name="severity" value={form.severity} onChange={updateForm}><option>Low</option><option>Medium</option><option>High</option><option>Critical</option></select></label>
            </div>
            <label>Location<input name="location" value={form.location} onChange={updateForm} required minLength="2" maxLength="120" placeholder="Town, district, or landmark" /></label>
            <label>Report source<input name="source_name" value={form.source_name} onChange={updateForm} required minLength="2" maxLength="120" placeholder="Person, agency, or dataset" /></label>
            <div className="form-row">
              <label>Latitude (optional)<input name="latitude" type="number" step="any" min="-90" max="90" value={form.latitude} onChange={updateForm} placeholder="17.3850" /></label>
              <label>Longitude (optional)<input name="longitude" type="number" step="any" min="-180" max="180" value={form.longitude} onChange={updateForm} placeholder="78.4867" /></label>
            </div>
            <label>What happened?<textarea name="description" value={form.description} onChange={updateForm} required minLength="5" maxLength="1000" rows="4" placeholder="Describe the report and its source, if known." /></label>
            <label>Attach disaster image (optional)<input type="file" accept="image/jpeg,image/png,image/webp,image/gif" onChange={updateImage} /><small className="field-note">JPG, PNG, WebP, or GIF up to 3 MB. Evidence is saved with the report; the system does not automatically interpret images yet.</small></label>
            {form.image && <img className="upload-preview" src={form.image} alt="Selected evidence preview" />}
            <button className="submit" disabled={saving}>{saving ? "Saving…" : "Add report"}</button>
          </form>
        </section>
      </div>
      <footer>Demo reports are fictional. Weather is forecast context, not an official warning. Verify emergencies with local authorities. {demoMode && "Browser demo data stays on this computer."}</footer>
    </main>
  );
}

export default App;
