from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps.auth import require_permission_dependency
from app.api.schemas.risk_review import RiskReviewRequest, RiskReviewResponse
from app.modules.auth.service import AuthenticatedUser
from app.modules.risk_review.service import evaluate_risk_review

router = APIRouter(prefix="/risk-review")
CurrentUser = Annotated[AuthenticatedUser, Depends(require_permission_dependency("consultations.read"))]


@router.post("/evaluate", response_model=RiskReviewResponse)
def evaluate_risk(payload: RiskReviewRequest, _: CurrentUser) -> RiskReviewResponse:
    return evaluate_risk_review(payload)
