import { useState } from "react";
import { useRouter } from "next/router";
import { authFetch } from "../lib/api";

// TODO: import { ExtractResponse } from "../lib/types" once you declare it.

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export default function ExtractPage() {
  const [text, setText] = useState("");
  const [error, setError] = useState("");
  // TODO: track the result as ExtractResponse | null and an error state.
  const router = useRouter();

  async function submit() {
    setError("");
    try {
      const res = await authFetch(`${API_URL}/extract`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text }),
      });
      if (res.status === 401) {
        router.push("/login");
        return;
      }
      if (res.status === 403) {
        setError("Insufficient scope");
        return;
      }
      // TODO: handle 422, 503, etc.
      // TODO: parse response and set result
    } catch (err: any) {
      setError(err.message);
    }
  }

  return (
    <main>
      <h1>Extract — Named Entity Recognition</h1>
      <textarea value={text} onChange={(e) => setText(e.target.value)} />
      <button onClick={submit} disabled={!text}>Extract</button>
      {error && <div style={{ color: "red" }}>{error}</div>}
      {/* TODO: render entity spans with `data-testid="entity-span"` so
                Playwright can find them. */}
    </main>
  );
}
