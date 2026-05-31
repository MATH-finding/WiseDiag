import { useEffect, useRef, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'

import { getRagDocumentFile } from './api'

export function RagPdfPreviewPage() {
  const { slug } = useParams<{ slug: string }>()
  const navigate = useNavigate()
  const [pdfUrl, setPdfUrl] = useState<string | null>(null)
  const [done, setDone] = useState(false)
  const [error, setError] = useState('')
  const missingSlug = !slug
  const loading = !missingSlug && !done
  const objectUrlRef = useRef<string | null>(null)

  useEffect(() => {
    if (!slug) {
      return
    }

    let cancelled = false

    getRagDocumentFile(slug)
      .then(({ blob }) => {
        if (cancelled) {
          return
        }
        const url = window.URL.createObjectURL(blob)
        objectUrlRef.current = url
        setPdfUrl(url)
      })
      .catch((err: unknown) => {
        if (cancelled) {
          return
        }
        setError(err instanceof Error ? err.message : '加载 PDF 失败，请稍后重试。')
      })
      .finally(() => {
        if (!cancelled) {
          setDone(true)
        }
      })

    return () => {
      cancelled = true
      if (objectUrlRef.current) {
        window.URL.revokeObjectURL(objectUrlRef.current)
        objectUrlRef.current = null
      }
    }
  }, [slug])

  return (
    <div className="page-stack page-stack--compact">
      <section className="hero-section">
        <div className="editorial-header">
          <button type="button" className="secondary-button pdf-back-button" onClick={() => navigate(-1)}>
            返回
          </button>
          <span className="editorial-kicker">资料库</span>
          <h2 className="dashboard-title">PDF 预览</h2>
          <p className="hero-copy">在下方查看当前资料的原始 PDF，可使用浏览器打印或另存功能。</p>
        </div>
      </section>

      <section className="section-block">
        <section className="page-card">
          {missingSlug ? (
            <div className="pdf-preview-placeholder">
              <p className="status-error">缺少资料标识</p>
            </div>
          ) : loading ? (
            <div className="pdf-preview-placeholder">
              <p className="page-card__description">PDF 加载中，请稍候…</p>
            </div>
          ) : error ? (
            <div className="pdf-preview-placeholder">
              <p className="status-error">{error}</p>
            </div>
          ) : pdfUrl ? (
            <div className="pdf-preview-container">
              <iframe src={pdfUrl} title="资料 PDF 预览" className="pdf-preview-iframe" />
            </div>
          ) : null}
        </section>
      </section>
    </div>
  )
}
