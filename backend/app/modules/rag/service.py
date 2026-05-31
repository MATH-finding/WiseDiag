from __future__ import annotations

from app.api.schemas.rag import RagCitation, RagQueryRequest, RagQueryResponse
from app.core.settings import settings
from app.db.session import SessionLocal
from app.modules.ai.provider import get_ai_provider
from app.modules.knowledge.service import retrieve_citations
from app.modules.knowledge.hybrid_retrieval import hybrid_retrieve_citations
from app.modules.safety_utils import build_safety_note

# 导入流式查询
from app.modules.rag.streaming import stream_rag_query  # noqa: F401



def query_guideline_evidence(payload: RagQueryRequest) -> RagQueryResponse:
    combined_text = " ".join(
        part.strip()
        for part in [
            payload.clinical_question,
            payload.patient_context,
            payload.special_population,
        ]
        if part.strip()
    )

    with SessionLocal() as session:
        # 使用混合检索（向量 + BM25 + RRF 融合）
        citations = hybrid_retrieve_citations(
            session=session,
            query_text=combined_text,
            special_population=payload.special_population,
            top_k=settings.rag_top_k,
        )

    matched_topics = extract_topics(citations)

    if citations:
        topic_text = "、".join(matched_topics) if matched_topics else "当前临床问题"
        summary = (
            f"当前已检索到与该问题相关的知识证据，重点聚焦于{topic_text}。"
            "建议结合证据片段、生命体征与医生现场评估综合判断，不要把系统结果单独视为诊断结论。"
        )
        status: str = "ok"
    else:
        summary = (
            "当前未从知识库中检索到足够匹配的证据。"
            "建议继续补充生命体征、病程与关键病史，并由医生结合面诊进一步判断。"
        )
        status = "insufficient_evidence"

    provider = get_ai_provider()
    grounded_answer_result = provider.generate_grounded_answer(
        clinical_question=payload.clinical_question,
        patient_context=payload.patient_context,
        special_population=payload.special_population,
        citations=[citation.model_dump() for citation in citations],
    )

    safety_note = build_safety_note(combined_text, payload.special_population, bool(citations))

    return RagQueryResponse(
        status=status,
        summary=summary,
        grounded_answer=grounded_answer_result.answer,
        answer_model=grounded_answer_result.model_name,
        used_model_fallback=grounded_answer_result.used_fallback,
        matched_topics=matched_topics,
        citations=citations,
        safety_note=safety_note,
    )



def extract_topics(citations: list[RagCitation]) -> list[str]:
    topics: list[str] = []
    for citation in citations:
        if citation.topic and citation.topic not in topics:
            topics.append(citation.topic)
    return topics
