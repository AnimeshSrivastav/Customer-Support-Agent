from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from functools import lru_cache
from typing import Any

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

import tenant_store


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, default))
    except (TypeError, ValueError):
        return default


CHAT_MODEL = os.environ.get("OPENAI_CHAT_MODEL", "gpt-4o-mini")
EMBEDDING_MODEL = os.environ.get("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
CHUNK_SIZE = int(os.environ.get("RAG_CHUNK_SIZE", "1200"))
CHUNK_OVERLAP = int(os.environ.get("RAG_CHUNK_OVERLAP", "180"))
SIMILARITY_THRESHOLD = _env_float("RAG_SIMILARITY_THRESHOLD", 0.30)
TOP_K = 3
RRF_K = 60
QUERY_VARIANT_COUNT = 4
MAX_HISTORY_MESSAGES = 12

llm = ChatOpenAI(
    model=CHAT_MODEL,
    temperature=0,
    max_tokens=700,
    api_key=os.environ.get("OPENAI_API_KEY", ""),
)

_embeddings: OpenAIEmbeddings | None = None


def _embeddings_client() -> OpenAIEmbeddings:
    global _embeddings
    if _embeddings is None:
        _embeddings = OpenAIEmbeddings(
            model=EMBEDDING_MODEL,
            api_key=os.environ.get("OPENAI_API_KEY", ""),
        )
    return _embeddings


def _tenant_collection_name(tenant_id: str) -> str:
    return f"tenant_{tenant_id}"


def _tenant_chroma(tenant_id: str) -> Chroma:
    tenant_store.chroma_db_path().mkdir(parents=True, exist_ok=True)
    return Chroma(
        collection_name=_tenant_collection_name(tenant_id),
        persist_directory=str(tenant_store.chroma_db_path()),
        embedding_function=_embeddings_client(),
        collection_metadata={"hnsw:space": "cosine"},
    )


def _extract_text(message: BaseMessage | str) -> str:
    if isinstance(message, str):
        return message

    content = getattr(message, "content", "")
    if isinstance(content, str):
        return content

    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and isinstance(item.get("text"), str):
                parts.append(item["text"])
        return "\n".join(parts).strip()

    return str(content)


def _read_json(path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def _write_json(path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def _split_long_text(text: str) -> list[str]:
    clean = re.sub(r"\s+", " ", text).strip()
    if not clean:
        return []

    chunks: list[str] = []
    start = 0
    while start < len(clean):
        end = min(start + CHUNK_SIZE, len(clean))
        if end < len(clean):
            boundary = clean.rfind(" ", start + int(CHUNK_SIZE * 0.6), end)
            if boundary > start:
                end = boundary

        chunk = clean[start:end].strip()
        if chunk:
            chunks.append(chunk)

        if end >= len(clean):
            break
        start = max(end - CHUNK_OVERLAP, 0)

    return chunks


def chunk_text(text: str) -> list[str]:
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks: list[str] = []
    current: list[str] = []
    current_len = 0

    for paragraph in paragraphs:
        if len(paragraph) > CHUNK_SIZE:
            if current:
                chunks.extend(_split_long_text("\n\n".join(current)))
                current = []
                current_len = 0
            chunks.extend(_split_long_text(paragraph))
            continue

        next_len = current_len + len(paragraph) + (2 if current else 0)
        if next_len <= CHUNK_SIZE:
            current.append(paragraph)
            current_len = next_len
            continue

        if current:
            chunks.extend(_split_long_text("\n\n".join(current)))
        current = [paragraph]
        current_len = len(paragraph)

    if current:
        chunks.extend(_split_long_text("\n\n".join(current)))

    return chunks


def _load_manifest(tenant_id: str) -> dict[str, Any] | None:
    manifest = _read_json(tenant_store.chroma_manifest_path(tenant_id), None)
    return manifest if isinstance(manifest, dict) else None


def _manifest_matches(manifest: dict[str, Any] | None, knowledge_hash: str) -> bool:
    return bool(
        manifest
        and manifest.get("knowledge_hash") == knowledge_hash
        and manifest.get("embedding_model") == EMBEDDING_MODEL
        and manifest.get("chunk_size") == CHUNK_SIZE
        and manifest.get("chunk_overlap") == CHUNK_OVERLAP
        and manifest.get("collection_name")
    )


def _manifest_signature(manifest: dict[str, Any]) -> str:
    return ":".join(
        [
            str(manifest.get("collection_name", "")),
            str(manifest.get("embedding_model", "")),
            str(manifest.get("knowledge_hash", "")),
            str(manifest.get("chunk_count", 0)),
        ]
    )


def delete_tenant_index(tenant_id: str) -> None:
    if not tenant_id:
        return

    try:
        _tenant_chroma(tenant_id).delete_collection()
    except Exception:
        pass

    manifest_path = tenant_store.chroma_manifest_path(tenant_id)
    if manifest_path.exists():
        manifest_path.unlink()

    clear_caches()


def rebuild_tenant_index(tenant_id: str) -> dict[str, Any]:
    if not tenant_id or not tenant_store.tenant_exists(tenant_id):
        raise FileNotFoundError(f"Tenant '{tenant_id}' not found.")

    knowledge = tenant_store.get_knowledge_base(tenant_id)
    knowledge_hash = tenant_store.knowledge_hash(knowledge)
    chunks = chunk_text(knowledge)
    collection_name = _tenant_collection_name(tenant_id)

    delete_tenant_index(tenant_id)
    db = _tenant_chroma(tenant_id)

    documents: list[Document] = []
    ids: list[str] = []
    for idx, chunk in enumerate(chunks):
        chunk_hash = tenant_store.knowledge_hash(chunk)
        chunk_id = f"{tenant_id}:{idx}:{chunk_hash[:12]}"
        ids.append(chunk_id)
        documents.append(
            Document(
                page_content=chunk,
                metadata={
                    "tenant_id": tenant_id,
                    "source": "knowledge.txt",
                    "chunk_index": idx,
                    "chunk_id": chunk_id,
                    "chunk_hash": chunk_hash,
                    "knowledge_hash": knowledge_hash,
                },
            )
        )

    if documents:
        db.add_documents(documents=documents, ids=ids)
        persist = getattr(db, "persist", None)
        if callable(persist):
            persist()

    manifest = {
        "tenant_id": tenant_id,
        "collection_name": collection_name,
        "persist_directory": str(tenant_store.chroma_db_path()),
        "embedding_model": EMBEDDING_MODEL,
        "knowledge_hash": knowledge_hash,
        "chunk_size": CHUNK_SIZE,
        "chunk_overlap": CHUNK_OVERLAP,
        "chunk_count": len(chunks),
        "updated_at": datetime.now(tz=timezone.utc).isoformat(),
    }
    _write_json(tenant_store.chroma_manifest_path(tenant_id), manifest)
    clear_caches()
    return manifest


def ensure_tenant_index(tenant_id: str) -> dict[str, Any] | None:
    if not tenant_id or not tenant_store.tenant_exists(tenant_id):
        return None

    knowledge_hash = tenant_store.get_knowledge_base_hash(tenant_id)
    manifest = _load_manifest(tenant_id)
    if _manifest_matches(manifest, knowledge_hash):
        return manifest

    return rebuild_tenant_index(tenant_id)


def clear_caches(tenant_id: str | None = None) -> None:
    _generate_query_variants.cache_clear()
    _retrieve_cached.cache_clear()


def invalidate_kb_cache(tenant_id: str | None = None) -> None:
    clear_caches(tenant_id)


def _normalize_query_line(line: str) -> str:
    return re.sub(r"^\s*[-*\d.)]+\s*", "", line).strip().strip('"')


@lru_cache(maxsize=512)
def _generate_query_variants(question: str) -> tuple[str, ...]:
    prompt = """\
Generate search queries for Multi-Query RAG.
Create three alternative phrasings that would retrieve useful knowledge-base chunks.
Keep them specific to the user's question.
Return one query per line with no numbering and no commentary.
"""
    try:
        response = llm.invoke([SystemMessage(content=prompt), HumanMessage(content=question)])
    except Exception:
        return (question,)

    queries = [question.strip()]
    seen = {question.strip().lower()}
    for line in _extract_text(response).splitlines():
        query = _normalize_query_line(line)
        if query and query.lower() not in seen:
            queries.append(query)
            seen.add(query.lower())
        if len(queries) >= QUERY_VARIANT_COUNT:
            break

    return tuple(queries)


def _build_retriever(db: Chroma, metadata_filter: dict[str, Any]):
    search_kwargs: dict[str, Any] = {"k": TOP_K}
    if metadata_filter:
        search_kwargs["filter"] = metadata_filter
    if SIMILARITY_THRESHOLD > 0:
        search_kwargs["score_threshold"] = SIMILARITY_THRESHOLD
        return db.as_retriever(
            search_type="similarity_score_threshold",
            search_kwargs=search_kwargs,
        )
    return db.as_retriever(search_kwargs=search_kwargs)


def _invoke_retriever(retriever, query: str) -> list[Document]:
    if hasattr(retriever, "invoke"):
        return list(retriever.invoke(query))
    return list(retriever.get_relevant_documents(query))


def retrieve_documents(
    tenant_id: str,
    question: str,
    *,
    metadata_filter: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    manifest = ensure_tenant_index(tenant_id)
    if not manifest or not manifest.get("chunk_count"):
        return []

    filter_key = json.dumps(metadata_filter or {}, sort_keys=True)
    return list(_retrieve_cached(tenant_id, question.strip(), _manifest_signature(manifest), filter_key))


@lru_cache(maxsize=256)
def _retrieve_cached(
    tenant_id: str,
    question: str,
    manifest_signature: str,
    metadata_filter_key: str,
) -> tuple[dict[str, Any], ...]:
    metadata_filter = json.loads(metadata_filter_key or "{}")
    db = _tenant_chroma(tenant_id)
    retriever = _build_retriever(db, metadata_filter)
    queries = _generate_query_variants(question)
    fused: dict[str, dict[str, Any]] = {}

    for query in queries:
        docs = _invoke_retriever(retriever, query)
        for rank, doc in enumerate(docs[:TOP_K], start=1):
            metadata = dict(doc.metadata or {})
            doc_id = metadata.get("chunk_id") or f"{tenant_id}:{metadata.get('chunk_index', rank)}"
            entry = fused.setdefault(
                doc_id,
                {
                    "id": doc_id,
                    "content": doc.page_content,
                    "metadata": metadata,
                    "score": 0.0,
                    "matched_queries": [],
                },
            )
            entry["score"] += 1.0 / (RRF_K + rank)
            entry["matched_queries"].append(query)

    results = sorted(fused.values(), key=lambda item: item["score"], reverse=True)
    return tuple(
        {
            **item,
            "score": round(item["score"], 6),
            "matched_queries": item["matched_queries"][:QUERY_VARIANT_COUNT],
        }
        for item in results[:TOP_K]
    )


def _format_context(hits: list[dict[str, Any]]) -> str:
    parts = []
    for idx, hit in enumerate(hits, start=1):
        metadata = hit.get("metadata", {})
        parts.append(
            "\n".join(
                [
                    f"[{idx}] source={metadata.get('source', 'knowledge.txt')} "
                    f"chunk={metadata.get('chunk_index', '?')} "
                    f"rrf_score={hit.get('score', 0):.6f}",
                    hit.get("content", ""),
                ]
            )
        )
    return "\n\n".join(parts)


def _history_messages(history: list[dict[str, Any]]) -> list[BaseMessage]:
    messages: list[BaseMessage] = []
    for item in history[-MAX_HISTORY_MESSAGES:]:
        content = str(item.get("content", "")).strip()
        if not content:
            continue
        if item.get("role") == "user":
            messages.append(HumanMessage(content=content))
        else:
            messages.append(AIMessage(content=content))
    return messages


def answer_question(
    question: str,
    *,
    history: list[dict[str, Any]],
    tenant_id: str = "",
    assistant_name: str = "SupportAI",
) -> dict[str, Any]:
    hits: list[dict[str, Any]] = []
    retrieval_error = ""

    if tenant_id:
        try:
            hits = retrieve_documents(
                tenant_id,
                question,
                metadata_filter={"tenant_id": tenant_id},
            )
        except Exception as exc:
            retrieval_error = str(exc)

    context = _format_context(hits)
    system_prompt = f"""\
You are {assistant_name}, a clear and accurate support chatbot.

Use the conversation history as memory for this chat only.
For ordinary questions and casual conversation, answer naturally.
For questions about uploaded files or tenant-specific knowledge, use the retrieved context when it is relevant.
If the user asks about uploaded-file content and the retrieved context is empty or insufficient, say that the uploaded files do not contain enough information to answer.
Do not invent file-specific facts. Keep the answer concise and useful.
"""

    messages: list[BaseMessage] = [SystemMessage(content=system_prompt)]
    if context:
        messages.append(SystemMessage(content=f"Retrieved context:\n\n{context}"))

    conversation = _history_messages(history)
    if not conversation or not (
        isinstance(conversation[-1], HumanMessage)
        and _extract_text(conversation[-1]).strip() == question.strip()
    ):
        conversation.append(HumanMessage(content=question))
    messages.extend(conversation)

    response = llm.invoke(messages)
    answer = _extract_text(response).strip()

    return {
        "answer": answer,
        "retrieval_hits": hits,
        "metadata": {
            "tenant_id": tenant_id,
            "vector_store": "chroma",
            "retrieval_used": bool(hits),
            "retrieval_hit_count": len(hits),
            "similarity_threshold": SIMILARITY_THRESHOLD,
            "top_k": TOP_K,
            "rrf_k": RRF_K,
            "retrieval_error": retrieval_error,
        },
    }
