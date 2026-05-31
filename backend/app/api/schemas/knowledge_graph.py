"""
知识图谱相关的 Pydantic 模型
"""
from pydantic import BaseModel, Field


class GraphNode(BaseModel):
    """图谱节点"""
    id: str
    text: str
    type: str


class GraphEdge(BaseModel):
    """图谱边"""
    source: str
    target: str
    type: str
    label: str
    weight: float = 0.5  # 关系权重，范围 0.0-1.0，默认 0.5


class GraphStats(BaseModel):
    """图谱统计"""
    node_count: int
    edge_count: int


class GraphData(BaseModel):
    """图谱数据"""
    nodes: list[GraphNode]
    edges: list[GraphEdge]
    stats: GraphStats


class KnowledgeGraphRequest(BaseModel):
    """知识图谱构建请求"""
    text: str = Field(..., description="医疗文本")


class Entity(BaseModel):
    """实体"""
    id: str
    text: str
    type: str


class Relation(BaseModel):
    """关系"""
    source: str
    target: str
    type: str
    label: str
    weight: float = 0.5  # 关系权重，范围 0.0-1.0，默认 0.5


class ExtractionResult(BaseModel):
    """提取结果"""
    entities: list[Entity]
    relations: list[Relation]


class KnowledgeGraphResponse(BaseModel):
    """知识图谱响应"""
    graph: GraphData
    extraction: ExtractionResult
    error: str | None = None


class PathQueryRequest(BaseModel):
    """路径查询请求"""
    source: str = Field(..., description="源实体")
    target: str = Field(..., description="目标实体")
    max_length: int = Field(3, description="最大路径长度")


class PathQueryResponse(BaseModel):
    """路径查询响应"""
    paths: list[list[str]]
    count: int


class NeighborQueryRequest(BaseModel):
    """邻居查询请求"""
    entity: str = Field(..., description="实体文本")
    depth: int = Field(1, description="搜索深度")


class Neighbor(BaseModel):
    """邻居节点"""
    id: str
    text: str
    type: str
    relation: str


class NeighborQueryResponse(BaseModel):
    """邻居查询响应"""
    entity: str
    neighbors: list[Neighbor]
    count: int
    error: str | None = None
