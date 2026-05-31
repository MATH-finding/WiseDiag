"""
医疗 NER API 路由
"""
from fastapi import APIRouter

from app.api.schemas.ner import MedicalEntitySchema, NERRequest, NERResponse, SmartParseRequest, SmartParseResponse
from app.modules.ner.medical_ner import extract_medical_entities, group_entities_by_type
from app.modules.ner.smart_parse import smart_parse_clinical_text

router = APIRouter(prefix="/ner")


@router.post("/extract", response_model=NERResponse)
def extract_entities(payload: NERRequest) -> NERResponse:
    """
    提取医疗实体

    从临床文本中识别症状、疾病、药物等医疗实体
    """
    result = extract_medical_entities(payload.text)

    # 转换为 schema
    entities_schema = [
        MedicalEntitySchema(
            text=entity.text,
            type=entity.type,
            confidence=entity.confidence,
            context=entity.context
        )
        for entity in result.entities
    ]

    # 按类型分组
    grouped_entities = group_entities_by_type(result.entities)
    grouped_schema = {
        entity_type: [
            MedicalEntitySchema(
                text=entity.text,
                type=entity.type,
                confidence=entity.confidence,
                context=entity.context
            )
            for entity in entities
        ]
        for entity_type, entities in grouped_entities.items()
    }

    return NERResponse(
        entities=entities_schema,
        summary=result.summary,
        grouped=grouped_schema
    )


@router.post("/smart-parse", response_model=SmartParseResponse)
async def smart_parse(payload: SmartParseRequest) -> SmartParseResponse:
    """
    智能解析临床文本，自动提取 OPQRST 字段
    """
    result = await smart_parse_clinical_text(
        chief_complaint=payload.chief_complaint,
        present_illness=payload.present_illness
    )

    return SmartParseResponse(
        onset=result.opqrst.onset,
        provocation=result.opqrst.provocation,
        quality=result.opqrst.quality,
        region=result.opqrst.region,
        severity=result.opqrst.severity,
        time=result.opqrst.time,
        confidence=result.confidence,
        summary=result.summary,
    )
