"""
知识图谱 API 路由
"""
from fastapi import APIRouter

from app.api.schemas.knowledge_graph import (
    KnowledgeGraphRequest,
    KnowledgeGraphResponse,
    PathQueryRequest,
    PathQueryResponse,
    NeighborQueryRequest,
    NeighborQueryResponse,
)
from app.modules.knowledge.knowledge_graph import (
    build_knowledge_graph_from_text,
    KnowledgeGraph,
)

router = APIRouter(prefix='/knowledge-graph')


@router.post('/build', response_model=KnowledgeGraphResponse)
def build_graph(payload: KnowledgeGraphRequest):
    """
    从文本构建知识图谱
    """
    result = build_knowledge_graph_from_text(payload.text)
    return result


@router.post('/paths', response_model=PathQueryResponse)
def find_paths(payload: PathQueryRequest):
    """
    查找两个实体之间的路径

    注意：需要先构建图谱，此接口暂不支持持久化图谱
    """
    # 简化版：返回空结果
    # 完整版需要实现图谱持久化
    return {
        "paths": [],
        "count": 0
    }


@router.post('/neighbors', response_model=NeighborQueryResponse)
def get_neighbors(payload: NeighborQueryRequest):
    """
    获取实体的邻居节点

    注意：需要先构建图谱，此接口暂不支持持久化图谱
    """
    # 简化版：返回空结果
    # 完整版需要实现图谱持久化
    return {
        "entity": payload.entity,
        "neighbors": [],
        "count": 0
    }
