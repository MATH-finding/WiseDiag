from __future__ import annotations

from dataclasses import dataclass

from app.api.schemas.diagnostic_card import ImmediateReferral
from app.api.schemas.risk_review import (
    RiskReviewRequest,
    RiskReviewResponse,
    RiskRuleTrace,
    RiskVitalsSummary,
)
from app.modules.ai.provider import get_ai_provider
from app.modules.safety_utils import (
    RED_FLAG_KEYWORDS,
    KeywordSignal,
    VitalSignsSnapshot,
    build_safety_note,
    detect_progression_markers,
    detect_recovery_markers,
    inspect_keyword_states,
    parse_vital_signs,
)

HIGH_RISK_KEYWORDS = tuple(RED_FLAG_KEYWORDS)
MODERATE_RISK_KEYWORDS = (
    "胸闷",
    "出汗",
    "咳嗽",
    "发热",
    "黑便",
    "血氧",
    "SpO2",
)

HIGH_RISK_BASE_WEIGHTS = {
    "胸痛": 4,
    "呼吸困难": 4,
    "气促": 4,
    "意识障碍": 5,
    "抽搐": 5,
    "呕血": 4,
    "便血": 4,
    "持续高热": 3,
}
MODERATE_RISK_BASE_WEIGHTS = {
    "胸闷": 2,
    "出汗": 1,
    "咳嗽": 1,
    "发热": 2,
    "黑便": 2,
    "血氧": 2,
    "SpO2": 2,
}


@dataclass(frozen=True)
class ClassifiedKeywordSignals:
    active: list[KeywordSignal]
    worsening: list[KeywordSignal]
    negated: list[KeywordSignal]
    resolved: list[KeywordSignal]
    historical: list[KeywordSignal]


@dataclass(frozen=True)
class RiskReviewProfile:
    high_risk_flags: list[str]
    moderate_risk_flags: list[str]
    active_moderate_risk_flags: list[str]
    recovery_markers: list[str]
    progression_markers: list[str]
    is_special_population: bool
    special_population_label: str
    risk_code: str
    risk_score: int
    disposition_level: str
    risk_summary: str
    rule_traces: list[RiskRuleTrace]
    vitals: VitalSignsSnapshot
    followup_priorities: list[str]
    detected_flags: list[str]
    high_risk_signals: ClassifiedKeywordSignals
    moderate_risk_signals: ClassifiedKeywordSignals


@dataclass(frozen=True)
class RiskReviewOutcome:
    response: RiskReviewResponse
    immediate_referral: ImmediateReferral
    profile: RiskReviewProfile


def build_risk_review_text(payload: RiskReviewRequest) -> str:
    return " ".join(
        part.strip()
        for part in [
            payload.chief_complaint,
            payload.present_illness,
            payload.vital_signs,
            payload.special_population,
            payload.past_history,
            payload.allergy_history,
            payload.medication_history,
        ]
        if part.strip()
    )


def analyze_risk_profile(combined_text: str, special_population: str) -> RiskReviewProfile:
    high_risk_signals = classify_keyword_signals(combined_text, HIGH_RISK_KEYWORDS)
    moderate_risk_signals = classify_keyword_signals(combined_text, MODERATE_RISK_KEYWORDS)
    recovery_markers = list(dict.fromkeys(detect_recovery_markers(combined_text)))
    progression_markers = list(dict.fromkeys(detect_progression_markers(combined_text)))
    is_special_population = bool(special_population.strip())
    special_population_label = special_population.strip()
    vitals = parse_vital_signs(combined_text)

    rule_traces: list[RiskRuleTrace] = []
    score = 0

    # 提取活动性症状
    active_high_signals = dedupe_signals(high_risk_signals.active + high_risk_signals.worsening)
    active_moderate_signals = dedupe_signals(moderate_risk_signals.active + moderate_risk_signals.worsening)

    # 症状组合加权：心肺症状组合
    cardiopulmonary_symptoms = [s for s in active_high_signals if s.keyword in ["胸痛", "呼吸困难", "气促"]]
    if len(cardiopulmonary_symptoms) >= 2:
        combo_weight = 3
        score += combo_weight
        rule_traces.append(
            RiskRuleTrace(
                label=f"心肺症状组合：{'、'.join(s.keyword for s in cardiopulmonary_symptoms)}",
                category="symptom_combo",
                matched_text="；".join(s.matched_text for s in cardiopulmonary_symptoms),
                effect="raise",
                weight=combo_weight,
                reason="多个心肺症状同时出现，提示可能存在急性心肺事件，应优先评估。",
            )
        )

    # 高危症状评分
    for signal in active_high_signals:
        weight = HIGH_RISK_BASE_WEIGHTS.get(signal.keyword, 3)
        effect = "raise"
        label = f"高危症状：{signal.keyword}"
        if signal.state == "worsening":
            weight += 1
            label = f"高危症状加重：{signal.keyword}"
        score += weight
        rule_traces.append(
            RiskRuleTrace(
                label=label,
                category="symptom",
                matched_text=signal.matched_text,
                effect=effect,
                weight=weight,
                reason="当前描述中存在活动性高危线索，应优先提高风险等级。",
            )
        )

    # 中危症状评分
    for signal in active_moderate_signals:
        weight = MODERATE_RISK_BASE_WEIGHTS.get(signal.keyword, 1)
        label = f"重点复核症状：{signal.keyword}"
        if signal.state == "worsening":
            weight += 1
            label = f"重点复核症状加重：{signal.keyword}"
        score += weight
        rule_traces.append(
            RiskRuleTrace(
                label=label,
                category="symptom",
                matched_text=signal.matched_text,
                effect="raise",
                weight=weight,
                reason="当前症状仍需重点复核，建议补充病程和体征。",
            )
        )

    # 排除症状
    for signal in dedupe_signals(high_risk_signals.negated + moderate_risk_signals.negated):
        rule_traces.append(
            RiskRuleTrace(
                label=f"已排除：{signal.keyword}",
                category="modifier",
                matched_text=signal.matched_text,
                effect="exclude",
                weight=0,
                reason="文本中存在明确否定表述，该症状不计入当前活动性风险。",
            )
        )

    # 恢复线索
    for signal in dedupe_signals(high_risk_signals.resolved + moderate_risk_signals.resolved):
        score -= 1
        rule_traces.append(
            RiskRuleTrace(
                label=f"恢复线索：{signal.keyword}",
                category="modifier",
                matched_text=signal.matched_text,
                effect="lower",
                weight=-1,
                reason="症状出现恢复或缓解表述，可适度下调当前活动性风险。",
            )
        )

    # 既往病程线索
    for signal in dedupe_signals(high_risk_signals.historical + moderate_risk_signals.historical):
        rule_traces.append(
            RiskRuleTrace(
                label=f"既往病程线索：{signal.keyword}",
                category="modifier",
                matched_text=signal.matched_text,
                effect="observe",
                weight=0,
                reason="症状更接近既往或近期病程描述，保留参考但不直接视为当前活动性。",
            )
        )

    # 病程加重/反复
    if progression_markers:
        score += 1
        rule_traces.append(
            RiskRuleTrace(
                label="病程加重/反复",
                category="modifier",
                matched_text="、".join(progression_markers),
                effect="raise",
                weight=1,
                reason="存在进行性加重、持续或反复线索，应提高当前处置警觉。",
            )
        )

    # 特殊人群
    if is_special_population:
        score += 1
        rule_traces.append(
            RiskRuleTrace(
                label=f"特殊人群：{special_population_label}",
                category="special_population",
                matched_text=special_population_label,
                effect="raise",
                weight=1,
                reason="特殊人群场景下应采用更谨慎的评估阈值。",
            )
        )

    # 生命体征评估
    if vitals.severe_abnormality:
        score += 4
        rule_traces.append(
            RiskRuleTrace(
                label="生命体征明显异常",
                category="vitals",
                matched_text="；".join(vitals.abnormal_items),
                effect="raise",
                weight=4,
                reason="生命体征提示存在明显危险信号，应优先完成紧急评估。",
            )
        )
    elif vitals.moderate_abnormality:
        score += 2
        rule_traces.append(
            RiskRuleTrace(
                label="生命体征需重点复核",
                category="vitals",
                matched_text="；".join(vitals.abnormal_items),
                effect="raise",
                weight=2,
                reason="生命体征存在需要尽快复测与复核的异常。",
            )
        )

    score = max(score, 0)
    active_high = extract_flag_names(high_risk_signals.active + high_risk_signals.worsening)
    moderate_present = extract_flag_names(
        moderate_risk_signals.active
        + moderate_risk_signals.worsening
        + moderate_risk_signals.resolved
        + moderate_risk_signals.historical
    )
    active_moderate = extract_flag_names(moderate_risk_signals.active + moderate_risk_signals.worsening)
    detected_flags = extract_flag_names(
        high_risk_signals.active
        + high_risk_signals.worsening
        + moderate_risk_signals.active
        + moderate_risk_signals.worsening
    )

    risk_code, disposition_level = resolve_risk_code(
        score=score,
        active_high=active_high,
        active_moderate=active_moderate,
        is_special_population=is_special_population,
        vitals=vitals,
    )
    risk_summary = build_risk_summary(risk_code, active_high, active_moderate, vitals, special_population_label)
    followup_priorities = build_followup_priorities(active_high, active_moderate, vitals, progression_markers, special_population_label)

    return RiskReviewProfile(
        high_risk_flags=active_high,
        moderate_risk_flags=moderate_present,
        active_moderate_risk_flags=active_moderate,
        recovery_markers=recovery_markers,
        progression_markers=progression_markers,
        is_special_population=is_special_population,
        special_population_label=special_population_label,
        risk_code=risk_code,
        risk_score=score,
        disposition_level=disposition_level,
        risk_summary=risk_summary,
        rule_traces=rule_traces,
        vitals=vitals,
        followup_priorities=followup_priorities,
        detected_flags=detected_flags,
        high_risk_signals=high_risk_signals,
        moderate_risk_signals=moderate_risk_signals,
    )


def build_risk_level(profile: RiskReviewProfile) -> str:
    if profile.risk_code == "high":
        return "高风险优先评估"
    if profile.risk_code == "medium_high":
        return "中高风险谨慎评估"
    if profile.risk_code == "medium":
        return "中风险建议医生复核"
    if profile.risk_code == "low":
        return "常规问诊继续"
    return "信息不足待补充"


def build_immediate_referral(special_population: str, profile: RiskReviewProfile) -> ImmediateReferral:
    cleaned_special_population = special_population.strip()

    if profile.disposition_level == "immediate_referral":
        reason = profile.risk_summary or "当前存在高危活动性线索，建议优先完成急诊评估或转诊。"
        return ImmediateReferral(recommended=True, reason=reason)

    if profile.disposition_level == "urgent_review":
        reason = (
            profile.vitals.triage_hint
            or profile.risk_summary
            or "当前存在需要尽快复核的风险线索，建议尽快补充生命体征并由医生决定是否升级评估。"
        )
        return ImmediateReferral(recommended=False, reason=reason)

    if cleaned_special_population:
        return ImmediateReferral(
            recommended=False,
            reason=f"当前患者属于{cleaned_special_population}，建议保持更保守的观察与升级评估阈值。",
        )

    return ImmediateReferral(
        recommended=False,
        reason=profile.risk_summary or "当前未见明确立即转诊信号，仍需结合病程与生命体征持续判断。",
    )


def build_referral_suggestion(profile: RiskReviewProfile, immediate_referral: ImmediateReferral) -> str:
    if profile.disposition_level == "immediate_referral":
        return "当前存在高危活动性线索，建议优先进入风险预警 / 转诊链路，并尽快由医生进一步评估。"

    if profile.disposition_level == "urgent_review":
        return "当前存在需要尽快复核的风险线索，建议优先补充生命体征、关键病程并由医生决定是否升级评估。"

    if profile.disposition_level == "close_observation":
        return "当前建议继续补充病程与生命体征，并在医生观察下谨慎判断是否需要进一步升级处理。"

    return immediate_referral.reason


def evaluate_risk_review(payload: RiskReviewRequest) -> RiskReviewResponse:
    return evaluate_risk_review_outcome(payload).response


def evaluate_risk_review_outcome(payload: RiskReviewRequest) -> RiskReviewOutcome:
    combined_text = build_risk_review_text(payload)
    profile = analyze_risk_profile(combined_text, payload.special_population)
    immediate_referral = build_immediate_referral(payload.special_population, profile)

    rule_based_suggestion = build_referral_suggestion(profile, immediate_referral)
    rule_based_safety_note = build_safety_note(
        combined_text,
        payload.special_population,
        has_evidence=False,
        recovery_markers=profile.recovery_markers,
    )

    needs_llm = bool(
        profile.high_risk_flags
        or profile.active_moderate_risk_flags
        or profile.is_special_population
        or payload.past_history.strip()
        or payload.allergy_history.strip()
        or payload.medication_history.strip()
    )

    referral_suggestion = rule_based_suggestion
    safety_note = rule_based_safety_note

    if needs_llm:
        try:
            patient_context_parts = []
            if payload.present_illness.strip():
                patient_context_parts.append(f"现病史：{payload.present_illness.strip()}")
            if payload.past_history.strip():
                patient_context_parts.append(f"既往史：{payload.past_history.strip()}")
            if payload.allergy_history.strip():
                patient_context_parts.append(f"过敏史：{payload.allergy_history.strip()}")
            if payload.medication_history.strip():
                patient_context_parts.append(f"用药史：{payload.medication_history.strip()}")
            if payload.vital_signs.strip():
                patient_context_parts.append(f"生命体征：{payload.vital_signs.strip()}")

            risk_summary = "、".join(profile.detected_flags) or "无明确高危关键词"
            citations = [
                {
                    "source_title": "风险筛查规则",
                    "section_title": "关键词匹配与体征分层",
                    "snippet": f"命中风险线索：{risk_summary}；风险等级：{build_risk_level(profile)}",
                    "relevance_reason": "直接命中",
                }
            ]

            ai_result = get_ai_provider().generate_grounded_answer(
                clinical_question=f"患者主诉：{payload.chief_complaint}。请结合患者个人史，给出个性化风险提示和重点追问建议（2-3句）。",
                patient_context="\n".join(patient_context_parts),
                special_population=payload.special_population,
                citations=citations,
            )
            if not ai_result.used_fallback:
                referral_suggestion = ai_result.answer
                # 保留 safety_note，提供额外的安全提示
        except Exception:
            pass

    response = RiskReviewResponse(
        risk_level=build_risk_level(profile),
        detected_flags=profile.detected_flags,
        is_special_population=profile.is_special_population,
        referral_suggestion=referral_suggestion,
        safety_note=safety_note,
        risk_code=profile.risk_code,
        risk_score=profile.risk_score,
        risk_summary=profile.risk_summary,
        disposition_level=profile.disposition_level,
        rule_traces=profile.rule_traces,
        vitals_summary=to_risk_vitals_summary(profile.vitals),
        followup_priorities=profile.followup_priorities,
        special_population_label=profile.special_population_label,
    )

    return RiskReviewOutcome(
        response=response,
        immediate_referral=immediate_referral,
        profile=profile,
    )


def classify_keyword_signals(text: str, keywords: tuple[str, ...]) -> ClassifiedKeywordSignals:
    all_signals = inspect_keyword_states(text, keywords)
    return ClassifiedKeywordSignals(
        active=[signal for signal in all_signals if signal.state == "active"],
        worsening=[signal for signal in all_signals if signal.state == "worsening"],
        negated=[signal for signal in all_signals if signal.state == "negated"],
        resolved=[signal for signal in all_signals if signal.state == "resolved"],
        historical=[signal for signal in all_signals if signal.state == "historical"],
    )


def dedupe_signals(signals: list[KeywordSignal]) -> list[KeywordSignal]:
    deduped: list[KeywordSignal] = []
    seen: set[tuple[str, str, str]] = set()
    for signal in signals:
        key = (signal.keyword, signal.matched_text, signal.state)
        if key in seen:
            continue
        seen.add(key)
        deduped.append(signal)
    return deduped


def extract_flag_names(signals: list[KeywordSignal]) -> list[str]:
    return list(dict.fromkeys(signal.keyword for signal in dedupe_signals(signals)))


def resolve_risk_code(
    *,
    score: int,
    active_high: list[str],
    active_moderate: list[str],
    is_special_population: bool,
    vitals: VitalSignsSnapshot,
) -> tuple[str, str]:
    # 高危症状组合：多个高危症状同时出现，风险显著升高
    has_multiple_high_risk = len(active_high) >= 2
    has_cardiopulmonary_combo = any(
        kw in active_high for kw in ["胸痛", "呼吸困难", "气促"]
    ) and len(active_high) >= 2
    has_neurological_risk = any(kw in active_high for kw in ["意识障碍", "抽搐"])
    has_bleeding_risk = any(kw in active_high for kw in ["呕血", "便血"])

    # 生命体征 + 症状联合判断
    if vitals.severe_abnormality and (active_high or active_moderate):
        return "high", "immediate_referral"

    # 神经系统或出血症状 → 立即转诊
    if has_neurological_risk or has_bleeding_risk:
        return "high", "immediate_referral"

    # 心肺症状组合 → 立即转诊
    if has_cardiopulmonary_combo:
        return "high", "immediate_referral"

    # 单一高危症状
    if active_high:
        return "high", "immediate_referral"

    # 生命体征严重异常
    if vitals.severe_abnormality:
        return "high", "immediate_referral"

    # 特殊人群 + 中度体征异常 → 紧急复核
    if is_special_population and vitals.moderate_abnormality:
        return "medium_high", "urgent_review"

    # 多个中危症状 + 特殊人群 → 紧急复核
    if len(active_moderate) >= 2 and is_special_population:
        return "medium_high", "urgent_review"

    # 评分阈值判断（保留原有逻辑）
    if score >= 5:
        return "medium_high", "urgent_review"

    # 中危症状或中度体征异常或特殊人群
    if active_moderate or vitals.moderate_abnormality or is_special_population:
        return "medium", "close_observation"

    # 有轻微风险线索
    if score > 0:
        return "low", "routine"

    return "unknown", "routine"


def build_risk_summary(
    risk_code: str,
    active_high: list[str],
    active_moderate: list[str],
    vitals: VitalSignsSnapshot,
    special_population_label: str,
) -> str:
    parts: list[str] = []
    if active_high:
        parts.append(f"当前存在活动性高危线索：{'、'.join(active_high)}")
    elif active_moderate:
        parts.append(f"当前需重点复核的线索包括：{'、'.join(active_moderate)}")

    if vitals.abnormal_items:
        parts.append(f"生命体征提示：{'；'.join(vitals.abnormal_items)}")

    if special_population_label:
        parts.append(f"患者属于{special_population_label}，评估阈值应更保守")

    if not parts:
        return "当前信息仍有限，建议继续补充病史、病程和生命体征后再判断。"

    prefix = {
        "high": "建议优先转诊或急诊评估。",
        "medium_high": "建议尽快由医生复核并评估是否升级处理。",
        "medium": "建议补充生命体征并完成医生复核。",
        "low": "目前可继续常规问诊，但仍需结合病程变化观察。",
        "unknown": "当前暂不宜下结论。",
    }[risk_code]
    return prefix + " " + "；".join(parts) + "。"


def build_followup_priorities(
    active_high: list[str],
    active_moderate: list[str],
    vitals: VitalSignsSnapshot,
    progression_markers: list[str],
    special_population_label: str,
) -> list[str]:
    items: list[str] = []
    if active_high:
        items.append(f"请立即确认 {'、'.join(active_high)} 是否仍在持续或进行性加重。")
    if vitals.parsed:
        items.append("请确认生命体征是否为本次发作时实时测得，并尽快完成复测。")
    else:
        items.append("请尽快补充血压、心率、体温、血氧等生命体征。")
    if progression_markers:
        items.append("请补充症状是否持续、反复或短时间内明显加重。")
    if active_moderate:
        items.append(f"请继续追问 {'、'.join(active_moderate)} 的起病时间、伴随症状和缓解情况。")
    if special_population_label:
        items.append(f"请结合{special_population_label}场景补充更保守的危险信号筛查。")
    return list(dict.fromkeys(items))[:4]


def to_risk_vitals_summary(vitals: VitalSignsSnapshot) -> RiskVitalsSummary:
    return RiskVitalsSummary(
        parsed=vitals.parsed,
        spo2=vitals.spo2,
        systolic_bp=vitals.systolic_bp,
        diastolic_bp=vitals.diastolic_bp,
        heart_rate=vitals.heart_rate,
        temperature=vitals.temperature,
        abnormal_items=list(vitals.abnormal_items),
        triage_hint=vitals.triage_hint,
        severe_abnormality=vitals.severe_abnormality,
        moderate_abnormality=vitals.moderate_abnormality,
    )
