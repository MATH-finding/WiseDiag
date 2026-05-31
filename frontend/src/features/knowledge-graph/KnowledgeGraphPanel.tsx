/**
 * 知识图谱可视化组件 - 力导向图
 */
import { useState, useRef, useCallback, useEffect } from 'react'
import ForceGraph2D from 'react-force-graph-2d'
import { buildKnowledgeGraph, type KnowledgeGraphResponse, type GraphNode, type GraphEdge } from './api'

type KnowledgeGraphPanelProps = {
  text: string
}

const NODE_TYPE_COLORS: Record<string, string> = {
  disease: '#dc3545',
  symptom: '#fd7e14',
  medication: '#28a745',
  examination: '#007bff',
  body_part: '#6c757d',
  treatment: '#17a2b8',
}

const NODE_TYPE_LABELS: Record<string, string> = {
  disease: '疾病',
  symptom: '症状',
  medication: '药物',
  examination: '检查',
  body_part: '身体部位',
  treatment: '治疗方法',
}

export function KnowledgeGraphPanel({ text }: KnowledgeGraphPanelProps) {
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<KnowledgeGraphResponse | null>(null)
  const [error, setError] = useState<string | null>(null)
  const graphRef = useRef<any>(null)

  async function handleBuild() {
    if (!text.trim()) {
      setError('请先输入临床文本')
      return
    }

    setLoading(true)
    setError(null)

    try {
      const response = await buildKnowledgeGraph(text)
      setResult(response)
      if (response.error) {
        setError(response.error)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : '知识图谱构建失败')
      setResult(null)
    } finally {
      setLoading(false)
    }
  }

  // 转换数据格式为 react-force-graph-2d 需要的格式
  const graphData = result && !result.error ? {
    nodes: result.graph.nodes.map((node: GraphNode) => ({
      id: node.id,
      name: node.text,
      type: node.type,
      color: NODE_TYPE_COLORS[node.type] || '#6c757d',
    })),
    links: result.graph.edges.map((edge: GraphEdge) => ({
      source: edge.source,
      target: edge.target,
      label: edge.label,
      weight: edge.weight || 0.5,  // 添加权重字段
    })),
  } : { nodes: [], links: [] }

  // 配置 d3 力导向图的力参数
  useEffect(() => {
    if (graphRef.current) {
      // 设置链接距离
      graphRef.current.d3Force('link').distance((link: any) => {
        // 根据权重调整距离：权重越高，距离越近
        const weight = link.weight || 0.5
        return (150 / weight) * 0.6  // 缩短为原来的 0.6 倍
      })

      // 设置节点间排斥力
      graphRef.current.d3Force('charge').strength(-480)  // -800 * 0.6

      // 重新加热模拟
      graphRef.current.d3ReheatSimulation()
    }
  }, [graphData])

  const nodeCanvasObject = useCallback((node: any, ctx: CanvasRenderingContext2D) => {
    const label = node.name
    // 固定字体大小为 11px，不随缩放变化
    const fontSize = 11
    ctx.font = `${fontSize}px Arial, sans-serif`
    const textWidth = ctx.measureText(label).width
    const bckgDimensions = [textWidth + 6, fontSize + 4]

    // 绘制节点圆形
    ctx.beginPath()
    ctx.arc(node.x, node.y, 6, 0, 2 * Math.PI, false)
    ctx.fillStyle = node.color
    ctx.fill()
    ctx.strokeStyle = '#fff'
    ctx.lineWidth = 2
    ctx.stroke()

    // 绘制文字背景
    ctx.fillStyle = 'rgba(255, 255, 255, 0.95)'
    ctx.fillRect(
      node.x - bckgDimensions[0] / 2,
      node.y + 10,
      bckgDimensions[0],
      bckgDimensions[1]
    )

    // 绘制文字
    ctx.textAlign = 'center'
    ctx.textBaseline = 'top'
    ctx.fillStyle = '#333'
    ctx.fillText(label, node.x, node.y + 12)
  }, [])

  const linkCanvasObject = useCallback((link: any, ctx: CanvasRenderingContext2D) => {
    const start = link.source
    const end = link.target
    const weight = link.weight || 0.5

    // 根据权重计算线宽（权重越高，线越粗）
    const lineWidth = 1 + weight * 3  // 范围：1-4px

    // 根据权重计算颜色（权重越高，颜色越深）
    const grayValue = Math.floor(208 - weight * 80)  // 范围：#d0d0d0 到 #808080
    const strokeColor = `rgb(${grayValue}, ${grayValue}, ${grayValue})`

    // 绘制连线
    ctx.beginPath()
    ctx.moveTo(start.x, start.y)
    ctx.lineTo(end.x, end.y)
    ctx.strokeStyle = strokeColor
    ctx.lineWidth = lineWidth
    ctx.stroke()

    // 绘制箭头
    const arrowLength = 10
    const arrowWidth = 5
    const angle = Math.atan2(end.y - start.y, end.x - start.x)

    ctx.save()
    ctx.translate(end.x, end.y)
    ctx.rotate(angle)
    ctx.beginPath()
    ctx.moveTo(-6, 0)
    ctx.lineTo(-arrowLength - 6, arrowWidth)
    ctx.lineTo(-arrowLength - 6, -arrowWidth)
    ctx.closePath()
    ctx.fillStyle = strokeColor
    ctx.fill()
    ctx.restore()

    // 绘制关系标签（包含权重信息）
    if (link.label) {
      const midX = (start.x + end.x) / 2
      const midY = (start.y + end.y) / 2
      const fontSize = 10
      ctx.font = `${fontSize}px Arial, sans-serif`
      const labelText = `${link.label} (${weight.toFixed(2)})`
      const textWidth = ctx.measureText(labelText).width

      ctx.fillStyle = 'rgba(255, 255, 255, 0.95)'
      ctx.fillRect(midX - textWidth / 2 - 3, midY - fontSize / 2 - 2, textWidth + 6, fontSize + 4)

      ctx.textAlign = 'center'
      ctx.textBaseline = 'middle'
      ctx.fillStyle = '#555'
      ctx.fillText(labelText, midX, midY)
    }
  }, [])

  return (
    <div className="knowledge-graph-panel">
      {!result ? (
        <div style={{ textAlign: 'center', padding: '2rem 0' }}>
          <p className="page-card__description" style={{ marginBottom: '1rem' }}>
            点击下方按钮，AI 将自动分析病史文本，构建医疗实体关系图谱
          </p>
          <button
            type="button"
            className="primary-button"
            onClick={handleBuild}
            disabled={loading || !text.trim()}
          >
            {loading ? 'AI 分析中...' : '构建知识图谱'}
          </button>
        </div>
      ) : (
        <>
          <div style={{ marginBottom: '1rem' }}>
            <button
              type="button"
              className="secondary-button"
              onClick={handleBuild}
              disabled={loading}
              style={{ width: '100%' }}
            >
              {loading ? '重新分析中...' : '重新分析'}
            </button>

            <div className="summary-note" style={{ marginTop: '0.75rem', marginBottom: 0 }}>
              <p style={{ margin: 0 }}>
                识别到 <strong style={{ color: '#1890ff' }}>{result.graph.stats.node_count}</strong> 个实体，
                <strong style={{ color: '#52c41a' }}>{result.graph.stats.edge_count}</strong> 个关系
              </p>
            </div>
          </div>

          {error && <p className="status-error">{error}</p>}

          {result.graph.nodes.length > 0 ? (
            <div style={{
              border: '1px solid #e0e0e0',
              borderRadius: '8px',
              overflow: 'hidden',
              boxShadow: '0 2px 8px rgba(0,0,0,0.06)'
            }}>
              <ForceGraph2D
                ref={graphRef}
                graphData={graphData}
                nodeCanvasObject={nodeCanvasObject}
                linkCanvasObject={linkCanvasObject}
                width={800}
                height={500}
                backgroundColor="#fafafa"
                nodeRelSize={8}
                linkDirectionalArrowLength={0}
                linkDirectionalArrowRelPos={1}
                cooldownTicks={300}
                warmupTicks={100}
                d3AlphaDecay={0.01}
                d3VelocityDecay={0.2}
                onEngineStop={() => graphRef.current?.zoomToFit(400, 100)}
              />

              {/* 图例 */}
              <div style={{
                padding: '1rem',
                backgroundColor: 'white',
                borderTop: '1px solid #e0e0e0'
              }}>
                <div style={{
                  display: 'flex',
                  flexWrap: 'wrap',
                  gap: '1rem',
                  fontSize: '0.85rem',
                  justifyContent: 'center'
                }}>
                  {Object.entries(NODE_TYPE_COLORS).map(([type, color]) => (
                    <div key={type} style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: '0.5rem',
                      padding: '0.25rem 0.75rem',
                      backgroundColor: '#f5f5f5',
                      borderRadius: '12px'
                    }}>
                      <div style={{
                        width: '10px',
                        height: '10px',
                        borderRadius: '50%',
                        backgroundColor: color
                      }} />
                      <span style={{ fontWeight: 500 }}>{NODE_TYPE_LABELS[type] || type}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          ) : (
            <div style={{
              textAlign: 'center',
              padding: '3rem 1rem',
              backgroundColor: '#fafafa',
              borderRadius: '8px',
              border: '1px dashed #d9d9d9'
            }}>
              <p className="page-card__description" style={{ margin: 0 }}>
                未识别到医疗实体和关系，请补充更详细的病史信息
              </p>
            </div>
          )}
        </>
      )}
    </div>
  )
}
