"""
知识图谱构建与查询模块
使用 NetworkX 构建医疗知识图谱，支持实体关系提取和图谱可视化
"""
import json
from typing import Any
import networkx as nx
from openai import OpenAI

from app.core.settings import settings


class KnowledgeGraph:
    """医疗知识图谱"""

    def __init__(self):
        self.client = OpenAI(
            api_key=settings.llm_api_key,
            base_url=settings.llm_base_url,
        )
        self.model_name = settings.llm_chat_model
        self.graph = nx.DiGraph()

    def extract_entities_and_relations(self, text: str) -> dict[str, Any]:
        """
        从文本中提取实体和关系

        Args:
            text: 医疗文本

        Returns:
            包含实体和关系的字典
        """
        prompt = f"""你是医疗知识图谱构建专家。请从以下医疗文本中精确提取实体和它们之间的关系，并为每个关系赋予权重。

文本：
{text}

提取要求：
1. 实体（entities）：
   - disease（疾病）：如急性心肌梗死、不稳定型心绞痛、主动脉夹层、高血压等
   - symptom（症状）：如胸痛、放射痛、出汗、恶心、气促等
   - medication（药物）：如阿司匹林、他汀类、硝酸甘油、降压药等
   - examination（检查）：如心电图、肌钙蛋白、D-二聚体、CT、超声等
   - body_part（身体部位）：如胸部、心脏、左臂、头部、腹部等
   - treatment（治疗方法）：如介入治疗、溶栓、手术、保守治疗等

2. 关系（relations）及权重（weight）：
   症状→疾病关系：
   - high_risk_association（高风险关联）：症状强烈提示某疾病，权重 0.7-0.9
     例：胸痛 → 急性心肌梗死（权重 0.7）
   - specific_association（特异性关联）：症状对疾病有高度特异性，权重 0.8-1.0
     例：放射痛(左臂) → 急性心肌梗死（权重 0.85）

   疾病→检查关系：
   - recommended_exam（推荐检查）：疾病的首选检查，权重 0.7-1.0
     例：急性心肌梗死 → 心电图（权重 0.9）

   疾病→药物关系：
   - first_line_drug（一线用药）：疾病的首选药物，权重 0.8-1.0
     例：急性心肌梗死 → 阿司匹林（权重 0.9）

   传统关系（保持兼容）：
   - has_symptom（有症状）：疾病 → 症状，权重 0.5-0.8
   - treated_by（治疗方法）：疾病 → 药物/治疗，权重 0.5-0.8
   - causes（导致）：疾病 → 症状/并发症，权重 0.5-0.8
   - diagnosed_by（诊断方法）：疾病 → 检查，权重 0.5-0.8
   - affects（影响部位）：疾病/症状 → 身体部位，权重 0.3-0.6
   - located_in（位于）：症状 → 身体部位，权重 0.3-0.6
   - differential_diagnosis（鉴别诊断）：疾病 ↔ 疾病，权重 0.5-0.8

3. 提取原则：
   - 只提取文本中明确提到的实体，不要推测
   - 每个实体必须有唯一的 id（如 e1, e2, e3...）
   - 实体文本要简洁（2-6个字），避免冗长描述
   - 关系必须基于文本中的实际语义，不要臆造
   - 优先提取核心医疗实体（疾病、症状、药物、检查）
   - 权重反映临床重要性：特异性越高、临床价值越大，权重越高

返回格式（严格JSON）：
{{
  "entities": [
    {{"id": "e1", "text": "急性心肌梗死", "type": "disease"}},
    {{"id": "e2", "text": "胸痛", "type": "symptom"}},
    {{"id": "e3", "text": "心电图", "type": "examination"}},
    {{"id": "e4", "text": "阿司匹林", "type": "medication"}}
  ],
  "relations": [
    {{"source": "e2", "target": "e1", "type": "high_risk_association", "label": "高风险关联", "weight": 0.7}},
    {{"source": "e1", "target": "e3", "type": "recommended_exam", "label": "推荐检查", "weight": 0.9}},
    {{"source": "e1", "target": "e4", "type": "first_line_drug", "label": "一线用药", "weight": 0.9}}
  ]
}}

请直接返回 JSON，不要添加任何其他说明文字。"""

        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
                temperature=0.1,
                max_tokens=2000,
            )

            content = response.choices[0].message.content
            print(f"[DEBUG] LLM response content: {content}")  # 调试日志

            if not content or content.strip() == "":
                return {
                    "entities": [],
                    "relations": [],
                    "error": "LLM 返回空内容"
                }

            # 去除 markdown 代码块标记
            content = content.strip()
            if content.startswith("```json"):
                content = content[7:]  # 去除 ```json
            if content.startswith("```"):
                content = content[3:]  # 去除 ```
            if content.endswith("```"):
                content = content[:-3]  # 去除结尾的 ```
            content = content.strip()

            result = json.loads(content)
            return result

        except json.JSONDecodeError as e:
            return {
                "entities": [],
                "relations": [],
                "error": f"JSON 解析失败: {str(e)}"
            }
        except Exception as e:
            return {
                "entities": [],
                "relations": [],
                "error": f"提取失败: {str(e)}"
            }

    def build_graph(self, entities: list[dict], relations: list[dict]) -> None:
        """
        构建知识图谱

        Args:
            entities: 实体列表
            relations: 关系列表
        """
        # 添加节点
        for entity in entities:
            self.graph.add_node(
                entity["id"],
                text=entity["text"],
                type=entity["type"]
            )

        # 添加边
        for relation in relations:
            self.graph.add_edge(
                relation["source"],
                relation["target"],
                type=relation["type"],
                label=relation.get("label", relation["type"]),
                weight=relation.get("weight", 0.5)  # 添加权重支持
            )

    def get_graph_data(self) -> dict[str, Any]:
        """
        获取图谱数据（用于前端可视化）

        Returns:
            包含节点和边的字典
        """
        nodes = []
        for node_id, data in self.graph.nodes(data=True):
            nodes.append({
                "id": node_id,
                "text": data.get("text", node_id),
                "type": data.get("type", "unknown")
            })

        edges = []
        for source, target, data in self.graph.edges(data=True):
            edges.append({
                "source": source,
                "target": target,
                "type": data.get("type", "unknown"),
                "label": data.get("label", ""),
                "weight": data.get("weight", 0.5)  # 添加权重字段
            })

        return {
            "nodes": nodes,
            "edges": edges,
            "stats": {
                "node_count": self.graph.number_of_nodes(),
                "edge_count": self.graph.number_of_edges()
            }
        }

    def find_paths(self, source_text: str, target_text: str, max_length: int = 3) -> list[list[str]]:
        """
        查找两个实体之间的路径

        Args:
            source_text: 源实体文本
            target_text: 目标实体文本
            max_length: 最大路径长度

        Returns:
            路径列表
        """
        # 查找匹配的节点ID
        source_id = None
        target_id = None

        for node_id, data in self.graph.nodes(data=True):
            if data.get("text") == source_text:
                source_id = node_id
            if data.get("text") == target_text:
                target_id = node_id

        if not source_id or not target_id:
            return []

        try:
            # 查找所有简单路径
            paths = list(nx.all_simple_paths(
                self.graph,
                source=source_id,
                target=target_id,
                cutoff=max_length
            ))

            # 转换为文本路径
            text_paths = []
            for path in paths:
                text_path = [
                    self.graph.nodes[node_id].get("text", node_id)
                    for node_id in path
                ]
                text_paths.append(text_path)

            return text_paths

        except nx.NetworkXNoPath:
            return []

    def get_neighbors(self, entity_text: str, depth: int = 1) -> dict[str, Any]:
        """
        获取实体的邻居节点

        Args:
            entity_text: 实体文本
            depth: 搜索深度

        Returns:
            邻居信息
        """
        # 查找节点ID
        node_id = None
        for nid, data in self.graph.nodes(data=True):
            if data.get("text") == entity_text:
                node_id = nid
                break

        if not node_id:
            return {"neighbors": [], "error": "实体未找到"}

        # 获取邻居
        neighbors = []
        visited = {node_id}
        current_level = [node_id]

        for _ in range(depth):
            next_level = []
            for current in current_level:
                for neighbor in self.graph.neighbors(current):
                    if neighbor not in visited:
                        visited.add(neighbor)
                        next_level.append(neighbor)

                        # 获取边信息
                        edge_data = self.graph.edges[current, neighbor]
                        neighbor_data = self.graph.nodes[neighbor]

                        neighbors.append({
                            "id": neighbor,
                            "text": neighbor_data.get("text", neighbor),
                            "type": neighbor_data.get("type", "unknown"),
                            "relation": edge_data.get("label", edge_data.get("type", ""))
                        })

            current_level = next_level

        return {
            "entity": entity_text,
            "neighbors": neighbors,
            "count": len(neighbors)
        }


def build_knowledge_graph_from_text(text: str) -> dict[str, Any]:
    """
    从文本构建知识图谱

    Args:
        text: 医疗文本

    Returns:
        图谱数据
    """
    kg = KnowledgeGraph()

    # 提取实体和关系
    extraction = kg.extract_entities_and_relations(text)

    if "error" in extraction:
        return {
            "graph": {"nodes": [], "edges": [], "stats": {"node_count": 0, "edge_count": 0}},
            "extraction": extraction,
            "error": extraction["error"]
        }

    # 构建图谱
    kg.build_graph(extraction["entities"], extraction["relations"])

    # 获取图谱数据
    graph_data = kg.get_graph_data()

    return {
        "graph": graph_data,
        "extraction": extraction
    }
