"""
深度追问模块

基于患者信息，调用 LLM 生成有针对性的深度追问问题
"""
from __future__ import annotations

from typing import List
from dataclasses import dataclass

from app.core.settings import settings
from app.modules.ai.provider import get_ai_provider


@dataclass
class DeepFollowUpQuestion:
    """深度追问问题"""
    question: str  # 问题内容
    reason: str  # 追问原因
    category: str  # 问题类别（如：病史、伴随症状、生活习惯等）


@dataclass
class DeepFollowUpResult:
    """深度追问结果"""
    questions: List[DeepFollowUpQuestion]
    summary: str  # 追问摘要


async def generate_deep_followup(
    chief_complaint: str,
    present_illness: str,
    onset: str = "",
    provocation: str = "",
    quality: str = "",
    region: str = "",
    severity: str = "",
    time: str = "",
    past_history: str = "",
    medication_history: str = "",
) -> DeepFollowUpResult:
    """
    生成深度追问问题

    Args:
        chief_complaint: 主诉
        present_illness: 现病史
        onset: 发作时间
        provocation: 诱发/缓解因素
        quality: 性质
        region: 部位/放射
        severity: 严重程度
        time: 持续时间/频率
        past_history: 既往史
        medication_history: 用药史

    Returns:
        深度追问结果
    """
    provider = get_ai_provider()

    # 构建患者信息摘要
    patient_info = f"""主诉：{chief_complaint}
现病史：{present_illness}

OPQRST 评估：
- 发作时间：{onset or '未填写'}
- 诱发/缓解因素：{provocation or '未填写'}
- 性质：{quality or '未填写'}
- 部位/放射：{region or '未填写'}
- 严重程度：{severity or '未填写'}
- 持续时间/频率：{time or '未填写'}

既往史：{past_history or '未填写'}
用药史：{medication_history or '未填写'}"""

    # 构建 prompt
    prompt = f"""你是一位经验丰富的临床医生，正在进行问诊。请根据以下患者信息，生成 3-5 个有针对性的深度追问问题。

患者信息：
{patient_info}

追问要求：
1. 问题要有临床价值，能帮助诊断或评估病情
2. 问题要具体、清晰，避免笼统的提问
3. 优先询问：
   - 伴随症状（如发热、咳嗽、恶心等）
   - 相关病史（如类似发作史、家族史）
   - 生活习惯（如吸烟、饮酒、饮食）
   - 用药情况（如正在服用的药物、过敏史）
   - 其他重要信息（如近期旅行、接触史等）
4. 每个问题要说明追问原因

请以 JSON 格式返回，格式如下：
{{
  "questions": [
    {{
      "question": "患者之前有过类似的症状吗？如果有，是如何处理的？",
      "reason": "了解既往类似发作史，有助于判断疾病的复发性和治疗效果",
      "category": "病史"
    }},
    {{
      "question": "除了主要症状外，患者有没有发热、咳嗽、恶心、呕吐等伴随症状？",
      "reason": "伴随症状可以帮助缩小诊断范围，提示可能的病因",
      "category": "伴随症状"
    }}
  ],
  "summary": "生成了 5 个深度追问问题，涵盖病史、伴随症状、生活习惯等方面"
}}

要求：
1. 生成 3-5 个问题
2. 问题要符合中国临床实践习惯
3. 语言要通俗易懂，患者能理解
4. 必须返回有效的 JSON 格式

请直接返回 JSON，不要添加任何其他说明文字。"""

    try:
        # 调用 LLM
        if not hasattr(provider, '_client'):
            # DisabledProvider，返回默认问题
            return DeepFollowUpResult(
                questions=[
                    DeepFollowUpQuestion(
                        question="患者之前有过类似的症状吗？",
                        reason="了解既往病史",
                        category="病史"
                    ),
                    DeepFollowUpQuestion(
                        question="有没有伴随的其他症状？",
                        reason="评估病情严重程度",
                        category="伴随症状"
                    ),
                ],
                summary="LLM 功能未启用，返回默认追问问题"
            )

        response = provider._client.chat.completions.create(
            model=settings.llm_chat_model,
            messages=[
                {"role": "system", "content": "你是一位经验丰富的临床医生，擅长通过追问获取关键信息。"},
                {"role": "user", "content": prompt}
            ],
            response_format={"type": "json_object"},
            temperature=0.7,  # 稍高的温度以获得更多样化的问题
            max_tokens=2000,
        )

        result_text = response.choices[0].message.content.strip()

        # 解析 JSON
        import json
        import re

        json_match = re.search(r'```json\s*(.*?)\s*```', result_text, re.DOTALL)
        if json_match:
            result_text = json_match.group(1)
        else:
            json_match = re.search(r'\{.*\}', result_text, re.DOTALL)
            if json_match:
                result_text = json_match.group(0)

        result_data = json.loads(result_text)

        # 构建问题列表
        questions = []
        for q in result_data.get("questions", []):
            questions.append(
                DeepFollowUpQuestion(
                    question=q.get("question", ""),
                    reason=q.get("reason", ""),
                    category=q.get("category", "其他")
                )
            )

        summary = result_data.get("summary", f"生成了 {len(questions)} 个深度追问问题")

        return DeepFollowUpResult(
            questions=questions,
            summary=summary
        )

    except Exception as e:
        # 降级：返回默认问题
        return DeepFollowUpResult(
            questions=[
                DeepFollowUpQuestion(
                    question="患者之前有过类似的症状吗？如果有，是如何处理的？",
                    reason="了解既往类似发作史",
                    category="病史"
                ),
                DeepFollowUpQuestion(
                    question="除了主要症状外，有没有其他不舒服的地方？",
                    reason="评估伴随症状",
                    category="伴随症状"
                ),
                DeepFollowUpQuestion(
                    question="患者平时有什么慢性疾病吗？正在服用什么药物？",
                    reason="了解既往病史和用药情况",
                    category="病史"
                ),
            ],
            summary=f"深度追问生成失败：{str(e)}，返回默认问题"
        )
