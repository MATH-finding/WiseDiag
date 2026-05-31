"""
智能解析模块
从主诉和现病史中自动提取并填充 OPQRST 字段
"""
from __future__ import annotations

from dataclasses import dataclass
import json
import re

from app.core.settings import settings
from app.modules.ai.provider import get_ai_provider


@dataclass
class OPQRSTFields:
    """OPQRST 字段"""
    onset: str  # 发作时间
    provocation: str  # 诱发/缓解因素
    quality: str  # 性质
    region: str  # 部位/放射
    severity: str  # 严重程度
    time: str  # 持续时间/频率


@dataclass
class SmartParseResult:
    """智能解析结果"""
    opqrst: OPQRSTFields
    confidence: float  # 整体置信度 (0-1)
    summary: str  # 解析摘要


async def smart_parse_clinical_text(chief_complaint: str, present_illness: str) -> SmartParseResult:
    """
    智能解析临床文本，自动提取 OPQRST 字段

    Args:
        chief_complaint: 主诉
        present_illness: 现病史

    Returns:
        智能解析结果
    """
    combined_text = f"主诉：{chief_complaint}\n现病史：{present_illness}".strip()

    if not combined_text or combined_text == "主诉：\n现病史：":
        return SmartParseResult(
            opqrst=OPQRSTFields(
                onset="", provocation="", quality="", region="", severity="", time=""
            ),
            confidence=0.0,
            summary="未提供临床文本"
        )

    provider = get_ai_provider()

    # 构建 prompt
    prompt = f"""你是一个临床信息提取专家。请从以下临床文本中提取 OPQRST 评估要素。

临床文本：
{combined_text}

OPQRST 评估框架：
- Onset（发作时间）：症状何时开始？是突然还是逐渐发作？
- Provocation/Palliation（诱发/缓解因素）：什么使症状加重或缓解？
- Quality（性质）：症状的性质是什么？（如刺痛、胀痛、绞痛、压榨性、钝痛等）
- Region/Radiation（部位/放射）：症状在哪个部位？是否向其他地方放射？**特别注意提取"放射性疼痛"、"放射至"等放射信息**
- Severity（严重程度）：症状有多严重？（可用1-10分评分）
- Time（持续时间/频率）：症状持续多久？是持续性还是间歇性？

请以 JSON 格式返回，格式如下：
{{
  "onset": "3天前无明显诱因",
  "provocation": "劳累后加重，休息后缓解",
  "quality": "持续性钝痛",
  "region": "胸骨后，放射至左肩",
  "severity": "中度",
  "time": "每次持续10-15分钟",
  "confidence": 0.85,
  "summary": "成功提取6个OPQRST字段"
}}

重要提示：
1. Quality（性质）字段：只填写疼痛的性质描述（如"刺痛"、"钝痛"、"压榨性"、"绞痛"等），不要包含部位信息
2. Region（部位/放射）字段：**必须提取部位和放射信息**，如"胸骨后"、"放射至左肩"、"放射性疼痛至左臂"等。如果文本中提到"放射"、"放射性"、"向...放射"等词，必须提取到此字段
3. 只提取文本中明确提到的信息，但对于放射信息要特别敏感
4. 如果某个字段没有信息，返回空字符串 ""
5. confidence 表示整体提取的置信度（0-1）
6. 语言要简洁专业，符合医学记录习惯
7. 必须返回有效的 JSON 格式

请直接返回 JSON，不要添加任何其他说明文字。"""

    try:
        # 调用 LLM
        if not hasattr(provider, '_client'):
            # DisabledProvider，直接返回空结果
            return SmartParseResult(
                opqrst=OPQRSTFields(
                    onset="", provocation="", quality="", region="", severity="", time=""
                ),
                confidence=0.0,
                summary="LLM 功能未启用，无法进行智能解析"
            )

        response = provider._client.chat.completions.create(
            model=settings.llm_chat_model,
            messages=[
                {"role": "system", "content": "你是一个临床信息提取专家，擅长从病史文本中提取结构化的 OPQRST 评估要素。"},
                {"role": "user", "content": prompt}
            ],
            response_format={"type": "json_object"},
            temperature=0.1,
            max_tokens=1000,
        )

        result_text = response.choices[0].message.content.strip()

        # 解析 JSON
        json_match = re.search(r'```json\s*(.*?)\s*```', result_text, re.DOTALL)
        if json_match:
            result_text = json_match.group(1)
        else:
            json_match = re.search(r'\{.*\}', result_text, re.DOTALL)
            if json_match:
                result_text = json_match.group(0)

        result_data = json.loads(result_text)

        # 构建 OPQRST 字段
        opqrst = OPQRSTFields(
            onset=result_data.get("onset", ""),
            provocation=result_data.get("provocation", ""),
            quality=result_data.get("quality", ""),
            region=result_data.get("region", ""),
            severity=result_data.get("severity", ""),
            time=result_data.get("time", "")
        )

        confidence = float(result_data.get("confidence", 0.7))
        summary = result_data.get("summary", f"提取了 {sum(1 for f in [opqrst.onset, opqrst.provocation, opqrst.quality, opqrst.region, opqrst.severity, opqrst.time] if f)} 个字段")

        return SmartParseResult(
            opqrst=opqrst,
            confidence=confidence,
            summary=summary
        )

    except Exception as e:
        # 降级：返回空结果
        return SmartParseResult(
            opqrst=OPQRSTFields(
                onset="", provocation="", quality="", region="", severity="", time=""
            ),
            confidence=0.0,
            summary=f"智能解析失败：{str(e)}"
        )
