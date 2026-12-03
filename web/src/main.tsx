import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { colors, Helix } from "./Helix";
import "./style.css";

type Entry = { id: string; name: string; size: number; length: number };
type Stage = "encoded" | "complement" | "reverse" | "stored";
type SequenceWindow = { start: number; length: number; sequence: string; changes: number[]; shuffleSources: number[] };
type Run = { id: string; positions: number[] };
type Result = { status: string; disagreements: number; unresolved: number };
type Inspection = { before: string; after: string; byte: number; copy: number; pair: number; copies: number[]; vote: number | null };
const demo = "ACGTTAGCACGTGTTAGCACGTACGGTCATGCTAGCCTAGGCATAGCA";
const emptyChanges: number[] = [];
const stages: [Stage, string][] = [["encoded", "Encode"], ["complement", "Complement"], ["reverse", "Reverse"], ["stored", "Keyed shuffle"]];

async function api<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch("/api" + path, options);
  if (!response.ok) {
    const value = await response.json().catch(() => ({}));
    throw new Error(typeof value.detail === "string" ? value.detail : "The request could not be completed.");
  }
  return response.json();
}

function App() {
  const [vault, setVault] = useState<Entry[]>([]);
  const [entry, setEntry] = useState<Entry | null>(null);
  const [stage, setStage] = useState<Stage>("stored");
  const [start, setStart] = useState(0);
  const [window, setWindow] = useState<SequenceWindow | null>(null);
  const [motion, setMotion] = useState(true);
  const [zoom, setZoom] = useState(1);
  const [shuffleReplay, setShuffleReplay] = useState(0);
  const [run, setRun] = useState<Run | null>(null);
  const [mode, setMode] = useState("single");
  const [seed, setSeed] = useState(42);
  const [count, setCount] = useState(1);
  const [selected, setSelected] = useState<number | null>(null);
  const [inspection, setInspection] = useState<Inspection | null>(null);
  const [result, setResult] = useState<Result | null>(null);
  const [bits, setBits] = useState("");
  const [comparison, setComparison] = useState<{ sample: string; first: string; second: string } | null>(null);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const base = entry ? "/entries/" + entry.id : "";
  const runPath = run && base ? base + "/runs/" + run.id : "";
  const verified = result?.status === "verified";

  async function act(label: string, operation: () => Promise<void>) {
    setBusy(label);
    setError("");
    try { await operation(); }
    catch (failure) { setError(failure instanceof Error ? failure.message : "Operation failed"); }
    finally { setBusy(""); }
  }

  useEffect(() => { api<Entry[]>("/entries").then(setVault).catch(error => setError(error.message)); }, []);
  useEffect(() => {
    if (!base) return;
    const controller = new AbortController();
    setWindow(null);
    api<SequenceWindow>(`${base}/window?start=${start}&stage=${stage}${run ? "&run=" + run.id : ""}`, { signal: controller.signal })
      .then(setWindow).catch(error => { if (!controller.signal.aborted) setError(error.message); });
    return () => controller.abort();
  }, [base, start, stage, run]);

  useEffect(() => {
    setInspection(null);
    if (!runPath || selected === null || !run?.positions.includes(selected)) return;
    const controller = new AbortController();
    api<Inspection>(runPath + "/inspect/" + selected, { signal: controller.signal })
      .then(setInspection).catch(error => { if (!controller.signal.aborted) setError(error.message); });
    return () => controller.abort();
  }, [run, runPath, selected]);

  function open(next: Entry, nextStage: Stage = "stored") {
    setEntry(next);
    setStage(nextStage);
    setStart(0);
    setRun(null);
    setResult(null);
    setSelected(null);
    setBits("");
  }

  function upload(file: File) {
    void act("Encrypting file…", async () => {
      await api("/setup", { method: "POST" });
      const body = new FormData();
      body.append("file", file);
      const stored = await api<Entry>("/entries", { method: "POST", body });
      open(stored, "encoded");
      setVault(previous => [stored, ...previous]);
    });
  }

  function simulate() {
    void act("Applying substitutions…", async () => {
      setResult(null);
      const next = await api<Run>(base + "/runs", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ mode, seed, count }),
      });
      setRun(next);
      setStage("stored");
      const first = next.positions[0] ?? 0;
      setSelected(next.positions[0] ?? null);
      setStart(Math.floor(first / 48) * 48);
    });
  }

  const sequence = entry ? window?.sequence ?? "" : demo;
  const changes = window?.changes ?? emptyChanges;
  const shuffleSources = stage === "stored" && !run ? window?.shuffleSources ?? emptyChanges : emptyChanges;
  const selectedGroup = selected === null ? null : shuffleSources[Math.floor(selected / 3) - Math.floor(start / 3)];
  return <main>
    <header><div className="wordmark">DNA <span>RECOVERY LAB</span></div>
      <label className="upload">Open file<input type="file" accept=".txt,.pdf,.png,.jpg,.jpeg" disabled={!!busy}
        onChange={event => { const file = event.target.files?.[0]; if (file) upload(file); event.target.value = ""; }} /></label>
    </header>
    <div className="workspace">
      <section className="visual">
        <div className="visual-top"><div><p className="overline">Sequence workspace</p>
        <h1>{entry?.name ?? "DNA file recovery"}</h1></div>
        <div className="view-controls"><button onClick={() => setMotion(!motion)}>{motion ? "Pause motion" : "Resume motion"}</button>
        <button aria-pressed={zoom > 1} onClick={() => setZoom(zoom > 1 ? 1 : 1.4)}>Zoom</button></div></div>
        <nav aria-label="Sequence stages">{stages.map(([value, title]) =>
          <button key={value} disabled={!entry || !!busy} aria-pressed={stage === value}
            onClick={() => { setStage(value); setSelected(null); }}>{title}</button>)}</nav>
        {shuffleSources.length > 0 && <button onClick={() => setShuffleReplay(value => value + 1)}>Replay shuffle</button>}
        <Helix sequence={sequence} changes={changes} fixed={verified} start={start} selected={selected}
          onSelect={setSelected} paused={!motion} zoom={zoom} shuffleSources={shuffleSources} replay={shuffleReplay} />
        {selectedGroup !== undefined && selectedGroup !== null && selected !== null &&
          <p className="group-position">Group {selectedGroup + 1} moved to position {Math.floor(selected / 3) + 1}</p>}
        <div className="sequence" aria-label="Base positions">{[...sequence].map((base, index) =>
          <button key={start + index} className={changes.includes(start + index) ? (verified ? "fixed" : "changed") : ""}
            style={{ color: colors[base] }} aria-label={`Base ${start + index + 1}, ${base}${changes.includes(start + index) ? ", substituted" : ""}`}
            aria-pressed={selected === start + index} onClick={() => setSelected(start + index)}>{base}</button>)}</div>
        <footer><span>{entry ? `${start + 1}–${start + sequence.length} / ${entry.length.toLocaleString()} bases` : "Example sequence"}</span>
          <div><button disabled={start === 0} onClick={() => setStart(Math.max(0, start - 48))}>Previous</button>
          <button disabled={!entry || start + 48 >= entry.length} onClick={() => setStart(start + 48)}>Next</button></div></footer>
      </section>
      <aside>
        <section><h2>Vault</h2>
          {vault.length ? <select aria-label="Vault file" value={entry?.id ?? ""} disabled={!!busy} onChange={event => {
            const found = vault.find(file => file.id === event.target.value); if (found) open(found);
          }}><option value="" disabled>Select a file</option>{vault.map(file => <option key={file.id} value={file.id}>{file.name}</option>)}</select>
          : <p>Open a TXT, PDF, PNG or JPEG file up to 2 MiB.</p>}
          {entry && <p>{entry.size.toLocaleString()} bytes · {(entry.size * 3).toLocaleString()} bytes after triplication</p>}
          {entry && <button disabled={!!busy} onClick={() => void act("Reading preview…", async () => setBits((await api<{bits: string}>(base + "/preview")).bits))}>Show ciphertext</button>}
          {bits && <pre>{bits}</pre>}
        </section>
        <section><h2>Mutation experiment</h2>
          <label>Scenario<select value={mode} onChange={event => setMode(event.target.value)}>
            <option value="single">One damaged copy</option><option value="wrong">Wrong majority</option>
            <option value="split">No majority</option><option value="random">Seeded substitutions</option>
            <option value="clean">Clean sequence</option>
          </select></label>
          {mode === "random" && <div className="inputs"><label>Count<input type="number" min="0" max="10000" value={count} onChange={e => setCount(+e.target.value)} /></label>
            <label>Seed<input type="number" min="0" max="4294967295" value={seed} onChange={e => setSeed(+e.target.value)} /></label></div>}
          <button disabled={!entry || !!busy} onClick={simulate}>Run experiment</button>
          {run && <button disabled={!!busy} onClick={() => { setRun(null); setResult(null); setSelected(null); }}>Reset</button>}
          {!!run?.positions.length && <select aria-label="Inspect substitution" value={selected !== null && run.positions.includes(selected) ? selected : ""}
            onChange={e => { const i = Number(e.target.value); setStart(Math.floor(i / 48) * 48); setStage("stored"); setSelected(i); }}>
            <option value="" disabled>Select a substitution</option>
            {run.positions.map(i => <option value={i} key={i}>Base {i + 1}</option>)}</select>}
          {inspection && <div className="inspection"><p>Base {(selected ?? 0) + 1} · {inspection.before} → {inspection.after}</p>
            <p>Byte {inspection.byte + 1} · copy {inspection.copy + 1}</p>
            <strong>{inspection.copies.join(" · ")} → {inspection.vote ?? "No majority"}</strong></div>}
        </section>
        <section><h2>Recovery</h2>
          <button className="primary" disabled={!runPath || !!busy} onClick={() => void act("Verifying…", async () =>
            setResult(await api<Result>(runPath + "/recover", { method: "POST" })))}>Recover file</button>
          {result && <div className={verified ? "success" : "failure"} role="status">
            <strong>{verified ? "Integrity verified" : result.status === "unresolved" ? "Recovery stopped · no majority" : "Authentication failed"}</strong>
            <p>{result.disagreements} disagreements · {result.unresolved} unresolved</p></div>}
          {verified && <a className="download" href={"/api" + runPath + "/download"}>Download recovered file</a>}
        </section>
      </aside>
    </div>
    <div className="lower"><button disabled={!!busy} onClick={() => {
      if (comparison) setComparison(null);
      else void act("Comparing…", async () => setComparison(await api("/compare")));
    }}>{comparison ? "Close demo comparison" : "Compare demo keys"}</button>
    {comparison && <dl><dt>Input</dt><dd>{comparison.sample}</dd><dt>Key A</dt><dd>{comparison.first}</dd><dt>Key B</dt><dd>{comparison.second}</dd></dl>}</div>
    <div className="status" role="status">{busy || error}</div>
  </main>;
}

createRoot(document.getElementById("root")!).render(<App />);
