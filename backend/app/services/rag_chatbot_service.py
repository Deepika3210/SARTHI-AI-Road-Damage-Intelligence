from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional
import re
import uuid

import httpx
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from backend.app.core.config import BASE_DIR, get_settings
from backend.app.core.logging_config import logger
from backend.app.db.mongodb import mongo_store

settings = get_settings()


@dataclass
class KnowledgeChunk:
    document: str
    title: str
    text: str


class RAGChatbotService:
    """Local document RAG pipeline with optional LLM API and deterministic knowledge fallback."""

    def __init__(self) -> None:
        self.kb_dir = BASE_DIR / "knowledge_base"
        self.chunks: List[KnowledgeChunk] = []
        self.vectorizer: Optional[TfidfVectorizer] = None
        self.chunk_matrix = None
        self._load_and_index_documents()

    def _load_and_index_documents(self) -> None:
        self.chunks = []
        if not self.kb_dir.exists():
            logger.warning("Knowledge base directory %s does not exist.", self.kb_dir)
            return

        for file_path in sorted(self.kb_dir.glob("*")):
            if file_path.suffix.lower() not in {".md", ".txt"}:
                continue
            raw_text = file_path.read_text(encoding="utf-8")
            self.chunks.extend(self._chunk_markdown(file_path.name, raw_text))

        if self.chunks:
            corpus = [f"{c.title}\n{c.text}" for c in self.chunks]
            self.vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
            self.chunk_matrix = self.vectorizer.fit_transform(corpus)
            logger.info("Indexed %d RAG knowledge chunks from %s.", len(self.chunks), self.kb_dir)

    @staticmethod
    def _chunk_markdown(doc_name: str, content: str, max_chars: int = 650, overlap: int = 100) -> List[KnowledgeChunk]:
        sections = re.split(r"\n(?=#{1,3}\s+)", content.strip())
        chunks: List[KnowledgeChunk] = []
        for sec in sections:
            lines = [ln.strip() for ln in sec.strip().splitlines() if ln.strip()]
            if not lines:
                continue
            title = lines[0].lstrip("#").strip()
            body = "\n".join(lines[1:]) if len(lines) > 1 else lines[0]
            if len(body) <= max_chars:
                chunks.append(KnowledgeChunk(document=doc_name, title=title, text=body))
            else:
                start = 0
                while start < len(body):
                    end = min(len(body), start + max_chars)
                    chunks.append(KnowledgeChunk(document=doc_name, title=title, text=body[start:end]))
                    if end >= len(body):
                        break
                    start = max(0, end - overlap)
        return chunks

    def retrieve(self, query: str, top_k: int = 3) -> List[Dict[str, Any]]:
        if not self.chunks or self.vectorizer is None or self.chunk_matrix is None:
            return []
        q_vec = self.vectorizer.transform([query])
        scores = cosine_similarity(q_vec, self.chunk_matrix).flatten()
        ranked_indices = np.argsort(scores)[::-1][:top_k]

        results: List[Dict[str, Any]] = []
        for idx in ranked_indices:
            score = float(scores[idx])
            if score <= 0.02 and results:
                continue
            chunk = self.chunks[int(idx)]
            results.append(
                {
                    "document": chunk.document,
                    "title": chunk.title,
                    "score": round(score, 4),
                    "snippet": chunk.text,
                }
            )
        return results

    def _call_llm_api(self, query: str, context_chunks: List[Dict[str, Any]]) -> Optional[str]:
        api_key = (settings.LLM_API_KEY or "").strip()
        if not api_key:
            return None

        context_text = "\n\n".join(
            f"[{c['document']} - {c['title']}]\n{c['snippet']}" for c in context_chunks
        )
        system_prompt = (
            "You are SARTHI AI ASSISTANT, a helpful civic road infrastructure assistant. "
            "Answer concisely and accurately using the provided retrieved context. "
            "If the user asks about reporting or damage categories (D00, D10, D20, D40), cite exact guidance."
        )
        user_prompt = f"Retrieved Context:\n{context_text}\n\nUser Question: {query}"

        url = settings.LLM_API_BASE.rstrip("/") + "/chat/completions"
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        payload = {
            "model": settings.LLM_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.2,
            "max_tokens": 450,
        }
        try:
            with httpx.Client(timeout=12.0) as client:
                resp = client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
                return data["choices"][0]["message"]["content"].strip()
        except Exception as exc:
            logger.warning("LLM API request failed (%s); falling back to local RAG response.", exc)
            return None

    def _build_local_rag_answer(self, query: str, sources: List[Dict[str, Any]]) -> str:
        q = query.lower()
        if not sources or all(s["score"] < 0.03 for s in sources):
            return (
                "I am SARTHI AI ASSISTANT. I can help with road damage categories "
                "(D00 Longitudinal Crack, D10 Transverse Crack, D20 Alligator Crack, D40 Pothole), "
                "how to capture and submit a road damage report, report status definitions "
                "(Pending, Under Review, In Progress, Resolved, Rejected), and municipal road maintenance standards. "
                "Could you please clarify your road infrastructure question?"
            )

        top = sources[0]
        header = f"Based on SARTHI AI's knowledge base (**{top['title']}**):"
        bullets = []
        for s in sources:
            if s["score"] >= 0.02 or s is top:
                bullets.append(f"- **{s['title']}** ({s['document']}): {s['snippet']}")

        guidance = ""
        if any(k in q for k in ("report", "submit", "upload", "camera", "gps")):
            guidance = "\n\nNext Step: Open **AI Road Damage Detection** or **Submit Report** in the sidebar to upload/capture a photo and pin its location on the map."
        elif any(k in q for k in ("status", "pending", "resolved", "rejected", "review")):
            guidance = "\n\nTip: Track live status updates and municipal review notes under **My Reports**."

        return f"{header}\n\n" + "\n".join(bullets) + guidance

    def ask(
        self,
        query: str,
        session_id: Optional[str] = None,
        user_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        sid = session_id or uuid.uuid4().hex
        sources = self.retrieve(query, top_k=3)

        llm_answer = self._call_llm_api(query, sources)
        if llm_answer:
            answer = llm_answer
            provider = f"llm_rag ({settings.LLM_MODEL})"
        else:
            answer = self._build_local_rag_answer(query, sources)
            provider = "local_rag_knowledge_base"

        mongo_store.append_chat_message(sid, user_id, "user", query)
        mongo_store.append_chat_message(sid, user_id, "assistant", answer, sources=sources, provider=provider)

        return {
            "session_id": sid,
            "answer": answer,
            "provider": provider,
            "sources": sources,
        }

    def list_knowledge_docs(self) -> List[Dict[str, Any]]:
        docs: Dict[str, int] = {}
        for chunk in self.chunks:
            docs[chunk.document] = docs.get(chunk.document, 0) + 1
        return [{"document": k, "chunks": v} for k, v in docs.items()]


rag_chatbot_service = RAGChatbotService()

