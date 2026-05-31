/**
 * 医疗实体识别组件
 */
import { useState } from 'react'
import { extractMedicalEntities, type NERResponse } from './api'

type NERPanelProps = {
  text: string
  onExtract?: (result: NERResponse) => void
}

const ENTITY_TYPE_LABELS: Record<string, string> = {
  symptom: '症状',
  disease: '疾病',
  medication: '药物',
  examination: '检查',
  vital_sign: '生命体征',
  body_part: '身体部位',
}

const ENTITY_TYPE_COLORS: Record<string, string> = {
  symptom: '#dc3545',
  disease: '#fd7e14',
  medication: '#28a745',
  examination: '#007bff',
  vital_sign: '#6f42c1',
  body_part: '#6c757d',
}

export function NERPanel({ text, onExtract }: NERPanelProps) {
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<NERResponse | null>(null)
  const [error, setError] = useState<string | null>(null)

  async function handleExtract() {
    if (!text.trim()) {
      setError('请先输入临床文本')
      return
    }

    setLoading(true)
    setError(null)

    try {
      const response = await extractMedicalEntities(text)
      setResult(response)
      if (onExtract) {
        onExtract(response)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : '实体识别失败')
      setResult(null)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="ner-panel">
      <div className="page-card__actions">
        <button
          type="button"
          className="primary-button"
          onClick={handleExtract}
          disabled={loading || !text.trim()}
        >
          {loading ? '识别中...' : '提取医疗实体'}
        </button>
      </div>

      {error && <p className="status-error">{error}</p>}

      {result && (
        <>
          <div className="summary-note" style={{ marginTop: '1rem' }}>
            <p>{result.summary}</p>
          </div>

          {result.entities.length > 0 && (
            <div style={{ marginTop: '1rem' }}>
              <h3 style={{ fontSize: '0.9rem', marginBottom: '0.75rem' }}>识别结果：</h3>

              {Object.entries(result.grouped).map(([type, entities]) => {
                if (entities.length === 0) return null

                return (
                  <div key={type} style={{ marginBottom: '1rem' }}>
                    <h4
                      style={{
                        fontSize: '0.85rem',
                        color: ENTITY_TYPE_COLORS[type] || '#333',
                        marginBottom: '0.5rem',
                        fontWeight: 600,
                      }}
                    >
                      {ENTITY_TYPE_LABELS[type] || type}
                    </h4>
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem' }}>
                      {entities.map((entity, index) => (
                        <span
                          key={index}
                          style={{
                            display: 'inline-block',
                            padding: '0.25rem 0.75rem',
                            backgroundColor: ENTITY_TYPE_COLORS[type] || '#6c757d',
                            color: 'white',
                            borderRadius: '12px',
                            fontSize: '0.85rem',
                            fontWeight: 500,
                          }}
                          title={`置信度: ${(entity.confidence * 100).toFixed(0)}% | 上下文: ${entity.context}`}
                        >
                          {entity.text}
                        </span>
                      ))}
                    </div>
                  </div>
                )
              })}
            </div>
          )}

          {result.entities.length === 0 && (
            <p className="page-card__description" style={{ marginTop: '1rem' }}>
              未识别到医疗实体
            </p>
          )}
        </>
      )}
    </div>
  )
}
