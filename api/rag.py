"""RAG composer — retrieve → assemble → generate → cite → grounding check."""
import re
from typing import Tuple

PROMPT_TEMPLATE = """\
You are answering a recipe question. Use ONLY the numbered sources below.
Cite each claim with the source number in square brackets, e.g. [1].
If the sources do not contain the answer, say: I cannot answer this from the available sources.

Sources:
{sources}

Question: {question}
Answer:"""

SENTINEL = "I cannot answer this from the available sources"
CITATION_PATTERN = re.compile(r"\[(\d+)\]")


def _sentinel_response() -> dict:
    return {"answer": SENTINEL, "citations": [], "confidence": 0.0}


def _score_from_distance(distance) -> float:
    try:
        score = 1.0 - float(distance)
    except (TypeError, ValueError):
        score = 0.0
    return min(1.0, max(0.0, score))


def assemble_prompt(question: str, chunks: list[dict]) -> Tuple[str, dict[int, dict]]:
    """Number the retrieved chunks 1..k and substitute into the prompt template."""
    numbered: dict[int, dict] = {}
    source_lines: list[str] = []
    for index, chunk in enumerate(chunks, start=1):
        numbered[index] = chunk
        source_lines.append(f"[{index}] {chunk.get('text', '')}")
    return PROMPT_TEMPLATE.format(sources="\n".join(source_lines), question=question), numbered


def extract_citations(answer: str, numbered: dict[int, dict]) -> list[dict]:
    """Pull [N]-style markers from `answer` and resolve to retrieved chunks."""
    citations: list[dict] = []
    seen: set[int] = set()
    for match in CITATION_PATTERN.finditer(answer):
        index = int(match.group(1))
        if index in seen or index not in numbered:
            continue
        chunk = numbered[index]
        distance = chunk.get("_additional", {}).get("distance")
        citations.append({"chunk_id": int(chunk["chunk_id"]), "score": _score_from_distance(distance)})
        seen.add(index)
    return citations


def _extract_generated_text(result) -> str:
    if isinstance(result, str):
        return result
    if isinstance(result, list) and result:
        first = result[0]
        if isinstance(first, dict):
            return str(first.get("generated_text", ""))
        return str(first)
    if isinstance(result, dict):
        return str(result.get("generated_text", ""))
    return str(result or "")


def compose_rag(question: str, embedder, weaviate_client, generator, k: int = 4) -> dict:
    """Run the four-stage RAG pipeline."""
    vector = embedder.encode(question).tolist()
    response = (
        weaviate_client.query.get("Chunk", ["text", "chunk_id"])
        .with_near_vector({"vector": vector})
        .with_additional(["distance"])
        .with_limit(k)
        .do()
    )
    chunks = response.get("data", {}).get("Get", {}).get("Chunk", [])
    if not chunks:
        return _sentinel_response()

    prompt, numbered = assemble_prompt(question, chunks)
    raw = _extract_generated_text(generator(prompt, max_new_tokens=256, do_sample=False)).strip()
    citations = extract_citations(raw, numbered)
    if not citations:
        return _sentinel_response()

    confidence = sum(citation["score"] for citation in citations) / len(citations)
    confidence = min(1.0, max(0.0, confidence))
    return {"answer": raw, "citations": citations, "confidence": confidence}
