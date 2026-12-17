export type Entry = { id: string; name: string; size: number; length: number };
export type Stage = "encoded" | "complement" | "reverse" | "stored";
export type SequenceWindow = { start: number; length: number; sequence: string; changes: number[]; shuffleSources: number[] };
export type Run = { id: string; positions: number[] };
export type Result = { status: string; disagreements: number; unresolved: number };
export type Inspection = { before: string; after: string; byte: number; copy: number; pair: number; copies: number[]; vote: number | null };
export async function api<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch("/api" + path, options);
  if (!response.ok) {
    const value = await response.json().catch(() => ({}));
    throw new Error(typeof value.detail === "string" ? value.detail : "The request could not be completed.");
  }
  return response.json();
}


export async function saveFile(file: File, signal?: AbortSignal) {
  await api("/setup", { method: "POST", signal });
  const body = new FormData();
  body.append("file", file);
  return api<Entry>("/entries", { method: "POST", body, signal });
}
