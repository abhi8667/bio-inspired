import { useEffect, useRef, useState, type CSSProperties } from "react";
import { api, saveFile, type Entry, type Inspection, type Result, type Run, type SequenceWindow } from "./api";
import { colors, Helix } from "./Helix";
import "./simulation.css";

const scenarios: Record<string, string> = {
  single: "One damaged copy", wrong: "Wrong majority", split: "No majority",
  random: "Seeded substitutions", clean: "Clean sequence",
};
const steps = ["Encrypt", "Triplicate", "Encode", "Pair", "Reverse", "Shuffle", "Store", "Mutate", "Decode", "Vote", "Verify"];
const pairs: Record<string, string> = { A: "00", C: "01", G: "10", T: "11" };
const none: number[] = [];

async function prepare(entry: Entry, mode: string, count: number, seed: number, signal: AbortSignal, progress: (text: string) => void) {
  const base = "/entries/" + entry.id;
  progress("Tracing the selected scenario…");
  const run = await api<Run>(base + "/runs", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ mode, count: mode === "random" ? count : 1, seed: mode === "random" ? seed : 42 }), signal,
  });
  const path = base + "/runs/" + run.id;
  const position = run.positions[0] ?? 0;
  const change = run.positions.length ? await api<Inspection>(path + "/inspect/" + position, { signal }) : null;
  const byte = change?.byte ?? 0;
  const source = byte * 12 + (change?.copy ?? 0) * 4 + (change?.pair ?? 0);
  const start = Math.max(0, Math.min(entry.length - 48, Math.floor(position / 3) * 3 - 21));
  const read = (stage: string, offset: number, edited = false) =>
    api<SequenceWindow>(base + "/window?stage=" + stage + "&start=" + offset + (edited ? "&run=" + run.id : ""), { signal });
  progress("Building the close-ups…");
  const encoded = await read("encoded", byte * 12);
  const bases = encoded.sequence.slice(0, 4);
  const bits = [...bases].map(base => pairs[base]).join("");
  const value = parseInt(bits, 2);
  const copies = change?.copies ?? [value, value, value];
  const stored = await read("stored", start);
  const altered = await read("stored", start, true);
  const paired = [...encoded.sequence].map(base => ({A:"T", T:"A", C:"G", G:"C"}[base])).join("");
  progress("Checking the reconstructed file…");
  const result = await api<Result>(path + "/recover", { method: "POST", signal });
  return { entry, path, run, position, change, byte, source, bases, bits, value, copies, stored, altered, paired, result };
}

type Story = Awaited<ReturnType<typeof prepare>>;

function Bases({ text, highlight = -1 }: { text: string; highlight?: number }) {
  return <span className="tiles">{[...text].map((base, i) =>
    <b key={i} className={i === highlight ? "marked" : ""} style={{background: colors[base]}}>{base}</b>
  )}</span>;
}

function Legend() {
  return <div className="legend" aria-label="Base colors">
    {Object.entries({A:"Adenine", C:"Cytosine", G:"Guanine", T:"Thymine"}).map(([base, name]) =>
      <span key={base}><Bases text={base}/>{name}</span>)}
  </div>;
}

function Shuffle({ story: s }: { story: Story }) {
  const target = Math.floor((s.position - s.stored.start) / 3);
  const first = Math.max(0, Math.min(target - 1, s.stored.shuffleSources.length - 3));
  const groups = s.stored.shuffleSources.slice(first, first + 3);
  const sorted = [...groups].sort((a,b) => a - b);
  return <div className="shuffle-demo">
    {groups.map((source, i) => <div key={source} className="triplet"
      style={{"--shift": (sorted.indexOf(source) - i) * 100 + "%"} as CSSProperties}>
      <small>From {source + 1}</small>
      <Bases text={s.stored.sequence.slice((first + i) * 3, (first + i + 1) * 3)}/>
      <strong>To {s.stored.start / 3 + first + i + 1}</strong>
    </div>)}
  </div>;
}

function binaryBases(value: number) {
  return value.toString(2).padStart(8, "0").match(/../g)!
    .map(bits => "ACGT"[parseInt(bits, 2)]).join("");
}

function Strand({ story: s, step, spinning, zoom }: {
  story: Story; step: number; spinning: boolean; zoom: number;
}) {
  const verified = step === 10 && s.result.status === "verified";
  const view = step >= 7 && !verified ? s.altered : s.stored;
  const offset = Math.max(0, Math.min(view.sequence.length - 15, s.position - view.start - 7));
  let sequence = view.sequence.slice(offset, offset + 15);
  let start = view.start + offset;
  let selected = s.position;
  let caption = "Stored sequence";
  if (step <= 4) {
    const paired = s.paired.slice(0, 12);
    sequence = s.bases.repeat(3);
    selected = s.source % 12;
    start = 0;
    caption = step < 2 ? "DNA preview of this encrypted byte" : "Encoded copies";
    if (step === 3) {
      sequence = paired;
      caption = "Complementary strand";
    }
    if (step === 4) {
      sequence = [...paired].reverse().join("");
      selected = sequence.length - 1 - selected;
      caption = "Reversed groups";
    }
  } else if (step === 8 || step === 9) {
    sequence = s.copies.map(binaryBases).join("");
    start = 0;
    selected = s.source % 12;
    caption = "Three decoded copies";
  } else if (step >= 7) {
    caption = verified ? "Verified sequence" : s.change ? "Sequence after substitution" : "Clean sequence";
  }
  const sources = step === 5 ? s.stored.shuffleSources.slice(Math.floor(start / 3) - Math.floor(s.stored.start / 3)) : none;
  return <div className="strand">
    <Helix vivid sequence={sequence} start={start} changes={none} selected={selected}
      fixed={verified} onSelect={() => {}} paused={!spinning} zoom={zoom}
      shuffleSources={sources} replay={step === 5 ? 1 : 0}/>
    <small>{caption} · Drag to rotate</small>
  </div>;
}

function Scene({ story: s, step, playing, spinning, zoom }: { story: Story; step: number; playing: boolean; spinning: boolean; zoom: number }) {
  const ok = s.result.status === "verified";
  const vote = s.change ? s.change.vote : s.value;
  const verdict = ok ? "Integrity verified" : s.result.unresolved ? "No majority" : "Authentication failed";
  const titles = ["Encrypt the file", "Make three copies", "Turn bits into bases", "Pair complementary bases",
    "Reverse the strand", "Shuffle groups of three", "Save the encrypted sequence",
    s.change ? "Inspect the substitution" : "Inspect the clean copy", "Decode each copy", "Take the majority vote", verdict];
  const selectedPair = s.change?.pair ?? 0;
  const byteLabel = "Ciphertext byte " + (s.byte + 1);
  const reverseOffset = Math.max(0, s.source % 12 - 7);
  const segment = s.paired.slice(reverseOffset, reverseOffset + 8);
  const focus = s.source % 12 - reverseOffset;
  const votes = s.copies.filter(copy => copy === vote).length;
  const binaryBases = (value: number) => value.toString(2).padStart(8, "0").match(/../g)!
    .map(bits => "ACGT"[parseInt(bits, 2)]).join("");
  const scenes = [
    <><p className="caption">AES-256-GCM · {s.entry.name}</p>
      <div className="bit-row">{[...s.bits].map((bit,i) => <b key={i} style={{animationDelay:i*100+"ms"}}>{bit}</b>)}</div>
      <p>{byteLabel} has the value <strong>{s.value}</strong>.</p></>,
    <><p className="caption">{byteLabel}</p>
      <div className="copy-row">{[1,2,3].map(i => <div key={i} style={{animationDelay:i*180+"ms"}}>
        <small>Copy {i}</small><strong>{s.value}</strong><code>{s.bits}</code></div>)}</div>
      <p>Two matching copies can recover a damaged third copy.</p></>,
    <><p className="caption">{byteLabel} · {s.bits}</p>
      <div className="mapping">{[...s.bases].map((base,i) => <div key={i} style={{animationDelay:i*220+"ms"}}>
        <code>{pairs[base]}</code><span>↓</span><Bases text={base}/></div>)}</div>
      <p>Each pair of bits maps to one colored base.</p></>,
    <><p className="caption">Encoded strand</p>
      <div className="ladder">{[...s.bases].map((base,i) => <div key={i}>
        <Bases text={base}/><i/><span style={{animationDelay:i*160+"ms"}}><Bases text={s.paired[i]}/></span>
      </div>)}</div><p>Complementary strand · A pairs with T, C pairs with G</p></>,
    <><p className="caption">Before reversal · read left to right</p>
      <Bases text={segment} highlight={focus}/>
      <div className="reverse-symbol">⇄</div>
      <div className="reversed"><Bases text={[...segment].reverse().join("")} highlight={7 - focus}/></div>
      <p>The same eight bases in reverse order</p></>,
    <><p className="caption">Three groups from the keyed shuffle</p><Shuffle story={s}/>
      <p>Each group keeps its three letters as it moves to its new position.</p></>,
    <><p className="caption">Vault · {s.entry.name}</p>
      <p>{s.entry.size.toLocaleString()} file bytes · {s.entry.length.toLocaleString()} stored bases</p></>,
    <><p className="caption">{s.change ? "Stored base " + (s.position + 1) : "No substitutions"}</p>
      {s.change ? <div className="swap"><span>Original <Bases text={s.change.before}/></span>→
        <span>Changed <Bases text={s.change.after} highlight={0}/></span></div> : <p>All three copies are intact.</p>}</>,
    <><p className="caption">{byteLabel} after undoing the shuffle, reversal and pairing</p>
      <div className="decode-table">{s.copies.map((copy,i) => <div key={i} style={{animationDelay:i*170+"ms"}}>
        <small>Copy {i+1}</small><Bases text={binaryBases(copy)} highlight={s.change?.copy === i ? selectedPair : -1}/>
        <code>{copy.toString(2).padStart(8,"0")}</code><strong>{copy}</strong></div>)}</div>
      <p>Four bases decode to one byte.</p></>,
    <><p className="caption">Compare the three copies of byte {s.byte + 1}</p>
      <div className="copy-row">{s.copies.map((copy,i) => <div key={i} className={copy === vote ? "winner" : "dissent"}>
        <small>Copy {i+1}</small><strong>{copy}</strong><span>{copy === vote ? "✓ Match" : vote === null ? "Distinct" : "Differs"}</span></div>)}</div>
      <p>{vote === null ? "All three values differ. Recovery stops here." : votes + " of 3 agree on " + vote + ". Authentication checks the reconstructed file next."}</p></>,
    <><div className="verdict-symbol">{ok ? "✓" : "×"}</div>
      <strong className="verdict">{ok ? "File recovered" : "Download blocked"}</strong>
      <p>{ok ? "AES-GCM verified the reconstructed file." : s.result.unresolved ? "At least one byte had three different copies." : "The voted bytes failed the AES-GCM integrity check."}</p>
      <small>{s.result.disagreements} disputed · {s.result.unresolved} unresolved</small></>,
  ];
  return <section className={`scene stage-${step} ${playing ? "" : "still"} ${step === 10 ? ok ? "passed" : "failed" : ""}`}>
    <h2 aria-live="polite">{titles[step]}</h2>
    <div className="theatre">
      <Strand story={s} step={step} spinning={spinning} zoom={zoom}/>
      <div className="diagram" key={step}>{scenes[step]}</div>
    </div>
    <Legend/>
    {step === 10 && ok && <a className="download" href={"/api" + s.path + "/download"}>Download recovered file</a>}
  </section>;
}

export function Simulation({ mode, count, seed, onSaved, onClose }: {
  mode: string; count: number; seed: number; onSaved: (entry: Entry) => void; onClose: () => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const request = useRef<AbortController | null>(null);
  const [story, setStory] = useState<Story | null>(null);
  const [progress, setProgress] = useState("");
  const [error, setError] = useState("");
  const [step, setStep] = useState(0);
  const [playing, setPlaying] = useState(true);
  const [spinning, setSpinning] = useState(true);
  const [zoom, setZoom] = useState(1);
  const last = steps.length - 1;
  useEffect(() => {
    const modal = dialog.current!;
    modal.showModal();
    return () => { request.current?.abort(); modal.close(); };
  }, []);
  useEffect(() => {
    if (!story || !playing || step === last) return;
    const timer = window.setTimeout(() => setStep(step + 1), 4200);
    return () => window.clearTimeout(timer);
  }, [story, playing, step, last]);

  async function start(file: File) {
    if (request.current) return;
    const controller = new AbortController();
    request.current = controller;
    setError("");
    setProgress("Encrypting and saving " + file.name + "…");
    try {
      if (mode === "random" && (!Number.isInteger(count) || count < 0 || count > Math.min(file.size * 12, 10000)
        || !Number.isInteger(seed) || seed < 0 || seed > 4294967295)) {
        throw new Error("Adjust the substitution count or seed in the scenario controls.");
      }
      const entry = await saveFile(file, controller.signal);
      onSaved(entry);
      setStory(await prepare(entry, mode, count, seed, controller.signal, setProgress));
    } catch (failure) {
      if (!controller.signal.aborted) setError(failure instanceof Error ? failure.message : "Simulation failed");
    } finally {
      request.current = null;
      setProgress("");
    }
  }

  return <dialog ref={dialog} className="simulation" aria-label="Simulation mode" onCancel={onClose}>
    <header><div><p className="overline">Simulation mode</p><strong>{scenarios[mode]}</strong></div>
      <div className="view-controls">
        {story && <>
          <button aria-pressed={spinning} onClick={() => setSpinning(!spinning)}>{spinning ? "Stop rotation" : "Rotate DNA"}</button>
          <button aria-pressed={zoom > 1} onClick={() => setZoom(zoom === 1 ? 1.45 : 1)}>{zoom > 1 ? "Fit helix" : "Zoom in"}</button>
        </>}
        <button onClick={onClose}>Exit simulation</button>
      </div></header>
    {!story ? <div className="demo-picker">
      <h2>{progress || "Choose a demo file"}</h2>
      {progress ? <progress aria-label="Preparing simulation"/> : <>
        <p>The simulation saves an encrypted copy in your vault and walks through the selected scenario.</p>
        <label className="upload">Upload demo file<input type="file" accept=".txt,.pdf,.png,.jpg,.jpeg"
          onChange={e => { const file = e.target.files?.[0]; if (file) void start(file); }} /></label>
        <button onClick={() => void start(new File(["DNA Recovery Lab — sample file for the guided simulation."],"simulation.txt",{type:"text/plain"}))}>Use sample text</button>
        <p>TXT, PDF, PNG or JPEG · Up to 2 MiB</p>
      </>}
      {error && <p role="alert">{error}</p>}
    </div> : <>
      <nav aria-label="Simulation steps">{steps.map((name,i) => <button key={name} aria-current={step === i ? "step" : undefined}
        onClick={() => { setStep(i); setPlaying(false); }}>{name}</button>)}</nav>
      <Scene story={story} step={step} playing={playing} spinning={spinning} zoom={zoom}/>
      <footer><span>{story.entry.name} · {step + 1} / {steps.length}</span>
        <div><button disabled={!step} onClick={() => {setPlaying(false);setStep(step-1);}}>Back</button>
        <button className="primary" onClick={() => {
          if (step === last) { setStep(0); setPlaying(true); }
          else setPlaying(!playing);
        }}>{step === last ? "Replay" : playing ? "Pause" : "Play"}</button>
        <button disabled={step === last} onClick={() => {setPlaying(false);setStep(step+1);}}>Next</button></div>
      </footer>
    </>}
  </dialog>;
}
