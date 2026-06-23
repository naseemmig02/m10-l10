import { useState } from "react";
import { useRouter } from "next/router";
import { authFetch } from "../lib/api";

// TODO: import { KGResponse } from "../lib/types".

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export default function KgPage() {
  const [question, setQuestion] = useState("");
  const [error, setError] = useState("");
  // TODO: track result + error state.
  const router = useRouter();

  async function submit() {
    setError("");
    try {
      const res = await authFetch(`${API_URL}/kg/query`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question }),
      });
      if (res.status === 401) {
        router.push("/login");
        return;
      }
      if (res.status === 403) {
        setError("Insufficient scope");
        return;
      }
      // TODO: handle 422, etc.
      // TODO: parse response and set result
    } catch (err: any) {
      setError(err.message);
    }
  }

  return (
    <main>
      <h1>Knowledge Graph — Recipe Query</h1>
      <input
        value={question}
        onChange={(e) => setQuestion(e.target.value)}
        placeholder="e.g. Find Sichuan recipes"
      />
      <button onClick={submit} disabled={!question}>Ask</button>
      {error && <div style={{ color: "red" }}>{error}</div>}
      {/* TODO: render cypher in a <pre>, rows in a <table> with each
                row having `data-testid="kg-row"`. */}
    </main>
  );
}
