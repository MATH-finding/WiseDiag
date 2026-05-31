from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass

NEGATION_PREFIXES = (
    "无",
    "没有",
    "否认",
    "未见",
    "不伴",
    "未诉",
    "未出现",
    "并无",
    "未发现",
    "未再出现",
)
NEGATION_WINDOW = 8
STRONG_RESOLUTION_HINT_KEYWORDS = (
    "已恢复",
    "已经恢复",
    "已缓解",
    "症状消失",
    "已退热",
    "未再发作",
)
MILD_RESOLUTION_HINT_KEYWORDS = (
    "好转",
    "缓解",
    "改善",
    "减轻",
    "退热",
)
RESOLUTION_HINT_KEYWORDS = STRONG_RESOLUTION_HINT_KEYWORDS + MILD_RESOLUTION_HINT_KEYWORDS
RESOLUTION_WINDOW = 18
WORSENING_HINT_KEYWORDS = (
    "进行性加重",
    "持续",
    "反复",
    "再次",
    "再发",
    "加剧",
    "恶化",
    "加重",
)
HISTORICAL_HINT_KEYWORDS = (
    "既往",
    "曾",
    "曾经",
    "既往有",
    "之前",
    "以往",
    "昨日",
    "昨晚",
    "平素",
)
SEGMENT_SPLIT_RE = re.compile(r"[，,。！？!?；;\n]+")

RED_FLAG_KEYWORDS = (
    "胸痛",
    "呼吸困难",
    "气促",
    "意识障碍",
    "抽搐",
    "呕血",
    "便血",
    "持续高热",
)

SPO2_PATTERNS = (
    re.compile(r"(?:spo2|spo₂|血氧(?:饱和度)?)[^\d]{0,4}(\d{2,3}(?:\.\d+)?)\s*%?", re.IGNORECASE),
)
BP_PATTERNS = (
    re.compile(r"(?:bp|血压)[^\d]{0,4}(\d{2,3})\s*/\s*(\d{2,3})", re.IGNORECASE),
)
HR_PATTERNS = (
    re.compile(r"(?:心率|脉搏|hr)[^\d]{0,4}(\d{2,3})", re.IGNORECASE),
    re.compile(r"(?:^|[\s，,;；])P[^\d]{0,4}(\d{2,3})(?:\D|$)", re.IGNORECASE),
)
TEMP_PATTERNS = (
    re.compile(r"(?:体温)[^\d]{0,4}(\d{2}(?:\.\d+)?)\s*(?:℃|°c|度)?", re.IGNORECASE),
    re.compile(r"(?:^|[\s，,;；])T[^\d]{0,4}(\d{2}(?:\.\d+)?)\s*(?:℃|°c|度)?", re.IGNORECASE),
)


@dataclass(frozen=True)
class KeywordSignal:
    keyword: str
    matched_text: str
    state: str


@dataclass(frozen=True)
class VitalSignsSnapshot:
    parsed: bool = False
    spo2: float | None = None
    systolic_bp: int | None = None
    diastolic_bp: int | None = None
    heart_rate: int | None = None
    temperature: float | None = None
    abnormal_items: tuple[str, ...] = ()
    triage_hint: str = ""
    severe_abnormality: bool = False
    moderate_abnormality: bool = False


def split_text_segments(text: str) -> list[str]:
    sanitized = re.sub(r"[\t\r]+", " ", text)
    return [segment.strip() for segment in SEGMENT_SPLIT_RE.split(sanitized) if segment.strip()]


def has_positive_keyword(text: str, keyword: str) -> bool:
    return any(signal.keyword == keyword and signal.state != "negated" for signal in inspect_keyword_states(text, (keyword,)))


def has_active_keyword(text: str, keyword: str) -> bool:
    return any(signal.keyword == keyword and signal.state in {"active", "worsening"} for signal in inspect_keyword_states(text, (keyword,)))


def detect_present_keywords(text: str, keywords: Iterable[str]) -> list[str]:
    present = [signal.keyword for signal in inspect_keyword_states(text, keywords) if signal.state != "negated"]
    return list(dict.fromkeys(present))


def detect_active_keywords(text: str, keywords: Iterable[str]) -> list[str]:
    active = [signal.keyword for signal in inspect_keyword_states(text, keywords) if signal.state in {"active", "worsening"}]
    return list(dict.fromkeys(active))


def detect_recovery_markers(text: str) -> list[str]:
    return [marker for marker in RESOLUTION_HINT_KEYWORDS if marker in text]


def detect_progression_markers(text: str) -> list[str]:
    return [marker for marker in WORSENING_HINT_KEYWORDS if marker in text]


def inspect_keyword_states(text: str, keywords: Iterable[str]) -> list[KeywordSignal]:
    signals: list[KeywordSignal] = []
    segments = split_text_segments(text)

    for segment in segments:
        for keyword in keywords:
            search_start = 0
            while True:
                index = segment.find(keyword, search_start)
                if index == -1:
                    break

                signals.append(
                    KeywordSignal(
                        keyword=keyword,
                        matched_text=segment,
                        state=determine_keyword_state(segment, keyword, index),
                    )
                )
                search_start = index + len(keyword)

    return signals


def determine_keyword_state(segment: str, keyword: str, index: int) -> str:
    prefix_window = segment[max(0, index - NEGATION_WINDOW) : index]
    prefix_text = segment[:index]
    suffix_window = segment[index + len(keyword) : index + len(keyword) + RESOLUTION_WINDOW]
    suffix_text = segment[index + len(keyword) :]

    if contains_marker(prefix_window, NEGATION_PREFIXES) or contains_marker(prefix_text, NEGATION_PREFIXES):
        return "negated"

    if contains_marker(suffix_text, WORSENING_HINT_KEYWORDS) or contains_marker(prefix_text, WORSENING_HINT_KEYWORDS):
        return "worsening"

    if contains_marker(suffix_window, STRONG_RESOLUTION_HINT_KEYWORDS) or contains_marker(
        suffix_text, STRONG_RESOLUTION_HINT_KEYWORDS
    ):
        return "resolved"

    if contains_marker(suffix_window, MILD_RESOLUTION_HINT_KEYWORDS) or contains_marker(
        suffix_text, MILD_RESOLUTION_HINT_KEYWORDS
    ):
        return "resolved"

    if contains_marker(prefix_text, HISTORICAL_HINT_KEYWORDS):
        return "historical"

    return "active"


def parse_vital_signs(text: str) -> VitalSignsSnapshot:
    normalized = text.replace("％", "%")
    spo2 = search_float(normalized, SPO2_PATTERNS)
    systolic_bp, diastolic_bp = search_bp(normalized)
    heart_rate = search_int(normalized, HR_PATTERNS)
    temperature = search_float(normalized, TEMP_PATTERNS)

    abnormal_items: list[str] = []
    severe_abnormality = False
    moderate_abnormality = False

    if spo2 is not None:
        if spo2 < 93:
            severe_abnormality = True
            abnormal_items.append(f"SpO2 {format_number(spo2)}% 偏低")
        elif spo2 < 95:
            moderate_abnormality = True
            abnormal_items.append(f"SpO2 {format_number(spo2)}% 需警惕低氧")

    if systolic_bp is not None and diastolic_bp is not None:
        if systolic_bp < 90:
            severe_abnormality = True
            abnormal_items.append(f"血压 {systolic_bp}/{diastolic_bp} mmHg 偏低")
        elif systolic_bp < 100 or diastolic_bp < 60:
            moderate_abnormality = True
            abnormal_items.append(f"血压 {systolic_bp}/{diastolic_bp} mmHg 需复核")

    if heart_rate is not None:
        if heart_rate >= 130:
            severe_abnormality = True
            abnormal_items.append(f"心率 {heart_rate} 次/分偏快")
        elif heart_rate >= 110:
            moderate_abnormality = True
            abnormal_items.append(f"心率 {heart_rate} 次/分需警惕")

    if temperature is not None:
        if temperature >= 40:
            severe_abnormality = True
            abnormal_items.append(f"体温 {format_number(temperature)}℃ 很高")
        elif temperature >= 38.5:
            moderate_abnormality = True
            abnormal_items.append(f"体温 {format_number(temperature)}℃ 偏高")

    triage_hint = ""
    if severe_abnormality:
        triage_hint = "生命体征存在明显异常，建议优先完成急危重症筛查与转诊判断。"
    elif moderate_abnormality:
        triage_hint = "生命体征存在需要重点复核的异常，建议尽快复测并结合病程决定是否升级评估。"

    parsed = any(value is not None for value in (spo2, systolic_bp, diastolic_bp, heart_rate, temperature))
    return VitalSignsSnapshot(
        parsed=parsed,
        spo2=spo2,
        systolic_bp=systolic_bp,
        diastolic_bp=diastolic_bp,
        heart_rate=heart_rate,
        temperature=temperature,
        abnormal_items=tuple(abnormal_items),
        triage_hint=triage_hint,
        severe_abnormality=severe_abnormality,
        moderate_abnormality=moderate_abnormality,
    )


def build_safety_note(
    combined_text: str,
    special_population: str,
    has_evidence: bool,
    recovery_markers: list[str] | None = None,
) -> str:
    resolved_markers = recovery_markers if recovery_markers is not None else detect_recovery_markers(combined_text)
    worsening_markers = detect_progression_markers(combined_text)
    cleaned_special_population = special_population.strip()
    vitals = parse_vital_signs(combined_text)
    has_red_flag = bool(detect_active_keywords(combined_text, RED_FLAG_KEYWORDS))

    if has_red_flag or vitals.severe_abnormality:
        return (
            "当前问题中存在潜在高危活动性线索。"
            "若同时伴生命体征异常、症状进行性加重或急性痛苦表现，应优先急诊评估或转诊，"
            "而不是仅依赖系统检索与生成结果继续普通问诊。"
        )

    if cleaned_special_population and resolved_markers and not worsening_markers:
        return (
            f"当前患者属于{cleaned_special_population}，现有描述更偏向恢复或好转阶段。"
            "建议继续结合病程变化、生命体征与面诊结果谨慎判断，"
            "若后续再次加重或出现新的高危线索，再及时升级评估。"
        )

    if cleaned_special_population:
        return (
            f"当前患者属于{cleaned_special_population}，建议医生在解读症状时保持更谨慎的评估阈值，"
            "并结合现场查体与生命体征决定是否需要进一步转诊。"
        )

    if worsening_markers:
        return "当前描述中含有进行性加重或反复线索，建议优先补充生命体征并由医生尽快复核。"

    if has_evidence:
        return "以下结果仅供辅助参考，需结合患者生命体征、既往史和医生临床判断综合使用。"

    if resolved_markers:
        return "当前描述中含有恢复或好转线索，建议继续结合病程变化与生命体征判断是否仍需进一步处理。"

    return "如当前问题仍不明确，建议先补充关键病史与体征，再进行进一步检索或人工复核。"


def contains_marker(text: str, markers: Iterable[str]) -> bool:
    return any(marker in text for marker in markers)


def search_float(text: str, patterns: Iterable[re.Pattern[str]]) -> float | None:
    for pattern in patterns:
        match = pattern.search(text)
        if match:
            return float(match.group(1))
    return None


def search_int(text: str, patterns: Iterable[re.Pattern[str]]) -> int | None:
    value = search_float(text, patterns)
    return int(value) if value is not None else None


def search_bp(text: str) -> tuple[int | None, int | None]:
    for pattern in BP_PATTERNS:
        match = pattern.search(text)
        if match:
            return int(match.group(1)), int(match.group(2))
    return None, None


def format_number(value: float) -> str:
    return str(int(value)) if value.is_integer() else f"{value:.1f}"
