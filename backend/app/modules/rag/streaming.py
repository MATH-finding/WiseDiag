"""流式RAG查询服务"""
from __future__ import annotations

import json
from typing import AsyncGenerator

from app.api.schemas.rag import RagQueryRequest
from app.core.settings import settings
from app.db.session import SessionLocal
from app.modules.ai.provider import get_ai_provider
from app.modules.knowledge.service import retrieve_citations
from app.modules.knowledge.hybrid_retrieval import hybrid_retrieve_citations
from app.modules.safety_utils import build_safety_note


async def stream_rag_query(payload: RagQueryRequest) -> AsyncGenerator[str, None]:
    """
    流式RAG查询

    返回格式：Server-Sent Events (SSE)
    每行格式：data: {json}\n\n
    """
    try:
        # 1. 发送开始信号
        yield f"data: {json.dumps({'type': 'start', 'message': '开始检索知识库...'}, ensure_ascii=False)}\n\n"

        # 2. 组合查询文本
        combined_text = " ".join(
            part.strip()
            for part in [
                payload.clinical_question,
                payload.patient_context,
                payload.special_population,
            ]
            if part.strip()
        )

        # 3. 检索证据
        yield f"data: {json.dumps({'type': 'progress', 'message': '正在使用混合检索（向量+关键词）...'}, ensure_ascii=False)}\n\n"

        with SessionLocal() as session:
            citations = hybrid_retrieve_citations(
                session=session,
                query_text=combined_text,
                special_population=payload.special_population,
                top_k=settings.rag_top_k,
            )

        # 4. 发送检索结果
        matched_topics = extract_topics(citations)
        citations_data = [citation.model_dump() for citation in citations]

        yield f"data: {json.dumps({'type': 'citations', 'count': len(citations), 'topics': matched_topics, 'citations': citations_data}, ensure_ascii=False)}\n\n"

        # 5. 生成摘要
        if citations:
            topic_text = "、".join(matched_topics) if matched_topics else "当前临床问题"
            summary = (
                f"当前已检索到与该问题相关的知识证据，重点聚焦于{topic_text}。"
                "建议结合证据片段、生命体征与医生现场评估综合判断，不要把系统结果单独视为诊断结论。"
            )
            status = "ok"
        else:
            summary = (
                "当前未从知识库中检索到足够匹配的证据。"
                "建议继续补充生命体征、病程与关键病史，并由医生结合面诊进一步判断。"
            )
            status = "insufficient_evidence"

        yield f"data: {json.dumps({'type': 'summary', 'status': status, 'summary': summary}, ensure_ascii=False)}\n\n"

        # 6. 流式生成grounded answer
        yield f"data: {json.dumps({'type': 'answer_start', 'message': '正在生成依据摘要...'}, ensure_ascii=False)}\n\n"

        provider = get_ai_provider()

        # 检查是否支持流式输出
        if hasattr(provider, 'stream_grounded_answer'):
            # 使用流式生成
            async for chunk in provider.stream_grounded_answer(
                clinical_question=payload.clinical_question,
                patient_context=payload.patient_context,
                special_population=payload.special_population,
                citations=citations_data,
            ):
                yield f"data: {json.dumps({'type': 'answer_chunk', 'content': chunk}, ensure_ascii=False)}\n\n"
        else:
            # 降级到非流式
            grounded_answer_result = provider.generate_grounded_answer(
                clinical_question=payload.clinical_question,
                patient_context=payload.patient_context,
                special_population=payload.special_population,
                citations=citations_data,
            )

            # 模拟流式输出（按句子分割）
            sentences = grounded_answer_result.answer.split('。')
            for sentence in sentences:
                if sentence.strip():
                    yield f"data: {json.dumps({'type': 'answer_chunk', 'content': sentence + '。'}, ensure_ascii=False)}\n\n"

        # 7. 生成安全提示
        safety_note = build_safety_note(combined_text, payload.special_population, bool(citations))

        yield f"data: {json.dumps({'type': 'safety_note', 'content': safety_note}, ensure_ascii=False)}\n\n"

        # 8. 发送完成信号
        yield f"data: {json.dumps({'type': 'done', 'message': '检索完成'}, ensure_ascii=False)}\n\n"

    except Exception as e:
        # 发送错误信息
        yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"


def extract_topics(citations) -> list[str]:
    """提取主题列表"""
    topics: list[str] = []
    for citation in citations:
        if citation.topic and citation.topic not in topics:
            topics.append(citation.topic)
    return topics
