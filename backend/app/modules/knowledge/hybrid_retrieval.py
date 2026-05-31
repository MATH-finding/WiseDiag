"""
混合检索模块：结合向量检索和 BM25 关键词检索，使用 RRF 融合
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from rank_bm25 import BM25Okapi
from sqlalchemy.orm import Session

from app.api.schemas.rag import RagCitation
from app.modules.knowledge.repository import KnowledgeRepository
from app.modules.knowledge.service import (
    CitationCandidate,
    build_text_checksum,
    cosine_similarity,
    count_selected_documents,
    embed_texts,
    pick_diverse_candidates,
    to_rag_citation,
)
from app.modules.safety_utils import detect_present_keywords

if TYPE_CHECKING:
    from app.modules.knowledge.models import KnowledgeChunkModel, KnowledgeDocumentModel


@dataclass(frozen=True)
class HybridSearchResult:
    """混合检索结果"""
    chunk: KnowledgeChunkModel
    document: KnowledgeDocumentModel
    vector_score: float
    bm25_score: float
    rrf_score: float
    keyword_hits: tuple[str, ...]


def tokenize_chinese(text: str) -> list[str]:
    """简单的中文分词：按字符分割"""
    # 移除标点符号和空格
    import re
    text = re.sub(r'[^\w\s]', ' ', text)
    # 分割成单字和词组
    tokens = []
    for word in text.split():
        if word:
            # 添加整个词
            tokens.append(word)
            # 如果是中文，也添加单字
            if any('\u4e00' <= char <= '\u9fff' for char in word):
                tokens.extend(list(word))
    return tokens


def compute_rrf_score(ranks: list[int], k: int = 60) -> float:
    """
    计算 RRF (Reciprocal Rank Fusion) 分数

    Args:
        ranks: 各个检索器中的排名列表（从1开始）
        k: RRF 常数，默认60

    Returns:
        RRF 融合分数
    """
    return sum(1.0 / (k + rank) for rank in ranks)


def hybrid_retrieve_citations(
    session: Session,
    query_text: str,
    special_population: str,
    top_k: int,
    vector_weight: float = 0.5,
    bm25_weight: float = 0.5,
) -> list[RagCitation]:
    """
    混合检索：结合向量检索和 BM25 关键词检索

    Args:
        session: 数据库会话
        query_text: 查询文本
        special_population: 特殊人群
        top_k: 返回结果数量
        vector_weight: 向量检索权重
        bm25_weight: BM25 检索权重

    Returns:
        检索到的引用列表
    """
    repository = KnowledgeRepository(session)
    chunks = repository.list_chunks()
    if not chunks:
        return []

    documents_by_slug = {document.slug: document for document in repository.list_documents()}

    # 过滤可用的 chunks
    valid_chunks = []
    for chunk in chunks:
        document = documents_by_slug.get(chunk.document_slug)
        if document is None:
            continue
        if not document.is_published:
            continue
        if not document.is_retrieval_enabled:
            continue
        if document.import_status != "ready":
            continue
        valid_chunks.append((chunk, document))

    if not valid_chunks:
        return []

    # 1. 向量检索
    query_vector = embed_texts([query_text])[0]
    vector_scores: dict[str, float] = {}

    for chunk, document in valid_chunks:
        chunk_id = f"{chunk.document_slug}_{chunk.chunk_index}"
        similarity = cosine_similarity(query_vector, chunk.embedding)

        # 添加各种加成
        keyword_hits = tuple(detect_present_keywords(query_text, tuple(part for part in chunk.keywords_text.split() if part)))
        special_population_bonus = 0.08 if special_population and special_population == chunk.special_population else 0.0
        topic_bonus = 0.08 if any(keyword in chunk.topic for keyword in keyword_hits) else 0.0
        source_bonus = 0.18 if document.source_kind == "uploaded_pdf" else 0.0
        quality_bonus = min(chunk.quality_score, 1.0) * 0.08

        vector_scores[chunk_id] = similarity + (0.05 * len(keyword_hits)) + special_population_bonus + topic_bonus + source_bonus + quality_bonus

    # 2. BM25 关键词检索
    corpus = []
    chunk_ids = []
    chunk_map = {}

    for chunk, document in valid_chunks:
        chunk_id = f"{chunk.document_slug}_{chunk.chunk_index}"
        # 构建检索文本：标题 + 主题 + 片段 + 关键词
        search_text = f"{document.title} {chunk.topic} {chunk.section_title} {chunk.snippet} {chunk.keywords_text}"
        tokenized = tokenize_chinese(search_text)
        corpus.append(tokenized)
        chunk_ids.append(chunk_id)
        chunk_map[chunk_id] = (chunk, document)

    bm25 = BM25Okapi(corpus)
    query_tokens = tokenize_chinese(query_text)
    bm25_scores_raw = bm25.get_scores(query_tokens)

    # 归一化 BM25 分数到 [0, 1]
    max_bm25 = max(bm25_scores_raw) if bm25_scores_raw.max() > 0 else 1.0
    bm25_scores = {chunk_id: score / max_bm25 for chunk_id, score in zip(chunk_ids, bm25_scores_raw)}

    # 3. RRF 融合
    # 按向量分数排序
    vector_ranked = sorted(vector_scores.items(), key=lambda x: x[1], reverse=True)
    vector_ranks = {chunk_id: rank + 1 for rank, (chunk_id, _) in enumerate(vector_ranked)}

    # 按 BM25 分数排序
    bm25_ranked = sorted(bm25_scores.items(), key=lambda x: x[1], reverse=True)
    bm25_ranks = {chunk_id: rank + 1 for rank, (chunk_id, _) in enumerate(bm25_ranked)}

    # 计算 RRF 分数
    rrf_scores = {}
    for chunk_id in chunk_ids:
        ranks = []
        if chunk_id in vector_ranks:
            ranks.append(vector_ranks[chunk_id])
        if chunk_id in bm25_ranks:
            ranks.append(bm25_ranks[chunk_id])

        if ranks:
            rrf_scores[chunk_id] = compute_rrf_score(ranks)

    # 4. 构建候选结果
    candidates: list[CitationCandidate] = []

    for chunk_id, rrf_score in sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True):
        chunk, document = chunk_map[chunk_id]
        keyword_hits = tuple(detect_present_keywords(query_text, tuple(part for part in chunk.keywords_text.split() if part)))

        # 使用 RRF 分数作为最终分数
        final_score = rrf_score

        candidate = CitationCandidate(
            score=final_score,
            chunk=chunk,
            document=document,
            keyword_hits=keyword_hits
        )
        candidates.append(candidate)

    # 5. 选择多样化的候选结果
    uploaded_candidates = [c for c in candidates if c.document.source_kind == "uploaded_pdf"]
    seed_candidates = [c for c in candidates if c.document.source_kind != "uploaded_pdf"]

    selected = pick_diverse_candidates(uploaded_candidates, top_k=top_k, min_score=0.001)
    if len(selected) < top_k:
        selected.extend(
            pick_diverse_candidates(
                seed_candidates,
                top_k=top_k - len(selected),
                min_score=0.0,
                seen_hashes={candidate.chunk.snippet_hash for candidate in selected},
                doc_counts=count_selected_documents(selected),
            )
        )

    if not selected:
        selected = pick_diverse_candidates(candidates, top_k=top_k, min_score=0.0)

    return [to_rag_citation(candidate) for candidate in selected]
