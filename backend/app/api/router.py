from fastapi import APIRouter

from app.api.routes.audit import router as audit_router
from app.api.routes.auth import router as auth_router
from app.api.routes.consultations import router as consultations_router
from app.api.routes.diagnostic_card import router as diagnostic_card_router
from app.api.routes.intake import router as intake_router
from app.api.routes.knowledge_graph import router as knowledge_graph_router
from app.api.routes.ner import router as ner_router
from app.api.routes.patients import router as patients_router
from app.api.routes.rag import router as rag_router
from app.api.routes.risk_review import router as risk_review_router
from app.api.routes.system import router as system_router
from app.api.routes.users import router as users_router

router = APIRouter()
router.include_router(system_router, tags=["system"])
router.include_router(auth_router, tags=["auth"])
router.include_router(users_router, tags=["users"])
router.include_router(audit_router, tags=["audit"])
router.include_router(intake_router, tags=["intake"])
router.include_router(ner_router, tags=["ner"])
router.include_router(knowledge_graph_router, tags=["knowledge-graph"])
router.include_router(rag_router, tags=["rag"])
router.include_router(diagnostic_card_router, tags=["diagnostic-card"])
router.include_router(risk_review_router, tags=["risk-review"])
router.include_router(consultations_router, tags=["consultations"])
router.include_router(patients_router, tags=["patients"])
