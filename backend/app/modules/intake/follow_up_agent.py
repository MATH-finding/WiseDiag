"""
症状追问 Agent 模块

基于 OPQRST 临床问诊框架的智能追问系统
OPQRST = Onset, Provocation, Quality, Region, Severity, Time
"""
from __future__ import annotations

from typing import Dict, Optional


class SymptomFollowUpAgent:
    """
    症状追问 Agent

    基于 OPQRST 临床问诊框架，自动评估信息完整度并生成针对性追问
    """

    # OPQRST 问诊框架的 6 个维度
    OPQRST_FIELDS = {
        "onset": {
            "weight": 0.2,
            "label": "发病时间",
            "question": "症状是什么时候开始的？",
            "keywords": ["开始", "发作", "出现", "时间", "何时", "多久前"],
        },
        "provocation": {
            "weight": 0.15,
            "label": "诱发/加重因素",
            "question": "什么情况下症状会加重？有什么诱发因素吗？",
            "keywords": ["加重", "诱发", "活动", "休息", "进食", "情绪", "体位"],
        },
        "quality": {
            "weight": 0.15,
            "label": "症状性质",
            "question": "能描述一下症状的性质吗？（如刺痛/钝痛/压迫感/绞痛）",
            "keywords": ["性质", "感觉", "像", "刺痛", "钝痛", "压迫", "绞痛", "胀痛"],
        },
        "region": {
            "weight": 0.15,
            "label": "部位/放射",
            "question": "具体是哪个部位？有没有放射到其他地方？",
            "keywords": ["部位", "位置", "哪里", "放射", "扩散", "左", "右", "上", "下"],
        },
        "severity": {
            "weight": 0.2,
            "label": "严重程度",
            "question": "症状严重程度如何？如果用 1-10 分来评价，您觉得是几分？",
            "keywords": ["严重", "程度", "轻", "重", "剧烈", "轻微", "分", "级"],
        },
        "time": {
            "weight": 0.15,
            "label": "持续时间/频率",
            "question": "症状持续了多久？是持续性的还是间歇性的？",
            "keywords": ["持续", "多久", "频率", "间歇", "反复", "一直", "偶尔", "经常"],
        },
    }

    def __init__(self):
        """初始化 Agent"""
        pass

    def calculate_completeness(self, collected_info: Dict[str, str]) -> float:
        """
        计算信息完整度评分

        Args:
            collected_info: 已收集的信息字典，key 为 OPQRST 字段名

        Returns:
            完整度评分 (0.0 - 1.0)
        """
        score = 0.0

        for field, config in self.OPQRST_FIELDS.items():
            # 检查该字段是否有内容
            value = collected_info.get(field, "").strip()

            if value:
                # 有内容则加上该字段的权重
                score += config["weight"]
            else:
                # 尝试从其他字段中推断（如从主诉、现病史中提取）
                if self._can_infer_from_text(field, collected_info):
                    score += config["weight"] * 0.5  # 推断的信息只算一半分

        return score

    def _can_infer_from_text(self, field: str, collected_info: Dict[str, str]) -> bool:
        """
        尝试从已有文本中推断某个字段的信息

        Args:
            field: 要推断的字段名
            collected_info: 已收集的信息

        Returns:
            是否能推断出该字段信息
        """
        config = self.OPQRST_FIELDS[field]
        keywords = config["keywords"]

        # 检查主诉、现病史等文本字段
        text_fields = [
            collected_info.get("chief_complaint", ""),
            collected_info.get("present_illness", ""),
            collected_info.get("patient_context", ""),
        ]

        combined_text = " ".join(text_fields).lower()

        # 如果文本中包含该字段的关键词，认为可以推断
        return any(keyword in combined_text for keyword in keywords)

    def identify_missing_fields(self, collected_info: Dict[str, str]) -> list[tuple[str, dict]]:
        """
        识别缺失的字段

        Args:
            collected_info: 已收集的信息

        Returns:
            缺失字段列表，按权重排序 [(field_name, config), ...]
        """
        missing = []

        for field, config in self.OPQRST_FIELDS.items():
            value = collected_info.get(field, "").strip()

            # 如果字段为空且无法从文本推断，则认为缺失
            if not value and not self._can_infer_from_text(field, collected_info):
                missing.append((field, config))

        # 按权重降序排序（优先问最重要的）
        missing.sort(key=lambda x: x[1]["weight"], reverse=True)

        return missing

    def generate_next_question(
        self,
        collected_info: Dict[str, str],
        chief_complaint: Optional[str] = None
    ) -> Optional[str]:
        """
        生成下一个追问问题

        Args:
            collected_info: 已收集的信息
            chief_complaint: 主诉（用于定制问题）

        Returns:
            追问问题，如果信息已完整则返回 None
        """
        missing_fields = self.identify_missing_fields(collected_info)

        if not missing_fields:
            return None  # 信息已完整

        # 取权重最高的缺失字段
        field_name, config = missing_fields[0]
        question = config["question"]

        # 如果有主诉，定制化问题
        if chief_complaint:
            question = self._customize_question(question, chief_complaint, field_name)

        return question

    def _customize_question(
        self,
        question: str,
        chief_complaint: str,
        field_name: str
    ) -> str:
        """
        根据主诉定制化问题

        Args:
            question: 原始问题
            chief_complaint: 主诉
            field_name: 字段名

        Returns:
            定制化后的问题
        """
        # 提取主诉中的核心症状
        symptom = self._extract_main_symptom(chief_complaint)

        if not symptom:
            return question

        # 根据字段类型定制问题
        if field_name == "onset":
            return f"关于您的{symptom}，是什么时候开始的？"
        elif field_name == "provocation":
            return f"您的{symptom}在什么情况下会加重？"
        elif field_name == "quality":
            return f"能描述一下{symptom}的性质吗？（如刺痛/钝痛/压迫感）"
        elif field_name == "region":
            return f"{symptom}具体在哪个部位？有没有放射到其他地方？"
        elif field_name == "severity":
            return f"{symptom}的严重程度如何？用 1-10 分评价的话是几分？"
        elif field_name == "time":
            return f"{symptom}持续了多久？是一直持续还是间歇性的？"

        return question

    def _extract_main_symptom(self, chief_complaint: str) -> str:
        """
        从主诉中提取核心症状

        Args:
            chief_complaint: 主诉

        Returns:
            核心症状
        """
        # 常见症状关键词
        common_symptoms = [
            "疼痛", "痛", "头痛", "胸痛", "腹痛", "背痛",
            "发热", "发烧", "咳嗽", "咳痰", "气促", "呼吸困难",
            "恶心", "呕吐", "腹泻", "便秘", "便血",
            "头晕", "眩晕", "乏力", "疲劳",
            "心悸", "胸闷", "气短",
        ]

        text = chief_complaint.lower()

        for symptom in common_symptoms:
            if symptom in text:
                return symptom

        # 如果没有匹配到，返回前几个字
        return chief_complaint[:4] if len(chief_complaint) > 4 else chief_complaint

    def should_ask_followup(self, collected_info: Dict[str, str]) -> bool:
        """
        判断是否需要追问

        Args:
            collected_info: 已收集的信息

        Returns:
            是否需要追问
        """
        completeness = self.calculate_completeness(collected_info)
        return completeness < 0.6  # 完整度低于 60% 则追问

    def get_completeness_report(self, collected_info: Dict[str, str]) -> dict:
        """
        生成信息完整度报告

        Args:
            collected_info: 已收集的信息

        Returns:
            完整度报告
        """
        completeness = self.calculate_completeness(collected_info)
        missing_fields = self.identify_missing_fields(collected_info)

        return {
            "completeness": completeness,
            "completeness_percentage": f"{completeness * 100:.0f}%",
            "need_followup": completeness < 0.6,
            "missing_fields": [
                {
                    "field": field,
                    "label": config["label"],
                    "weight": config["weight"],
                }
                for field, config in missing_fields
            ],
            "collected_fields": [
                {
                    "field": field,
                    "label": config["label"],
                    "weight": config["weight"],
                }
                for field, config in self.OPQRST_FIELDS.items()
                if collected_info.get(field, "").strip()
            ],
        }
