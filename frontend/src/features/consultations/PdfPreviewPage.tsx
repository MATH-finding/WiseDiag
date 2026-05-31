import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'

import { exportConsultationPdf } from '../patients/api'

export function PdfPreviewPage() {
  const { consultationId } = useParams<{ consultationId: string }>()
  const navigate = useNavigate()
  const [pdfUrl, setPdfUrl] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!consultationId) {
      setError('缺少问诊记录 ID')
      setLoading(false)
      return
    }

    let cancelled = false
    let objectUrl: string | null = null

    setLoading(true)
    setError('')

    exportConsultationPdf(consultationId)
      .then(({ blob }) => {
        if (cancelled) {
          return
        }
        objectUrl = window.URL.createObjectURL(blob)
        setPdfUrl(objectUrl)
      })
      .catch((err: unknown) => {
        if (cancelled) {
          return
        }
        setError(err instanceof Error ? err.message : '加载 PDF 失败，请稍后重试。')
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false)
        }
      })

    return () => {
      cancelled = true
      if (objectUrl) {
        window.URL.revokeObjectURL(objectUrl)
      }
    }
  }, [consultationId])

  return (
    <div className="page-stack page-stack--compact">
      <section className="hero-section">
        <div className="editorial-header">
          <button type="button" className="secondary-button pdf-back-button" onClick={() => navigate(-1)}>
            返回
          </button>
          <span className="editorial-kicker">问诊报告</span>
          <h2 className="dashboard-title">PDF 预览</h2>
          <p className="hero-copy">在下方查看当前问诊报告的 PDF 内容，可使用浏览器打印或另存功能。</p>
        </div>
      </section>

      <section className="section-block">
        <section className="page-card">
          {loading ? (
            <div className="pdf-preview-placeholder">
              <p className="page-card__description">PDF 加载中，请稍候…</p>
            </div>
          ) : error ? (
            <div className="pdf-preview-placeholder">
              <p className="status-error">{error}</p>
            </div>
          ) : pdfUrl ? (
            <div className="pdf-preview-container">
              <iframe
                src={pdfUrl}
                title="问诊报告预览"
                className="pdf-preview-iframe"
              />
            </div>
          ) : null}
        </section>
      </section>
    </div>
  )
}
