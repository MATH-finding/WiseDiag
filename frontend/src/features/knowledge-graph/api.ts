/**
 * 知识图谱 API
 */

import { API_BASE_URL } from '../../shared/config/api'

export type GraphNode = {
  id: string
  text: string
  type: string
}

export type GraphEdge = {
  source: string
  target: string
  type: string
  label: string
  weight?: number  // 关系权重，范围 0.0-1.0
}

export type GraphStats = {
  node_count: number
  edge_count: number
}

export type GraphData = {
  nodes: GraphNode[]
  edges: GraphEdge[]
  stats: GraphStats
}

export type Entity = {
  id: string
  text: string
  type: string
}

export type Relation = {
  source: string
  target: string
  type: string
  label: string
  weight?: number  // 关系权重，范围 0.0-1.0
}

export type ExtractionResult = {
  entities: Entity[]
  relations: Relation[]
}

export type KnowledgeGraphResponse = {
  graph: GraphData
  extraction: ExtractionResult
  error?: string
}

export async function buildKnowledgeGraph(text: string): Promise<KnowledgeGraphResponse> {
  const response = await fetch(`${API_BASE_URL}/knowledge-graph/build`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ text }),
  })

  if (!response.ok) {
    throw new Error('知识图谱构建失败')
  }

  return response.json()
}
