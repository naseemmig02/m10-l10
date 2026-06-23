import { useState } from "react";
import { useRouter } from "next/router";
import { authFetch } from "../lib/api";

// TODO: import { RAGResponse } from "../lib/types".

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export default function RagPage() {
  const [question, setQuestion] = useState("");
  const [error, setError] = useState("");
  // TODO: track result + error state + loading.
  const router = useRouter();

  async function submit() {
    setError("");
    try {
      const res = await authFetch(`${API_URL}/rag/answer`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question, k: 4 }),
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
      <h1>RAG — Cited Answer</h1>
      <input
        value={question}
        onChange={(e) => setQuestion(e.target.value)}
        placeholder="Ask a recipe question..."
      />
      <button onClick={submit} disabled={!question}>Ask</button>
      {error && <div style={{ color: "red" }}>{error}</div>}
      {/* TODO: render answer + citations with data-testid markers. */}
    </main>
  );
}
