from __future__ import annotations

from app.api.schemas.diagnostic_card import (
    DiagnosticCandidate,
    DiagnosticCardRequest,
    DiagnosticCardResponse,
)
from app.api.schemas.rag import RagCitation, RagQueryResponse
from app.api.schemas.risk_review import RiskReviewRequest
from app.modules.ai.provider import get_ai_provider
from app.modules.rag.service import query_guideline_evidence
from app.modules.risk_review.service import RiskReviewProfile, evaluate_risk_review_outcome
from app.modules.safety_utils import detect_present_keywords

TOPIC_TO_CHECKS: dict[str, list[str]] = {
    "首诊红旗信号": ["复核血压、心率、血氧等生命体征", "结合胸痛特点补充问诊并尽快完成心电图评估"],
    "风险分层": ["复核血氧、呼吸频率与体温", "结合病程与伴随症状判断是否需要进一步影像或上级评估"],
    "持续高热与精神状态观察": ["观察精神状态、补液情况与退热后反应", "补充高热持续时间、惊厥史与感染相关线索"],
    "孕期呼吸系统症状": ["复核孕周、血氧、呼吸频率与产科相关风险", "必要时联合产科或上级医院进一步评估"],
    "呕血与便血处理边界": ["优先评估循环稳定性与出血量", "结合伴随症状判断是否进入紧急处理与转诊路径"],
}

TOPIC_TO_DISPOSITION: dict[str, list[str]] = {
    "首诊红旗信号": ["优先识别是否存在急危重症信号", "在医生复核下尽快明确是否需要紧急转诊"],
    "风险分层": ["优先判断是否存在呼吸衰竭或低氧风险", "若症状进行性加重，应尽快升级评估"],
    "持续高热与精神状态观察": ["先完成高危表现筛查，再决定是否继续普通门诊观察", "若伴意识改变、抽搐或高热不缓解，应尽快转诊"],
    "孕期呼吸系统症状": ["采用更保守策略处理当前问题", "必要时尽早联合产科或上级医院评估"],
    "呕血与便血处理边界": ["优先进入紧急评估流程，而不是仅在普通门诊继续观察", "根据稳定性尽快决定是否转诊"],
}

SYMPTOM_LABELS = [
    ("胸痛", "胸痛"),
    ("胸闷", "胸闷"),
    ("出汗", "出汗"),
    ("呼吸困难", "呼吸困难"),
    ("气促", "气促"),
    ("咳嗽", "咳嗽"),
    ("持续高热", "持续高热"),
    ("发热", "发热"),
    ("抽搐", "抽搐"),
    ("意识改变", "意识障碍/精神状态改变"),
    ("呕血", "呕血"),
    ("便血", "便血"),
    ("黑便", "黑便"),
    ("血氧", "血氧/氧合信息"),
    ("SpO2", "血氧/氧合信息"),
]



def generate_diagnostic_card(payload: DiagnosticCardRequest) -> DiagnosticCardResponse:
    evidence = resolve_evidence(payload)
    risk_outcome = evaluate_risk_review_outcome(
        RiskReviewRequest(
            chief_complaint=payload.clinical_question,
            present_illness=payload.patient_context,
            special_population=payload.special_population,
        )
    )

    symptoms_and_signs = extract_symptoms_and_signs(payload, evidence.matched_topics)
    recommended_checks = build_recommended_checks(evidence.matched_topics, payload.special_population, risk_outcome.profile)
    initial_disposition = build_initial_disposition(evidence.matched_topics, payload.special_population, risk_outcome.profile)

    if evidence.status == "insufficient_evidence":
        return DiagnosticCardResponse(
            status="insufficient_evidence",
            chief_complaint_summary=build_chief_complaint_summary(payload),
            symptoms_and_signs=symptoms_and_signs,
            risk_level=risk_outcome.response.risk_level,
            suspected_conditions_top3=[],
            recommended_checks=[
                "先补充更明确的症状、病程、生命体征或特殊人群信息后再检索。",
                "由医生结合面诊与基础检查决定下一步评估方向。",
            ],
            initial_disposition=[
                "当前证据不足，不建议把系统结果单独作为辅助诊断依据。",
                "优先补充关键信息，并由医生完成进一步判断。",
            ],
            immediate_referral=risk_outcome.immediate_referral,
            references=evidence.citations,
            safety_note=evidence.safety_note,
            answer_model=evidence.answer_model,
            used_model_fallback=evidence.used_model_fallback,
        )

    ai_provider = get_ai_provider()
    ai_card = ai_provider.generate_structured_diagnostic_card(
        clinical_question=payload.clinical_question,
        patient_context=payload.patient_context,
        special_population=payload.special_population,
        citations=[citation.model_dump() for citation in evidence.citations],
    )

    ai_candidates = [
        DiagnosticCandidate(
            name=item["name"],
            reason=item["reason"],
            source_refs=[int(r) for r in item.get("source_refs", []) if isinstance(r, (int, float))],
        )
        for item in ai_card.suspected_conditions_top3
        if item["name"]
    ]

    return DiagnosticCardResponse(
        status="ok",
        chief_complaint_summary=ai_card.chief_complaint_summary or build_chief_complaint_summary(payload),
        symptoms_and_signs=ai_card.symptoms_and_signs or symptoms_and_signs,
        risk_level=risk_outcome.response.risk_level,
        suspected_conditions_top3=ai_candidates,
        recommended_checks=ai_card.recommended_checks or recommended_checks,
        recommended_checks_refs=ai_card.recommended_checks_refs,
        initial_disposition=ai_card.initial_disposition or initial_disposition,
        initial_disposition_refs=ai_card.initial_disposition_refs,
        immediate_referral=risk_outcome.immediate_referral,
        references=evidence.citations,
        safety_note=evidence.safety_note,
        answer_model=ai_card.model_name,
        used_model_fallback=ai_card.used_fallback,
    )


def resolve_evidence(payload: DiagnosticCardRequest) -> RagQueryResponse:
    if payload.evidence_context is not None:
        return RagQueryResponse(
            status=payload.evidence_context.status,
            summary="",
            grounded_answer="",
            answer_model=payload.evidence_context.answer_model,
            used_model_fallback=payload.evidence_context.used_model_fallback,
            matched_topics=payload.evidence_context.matched_topics,
            citations=[RagCitation.model_validate(citation.model_dump()) for citation in payload.evidence_context.citations],
            safety_note=payload.evidence_context.safety_note,
        )

    return query_guideline_evidence(payload)



def build_chief_complaint_summary(payload: DiagnosticCardRequest) -> str:
    question = payload.clinical_question.strip()
    context = payload.patient_context.strip()

    if question and context:
        return f"当前主诉聚焦于：{question}。结合补充上下文：{context}。"

    if question:
        return f"当前主诉聚焦于：{question}。"

    return "当前主诉信息仍较有限，建议继续补充症状、病程与生命体征。"



def extract_symptoms_and_signs(payload: DiagnosticCardRequest, matched_topics: list[str]) -> list[str]:
    source_text = " ".join(
        part.strip()
        for part in [payload.clinical_question, payload.patient_context, payload.special_population]
        if part.strip()
    )

    detected = [display for keyword, display in SYMPTOM_LABELS if detect_present_keywords(source_text, (keyword,))]

    if payload.special_population:
        detected.append(f"特殊人群：{payload.special_population}")

    if not detected and matched_topics:
        detected.append(f"已命中相关主题：{'、'.join(matched_topics)}")

    return list(dict.fromkeys(detected))



def build_recommended_checks(
    matched_topics: list[str], special_population: str, risk_profile: RiskReviewProfile
) -> list[str]:
    checks: list[str] = []

    for topic in matched_topics:
        checks.extend(TOPIC_TO_CHECKS.get(topic, []))

    if risk_profile.moderate_risk_flags and not risk_profile.high_risk_flags:
        checks.append("建议优先补充生命体征、症状演变时间轴与伴随症状，以便医生完成进一步风险分层。")

    if special_population:
        checks.append(f"当前患者属于{special_population}，建议在医生评估下采用更保守的检查与转诊策略。")

    if not checks:
        checks.append("优先补充生命体征、症状演变与关键病史。")

    return list(dict.fromkeys(checks))[:4]



def build_initial_disposition(
    matched_topics: list[str], special_population: str, risk_profile: RiskReviewProfile
) -> list[str]:
    disposition: list[str] = []

    for topic in matched_topics:
        disposition.extend(TOPIC_TO_DISPOSITION.get(topic, []))

    if risk_profile.high_risk_flags:
        disposition.insert(0, "当前存在潜在高危线索，应优先由医生完成急危重症筛查与转诊判断。")
    elif risk_profile.moderate_risk_flags:
        disposition.insert(0, "当前存在需要重点复核的风险线索，建议尽快完成生命体征补充与医生复核。")

    if special_population:
        disposition.append("特殊人群场景下应降低继续普通观察的阈值，并优先寻求医生复核。")

    if not disposition:
        disposition.append("当前建议继续补充信息，并由医生结合面诊完成下一步处置判断。")

    return list(dict.fromkeys(disposition))[:4]
