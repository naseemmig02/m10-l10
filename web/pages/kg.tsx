import { useState } from "react";
import type { KGResponse } from "../lib/types";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

function formatDetail(detail: unknown): string {
  if (typeof detail === "string") return detail;
  return JSON.stringify(detail);
}

export default function KgPage() {
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState<KGResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function submit() {
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const response = await fetch(`${API_URL}/kg/query`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question }),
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
      setResult((await response.json()) as KGResponse);
    } catch {
      setError("Could not reach the backend.");
    } finally {
      setLoading(false);
    }
  }

  const columns = result?.rows[0] ? Object.keys(result.rows[0]) : [];

  return (
    <main>
      <h1>Knowledge Graph — Recipe Query</h1>
      <input
        value={question}
        onChange={(e) => setQuestion(e.target.value)}
        placeholder="e.g. Find Sichuan recipes"
      />
      <button onClick={submit} disabled={!question || loading}>{loading ? "Asking..." : "Ask"}</button>
      {error && <p role="alert">{error}</p>}
      {result && (
        <section>
          <h2>Cypher</h2>
          <pre>{result.cypher}</pre>
          <h2>Rows ({result.count})</h2>
          {result.rows.length === 0 ? <p>No rows returned.</p> : null}
          {result.rows.length > 0 && (
            <table>
              <thead>
                <tr>{columns.map((column) => <th key={column}>{column}</th>)}</tr>
              </thead>
              <tbody>
                {result.rows.map((row, rowIndex) => (
                  <tr key={rowIndex} data-testid="kg-row">
                    {columns.map((column) => <td key={column}>{String(row[column] ?? "")}</td>)}
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
      )}
    </main>
  );
}
