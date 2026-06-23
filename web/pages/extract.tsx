import { useState } from "react";
import type { ExtractResponse } from "../lib/types";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

function formatDetail(detail: unknown): string {
  if (typeof detail === "string") return detail;
  return JSON.stringify(detail);
}

export default function ExtractPage() {
  const [text, setText] = useState("");
  const [result, setResult] = useState<ExtractResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function submit() {
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const response = await fetch(`${API_URL}/extract`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text }),
      });
      if (response.status === 503) {
        setError("The backend is starting up — please try again in a moment.");
        return;
      }
      if (response.status === 422) {
        const body = await response.json();
        setError(formatDetail(body.detail));
        return;
      }
      if (!response.ok) {
        setError(`Request failed with status ${response.status}`);
        return;
      }
      setResult((await response.json()) as ExtractResponse);
    } catch {
      setError("Could not reach the backend.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main>
      <h1>Extract — Named Entity Recognition</h1>
      <textarea value={text} onChange={(e) => setText(e.target.value)} rows={5} />
      <button onClick={submit} disabled={!text || loading}>{loading ? "Extracting..." : "Extract"}</button>
      {error && <p role="alert">{error}</p>}
      {result && (
        <section>
          <h2>Entities</h2>
          {result.entities.length === 0 ? <p>No entities found.</p> : null}
          <p>
            {result.entities.map((entity, index) => (
              <span key={`${entity.start}-${entity.end}-${index}`} className="entity-span" data-testid="entity-span" title={entity.label}>
                {entity.text} ({entity.label}){" "}
              </span>
            ))}
          </p>
        </section>
      )}
    </main>
  );
}
