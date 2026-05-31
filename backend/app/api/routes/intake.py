"""智能问诊追问相关的 API 路由"""
from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps.auth import require_permission_dependency
from app.api.schemas.intake import (
    FollowUpCheckRequest,
    FollowUpCheckResponse,
    DeepFollowUpRequest,
    DeepFollowUpResponse,
    DeepFollowUpQuestion,
)
from app.modules.auth.service import AuthenticatedUser
from app.modules.intake.follow_up_agent import SymptomFollowUpAgent
from app.modules.intake.deep_followup import generate_deep_followup

router = APIRouter(prefix="/intake")
IntakeUser = Annotated[AuthenticatedUser, Depends(require_permission_dependency("consultations.read"))]


@router.post("/check-followup", response_model=FollowUpCheckResponse)
def check_followup(payload: FollowUpCheckRequest, _: IntakeUser) -> FollowUpCheckResponse:
    """
    检查是否需要追问

    基于 OPQRST 问诊框架评估信息完整度，并生成智能追问问题
    """
    agent = SymptomFollowUpAgent()

    # 构建已收集信息字典
    collected_info = {
        "chief_complaint": payload.chief_complaint,
        "present_illness": payload.present_illness,
        "patient_context": payload.patient_context,
        "onset": payload.onset,
        "provocation": payload.provocation,
        "quality": payload.quality,
        "region": payload.region,
        "severity": payload.severity,
        "time": payload.time,
    }

    # 获取完整度报告
    report = agent.get_completeness_report(collected_info)

    # 生成下一个追问问题
    next_question = None
    if report["need_followup"]:
        next_question = agent.generate_next_question(
            collected_info,
            chief_complaint=payload.chief_complaint
        )

    return FollowUpCheckResponse(
        need_followup=report["need_followup"],
        completeness=report["completeness"],
        completeness_percentage=report["completeness_percentage"],
        next_question=next_question,
        missing_fields=report["missing_fields"],
        collected_fields=report["collected_fields"],
    )


@router.post("/deep-followup", response_model=DeepFollowUpResponse)
async def deep_followup(payload: DeepFollowUpRequest, _: IntakeUser) -> DeepFollowUpResponse:
    """
    生成深度追问问题

    基于患者信息，调用 LLM 生成 3-5 个有针对性的深度追问问题
    """
    result = await generate_deep_followup(
        chief_complaint=payload.chief_complaint,
        present_illness=payload.present_illness,
        onset=payload.onset,
        provocation=payload.provocation,
        quality=payload.quality,
        region=payload.region,
        severity=payload.severity,
        time=payload.time,
        past_history=payload.past_history,
        medication_history=payload.medication_history,
    )

    return DeepFollowUpResponse(
        questions=[
            DeepFollowUpQuestion(
                question=q.question,
                reason=q.reason,
                category=q.category,
            )
            for q in result.questions
        ],
        summary=result.summary,
    )
