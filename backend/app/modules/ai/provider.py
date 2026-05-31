from __future__ import annotations

from dataclasses import dataclass
import json
from typing import AsyncGenerator

from openai import OpenAI

from app.core.settings import settings


@dataclass(frozen=True)
class GroundedAnswerResult:
    answer: str
    used_fallback: bool
    model_name: str


@dataclass(frozen=True)
class StructuredDiagnosticCardResult:
    chief_complaint_summary: str
    symptoms_and_signs: list[str]
    suspected_conditions_top3: list[dict[str, object]]
    recommended_checks: list[str]
    recommended_checks_refs: list[list[int]]
    initial_disposition: list[str]
    initial_disposition_refs: list[list[int]]
    used_fallback: bool
    model_name: str


class DeepSeekProvider:
    def __init__(self) -> None:
        self._client = OpenAI(api_key=settings.llm_api_key, base_url=settings.llm_base_url)

    def generate_grounded_answer(
        self,
        clinical_question: str,
        patient_context: str,
        special_population: str,
        citations: list[dict[str, str]],
    ) -> GroundedAnswerResult:
        try:
            citations_text = "\n\n".join(
                f"来源：{citation['source_title']}｜章节：{citation['section_title']}\n证据：{citation['snippet']}\n命中理由：{citation['relevance_reason']}"
                for citation in citations
            )
            special_population_text = special_population or "无"
            patient_context_text = patient_context or "无"
            prompt = (
                "你是基层医疗场景下的临床辅助问答模型。"
                "你只能依据提供的证据回答，不能编造额外指南内容，不能输出自动诊断结论或处方。"
                "请用中文给出 2-4 句 grounded answer，说明当前重点风险、建议医生优先核实的信息、以及何时需要更保守处理。"
                "若证据不足，必须明确写出‘当前证据不足，需医生结合面诊进一步判断’。\n\n"
                f"临床问题：{clinical_question}\n"
                f"患者上下文：{patient_context_text}\n"
                f"特殊人群：{special_population_text}\n\n"
                f"可用证据：\n{citations_text}"
            )
            response = self._client.chat.completions.create(
                model=settings.llm_chat_model,
                timeout=settings.llm_timeout_seconds,
                temperature=0.2,
                messages=[
                    {"role": "system", "content": "你输出的内容必须仅供辅助参考，并保持审慎、可解释、证据约束。"},
                    {"role": "user", "content": prompt},
                ],
            )
            content = (response.choices[0].message.content or "").strip()
            return GroundedAnswerResult(
                answer=content or "当前证据不足，需医生结合面诊进一步判断。",
                used_fallback=False,
                model_name=settings.llm_chat_model,
            )
        except Exception:
            return GroundedAnswerResult(
                answer="当前真实模型回答暂不可用，已降级为本地证据模式；请先参考 citations 与安全提示，并由医生结合面诊进一步判断。",
                used_fallback=True,
                model_name=f"{settings.llm_chat_model}-fallback",
            )

    async def stream_grounded_answer(
        self,
        clinical_question: str,
        patient_context: str,
        special_population: str,
        citations: list[dict[str, str]],
    ) -> AsyncGenerator[str, None]:
        """流式生成 grounded answer，逐字返回"""
        try:
            citations_text = "\n\n".join(
                f"来源：{citation['source_title']}｜章节：{citation['section_title']}\n证据：{citation['snippet']}\n命中理由：{citation['relevance_reason']}"
                for citation in citations
            )
            special_population_text = special_population or "无"
            patient_context_text = patient_context or "无"
            prompt = (
                "你是基层医疗场景下的临床辅助问答模型。"
                "你只能依据提供的证据回答，不能编造额外指南内容，不能输出自动诊断结论或处方。"
                "请用中文给出 2-4 句 grounded answer，说明当前重点风险、建议医生优先核实的信息、以及何时需要更保守处理。"
                "若证据不足，必须明确写出'当前证据不足，需医生结合面诊进一步判断'。\n\n"
                f"临床问题：{clinical_question}\n"
                f"患者上下文：{patient_context_text}\n"
                f"特殊人群：{special_population_text}\n\n"
                f"可用证据：\n{citations_text}"
            )

            stream = self._client.chat.completions.create(
                model=settings.llm_chat_model,
                timeout=settings.llm_timeout_seconds,
                temperature=0.2,
                stream=True,  # 启用流式输出
                messages=[
                    {"role": "system", "content": "你输出的内容必须仅供辅助参考，并保持审慎、可解释、证据约束。"},
                    {"role": "user", "content": prompt},
                ],
            )

            for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content

        except Exception as e:
            yield f"当前真实模型回答暂不可用（错误：{str(e)}），已降级为本地证据模式；请先参考 citations 与安全提示，并由医生结合面诊进一步判断。"

    def generate_structured_diagnostic_card(
        self,
        clinical_question: str,
        patient_context: str,
        special_population: str,
        citations: list[dict[str, str]],
    ) -> StructuredDiagnosticCardResult:
        try:
            citations_text = "\n\n".join(
                f"[{i}] 来源：{citation['source_title']}｜章节：{citation['section_title']}\n证据：{citation['snippet']}"
                for i, citation in enumerate(citations)
            )
            prompt = (
                "你是基层医疗辅助诊断卡片生成模型。"
                "请严格输出 JSON，不要输出 markdown。"
                "JSON 字段必须为：chief_complaint_summary（字符串）, symptoms_and_signs（字符串数组，每个元素是完整的症状描述）, suspected_conditions_top3（对象数组）, recommended_checks（字符串数组，每个元素是完整的检查建议）, recommended_checks_refs（数组的数组）, initial_disposition（字符串数组，每个元素是完整的处置建议句子）, initial_disposition_refs（数组的数组）。"
                "重要：symptoms_and_signs、recommended_checks、initial_disposition 必须是字符串数组，每个数组元素是一个完整的短语或句子，不要把单个汉字拆开成独立的数组元素。"
                "其中 suspected_conditions_top3 为数组，每项包含 name、reason、source_refs（引用的证据编号数组，如 [0,2]）。"
                "recommended_checks_refs 为与 recommended_checks 等长的数组，每项为引用的证据编号数组。"
                "initial_disposition_refs 为与 initial_disposition 等长的数组，每项为引用的证据编号数组。"
                "证据编号对应上方 [0]、[1]… 的编号。若某项无直接来源则用空数组 []。"
                "只能依据提供证据生成，不能写处方，不能给最终诊断。若证据不足，要保持审慎。\n\n"
                f"临床问题：{clinical_question}\n"
                f"患者上下文：{patient_context or '无'}\n"
                f"特殊人群：{special_population or '无'}\n\n"
                f"可用证据：\n{citations_text}"
            )
            response = self._client.chat.completions.create(
                model=settings.llm_chat_model,
                timeout=settings.llm_timeout_seconds,
                temperature=0.2,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": "你输出的内容必须仅供辅助参考，并保持结构化、审慎、证据约束。"},
                    {"role": "user", "content": prompt},
                ],
            )
            payload = json.loads(strip_code_fence((response.choices[0].message.content or "{}").strip()) or "{}")

            # Debug logging
            print(f"[DEBUG] AI response payload: {json.dumps(payload, ensure_ascii=False)}", flush=True)

            def _parse_refs(raw: object) -> list[int]:
                if not isinstance(raw, list):
                    return []
                return [int(x) for x in raw if isinstance(x, (int, float)) and 0 <= int(x) < len(citations)]

            def _parse_string_list(raw: object, separator: str = "、") -> list[str]:
                """Parse a field that could be either a string or a list into a list of strings."""
                if isinstance(raw, str):
                    return [s.strip() for s in raw.split(separator) if s.strip()]
                elif isinstance(raw, list):
                    # Check if the list contains single characters (AI bug)
                    if raw and all(isinstance(item, str) and len(str(item).strip()) <= 2 for item in raw[:10]):
                        # Merge single characters back into a complete string
                        merged = ''.join(str(item) for item in raw)
                        # Try to split by common separators
                        if '。' in merged:
                            return [s.strip() for s in merged.split('。') if s.strip()]
                        elif '，' in merged:
                            return [s.strip() for s in merged.split('，') if s.strip()]
                        else:
                            return [merged] if merged.strip() else []
                    else:
                        return [str(item).strip() for item in raw if str(item).strip()]
                else:
                    return []

            raw_candidates = payload.get("suspected_conditions_top3", [])
            raw_checks_refs = payload.get("recommended_checks_refs", [])
            raw_disp_refs = payload.get("initial_disposition_refs", [])
            raw_checks = _parse_string_list(payload.get("recommended_checks", []))
            raw_disp = _parse_string_list(payload.get("initial_disposition", []))
            symptoms_list = _parse_string_list(payload.get("symptoms_and_signs", []))

            return StructuredDiagnosticCardResult(
                chief_complaint_summary=str(payload.get("chief_complaint_summary", "")).strip(),
                symptoms_and_signs=symptoms_list,
                suspected_conditions_top3=[
                    {
                        "name": str(item.get("name", "")).strip(),
                        "reason": str(item.get("reason", "")).strip(),
                        "source_refs": _parse_refs(item.get("source_refs", [])),
                    }
                    for item in raw_candidates
                    if str(item.get("name", "")).strip()
                ],
                recommended_checks=raw_checks,
                recommended_checks_refs=[_parse_refs(raw_checks_refs[i]) if i < len(raw_checks_refs) else [] for i in range(len(raw_checks))],
                initial_disposition=raw_disp,
                initial_disposition_refs=[_parse_refs(raw_disp_refs[i]) if i < len(raw_disp_refs) else [] for i in range(len(raw_disp))],
                used_fallback=False,
                model_name=settings.llm_chat_model,
            )
        except Exception:
            return StructuredDiagnosticCardResult(
                chief_complaint_summary="",
                symptoms_and_signs=[],
                suspected_conditions_top3=[],
                recommended_checks=[],
                recommended_checks_refs=[],
                initial_disposition=[],
                initial_disposition_refs=[],
                used_fallback=True,
                model_name=f"{settings.llm_chat_model}-fallback",
            )


def strip_code_fence(content: str) -> str:
    stripped = content.strip()
    if stripped.startswith("```json"):
        stripped = stripped.removeprefix("```json").strip()
    elif stripped.startswith("```"):
        stripped = stripped.removeprefix("```").strip()

    if stripped.endswith("```"):
        stripped = stripped.removesuffix("```").strip()

    return stripped


def build_disabled_provider_message() -> str:
    if not settings.llm_enabled:
        return "当前仍处于本地检索模式，已返回证据摘要；当前运行环境未开启真实模型回答。"

    if settings.llm_provider != "deepseek":
        provider_label = settings.llm_provider or "未设置"
        return (
            f"当前仍处于本地检索模式，已返回证据摘要；当前运行环境配置的模型提供方为 {provider_label}，"
            "尚未匹配已实现的 deepseek provider。"
        )

    if not settings.llm_api_key.strip():
        return "当前仍处于本地检索模式，已返回证据摘要；当前运行环境尚未提供可用的 DeepSeek API Key。"

    return "当前仍处于本地检索模式，已返回证据摘要；当前运行环境的真实模型配置尚未就绪。"


class DisabledProvider:
    def generate_grounded_answer(
        self,
        clinical_question: str,
        patient_context: str,
        special_population: str,
        citations: list[dict[str, str]],
    ) -> GroundedAnswerResult:
        del clinical_question, patient_context, special_population, citations
        return GroundedAnswerResult(
            answer=build_disabled_provider_message(),
            used_fallback=True,
            model_name="fallback-disabled",
        )

    def generate_structured_diagnostic_card(
        self,
        clinical_question: str,
        patient_context: str,
        special_population: str,
        citations: list[dict[str, str]],
    ) -> StructuredDiagnosticCardResult:
        del clinical_question, patient_context, special_population, citations
        return StructuredDiagnosticCardResult(
            chief_complaint_summary="",
            symptoms_and_signs=[],
            suspected_conditions_top3=[],
            recommended_checks=[],
            recommended_checks_refs=[],
            initial_disposition=[],
            initial_disposition_refs=[],
            used_fallback=True,
            model_name="fallback-disabled",
        )



def get_ai_provider() -> DeepSeekProvider | DisabledProvider:
    if settings.llm_enabled and settings.llm_provider == "deepseek" and settings.llm_api_key.strip():
        return DeepSeekProvider()
    return DisabledProvider()
