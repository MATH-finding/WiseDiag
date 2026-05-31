"""
医疗命名实体识别（NER）模块
使用 LLM 提取症状、疾病、药物、检查等医疗实体
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from app.core.settings import settings
from app.modules.ai.provider import get_ai_provider


EntityType = Literal["symptom", "disease", "medication", "examination", "vital_sign", "body_part"]


@dataclass
class MedicalEntity:
    """医疗实体"""
    text: str  # 实体文本
    type: EntityType  # 实体类型
    confidence: float  # 置信度 (0-1)
    context: str  # 上下文片段


@dataclass
class NERResult:
    """NER 识别结果"""
    entities: list[MedicalEntity]
    summary: str  # 实体摘要


def extract_medical_entities(text: str) -> NERResult:
    """
    从文本中提取医疗实体

    Args:
        text: 输入文本（主诉、现病史等）

    Returns:
        NER 识别结果
    """
    if not text.strip():
        return NERResult(entities=[], summary="未提供文本内容")

    provider = get_ai_provider()

    # 构建 prompt
    prompt = f"""你是一个医疗命名实体识别专家。请从以下临床文本中提取医疗实体。

临床文本：
{text}

请提取以下类型的实体：
1. symptom（症状）：如胸痛、头晕、咳嗽、发热等
2. disease（疾病）：如高血压、糖尿病、冠心病等
3. medication（药物）：如阿司匹林、降压药、胰岛素等
4. examination（检查）：如心电图、血常规、CT等
5. vital_sign（生命体征）：如血压、体温、心率、血氧等
6. body_part（身体部位）：如胸部、腹部、头部等

请以 JSON 格式返回，格式如下：
{{
  "entities": [
    {{
      "text": "胸痛",
      "type": "symptom",
      "confidence": 0.95,
      "context": "患者主诉胸痛2小时"
    }}
  ],
  "summary": "识别到3个症状、2个疾病、1个生命体征"
}}

要求：
1. 只提取明确出现的实体，不要推测
2. confidence 表示置信度（0-1），根据上下文明确程度判断
3. context 提供实体出现的上下文片段（不超过20字）
4. 同一实体多次出现只记录一次
5. 必须返回有效的 JSON 格式

请直接返回 JSON，不要添加任何其他说明文字。"""

    try:
        # 调用 LLM
        if not hasattr(provider, '_client'):
            # DisabledProvider，直接返回空结果
            return NERResult(entities=[], summary="LLM 功能未启用，无法进行实体识别")

        response = provider._client.chat.completions.create(
            model=settings.llm_chat_model,  # 从配置读取模型名称
            messages=[
                {"role": "system", "content": "你是一个医疗命名实体识别专家，擅长从临床文本中提取症状、疾病、药物等实体。"},
                {"role": "user", "content": prompt}
            ],
            response_format={"type": "json_object"},  # 强制 JSON 输出
            temperature=0.1,  # 低温度，保证稳定输出
            max_tokens=2000,
        )

        result_text = response.choices[0].message.content.strip()

        # 解析 JSON
        import json
        import re

        # 尝试提取 JSON（处理可能的 markdown 代码块）
        json_match = re.search(r'```json\s*(.*?)\s*```', result_text, re.DOTALL)
        if json_match:
            result_text = json_match.group(1)
        else:
            # 尝试提取 {} 包裹的内容
            json_match = re.search(r'\{.*\}', result_text, re.DOTALL)
            if json_match:
                result_text = json_match.group(0)

        result_data = json.loads(result_text)

        # 构建实体列表
        entities = []
        for entity_data in result_data.get("entities", []):
            try:
                entity = MedicalEntity(
                    text=entity_data["text"],
                    type=entity_data["type"],
                    confidence=float(entity_data.get("confidence", 0.8)),
                    context=entity_data.get("context", "")
                )
                entities.append(entity)
            except (KeyError, ValueError):
                continue

        summary = result_data.get("summary", f"识别到 {len(entities)} 个医疗实体")

        return NERResult(entities=entities, summary=summary)

    except Exception as e:
        # 降级：返回空结果
        return NERResult(
            entities=[],
            summary=f"实体识别失败：{str(e)}"
        )


def group_entities_by_type(entities: list[MedicalEntity]) -> dict[EntityType, list[MedicalEntity]]:
    """
    按类型分组实体

    Args:
        entities: 实体列表

    Returns:
        按类型分组的字典
    """
    grouped: dict[EntityType, list[MedicalEntity]] = {
        "symptom": [],
        "disease": [],
        "medication": [],
        "examination": [],
        "vital_sign": [],
        "body_part": [],
    }

    for entity in entities:
        if entity.type in grouped:
            grouped[entity.type].append(entity)

    return grouped


def format_entities_summary(entities: list[MedicalEntity]) -> str:
    """
    格式化实体摘要

    Args:
        entities: 实体列表

    Returns:
        格式化的摘要文本
    """
    if not entities:
        return "未识别到医疗实体"

    grouped = group_entities_by_type(entities)

    lines = []
    type_labels = {
        "symptom": "症状",
        "disease": "疾病",
        "medication": "药物",
        "examination": "检查",
        "vital_sign": "生命体征",
        "body_part": "身体部位",
    }

    for entity_type, label in type_labels.items():
        type_entities = grouped[entity_type]
        if type_entities:
            entity_texts = [e.text for e in type_entities]
            lines.append(f"{label}：{' / '.join(entity_texts)}")

    return "\n".join(lines) if lines else "未识别到医疗实体"
