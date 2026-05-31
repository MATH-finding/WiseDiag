import { useCallback, useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'

import { useAuth } from '../auth/auth'
import {
  deleteRagDocument,
  downloadRagDocument,
  getRagDocument,
  importRagPdf,
  listRagDocuments,
  updateRagDocument,
  type RagDocumentImportResponse,
  type RagDocumentListParams,
  type RagDocumentRecord,
} from './api'

type LoadState = 'idle' | 'loading' | 'success' | 'error'
type PublishFilter = 'all' | 'published' | 'unpublished'
type RetrievalFilter = 'all' | 'enabled' | 'disabled'

const PAGE_SIZE = 20
const IMPORT_POLL_INTERVAL_MS = 2500

type DocumentFilterState = {
  search: string
  category: string
  published: PublishFilter
  retrieval: RetrievalFilter
}

type DocumentEditorState = {
  title: string
  category: string
  tagsText: string
  summary: string
  isPublished: boolean
  isRetrievalEnabled: boolean
}

const defaultFilters: DocumentFilterState = {
  search: '',
  category: '',
  published: 'all',
  retrieval: 'all',
}

const emptyEditorState: DocumentEditorState = {
  title: '',
  category: '',
  tagsText: '',
  summary: '',
  isPublished: false,
  isRetrievalEnabled: false,
}

function buildEditorState(document: RagDocumentRecord): DocumentEditorState {
  return {
    title: document.title,
    category: document.category,
    tagsText: document.tags.join('，'),
    summary: document.summary,
    isPublished: document.isPublished,
    isRetrievalEnabled: document.isRetrievalEnabled,
  }
}

export function RagLibraryPage() {
  const navigate = useNavigate()
  const { can } = useAuth()
  const canManageLibrary = can('rag.library.manage')
  const [documents, setDocuments] = useState<RagDocumentRecord[]>([])
  const [categoryOptions, setCategoryOptions] = useState<string[]>([])
  const [filterForm, setFilterForm] = useState<DocumentFilterState>(defaultFilters)
  const [activeFilters, setActiveFilters] = useState<DocumentFilterState>(defaultFilters)
  const [selectedDocumentSlug, setSelectedDocumentSlug] = useState('')
  const [documentDetail, setDocumentDetail] = useState<RagDocumentRecord | null>(null)
  const [editorDraft, setEditorDraft] = useState<DocumentEditorState | null>(null)
  const [listLoadState, setListLoadState] = useState<LoadState>('idle')
  const [detailLoadState, setDetailLoadState] = useState<LoadState>('idle')
  const [saveLoadState, setSaveLoadState] = useState<LoadState>('idle')
  const [deleteLoadState, setDeleteLoadState] = useState<LoadState>('idle')
  const [downloadLoadState, setDownloadLoadState] = useState<LoadState>('idle')
  const [importLoadState, setImportLoadState] = useState<LoadState>('idle')
  const [listError, setListError] = useState('')
  const [detailError, setDetailError] = useState('')
  const [actionError, setActionError] = useState('')
  const [actionSuccess, setActionSuccess] = useState('')
  const [importError, setImportError] = useState('')
  const [importSuccess, setImportSuccess] = useState('')
  const [selectedImportFile, setSelectedImportFile] = useState<File | null>(null)
  const [activeImportFile, setActiveImportFile] = useState<{ name: string; size: number } | null>(null)
  const [activeImportDocument, setActiveImportDocument] = useState<RagDocumentRecord | null>(null)
  const [importStartedAt, setImportStartedAt] = useState<number | null>(null)
  const [importElapsedSeconds, setImportElapsedSeconds] = useState(0)
  const [lastImportSummary, setLastImportSummary] = useState<RagDocumentImportResponse | null>(null)
  const [currentPage, setCurrentPage] = useState(1)
  const [pageInput, setPageInput] = useState('1')
  const [totalCount, setTotalCount] = useState(0)

  const totalPages = Math.max(1, Math.ceil(totalCount / PAGE_SIZE))
  const visibleSelectedDocument = useMemo(
    () => documents.find((document) => document.slug === selectedDocumentSlug) ?? null,
    [documents, selectedDocumentSlug],
  )
  const currentDocument = selectedDocumentSlug ? documentDetail ?? visibleSelectedDocument : null
  const documentCountLabel = totalCount > 0 ? `${totalCount} 份资料` : '暂无资料'
  const filterSummary = useMemo(() => {
    const parts = []
    if (activeFilters.search.trim()) {
      parts.push(`关键词：${activeFilters.search.trim()}`)
    }
    if (activeFilters.category.trim()) {
      parts.push(`分类：${activeFilters.category.trim()}`)
    }
    if (activeFilters.published === 'published') {
      parts.push('仅看医生侧可见')
    }
    if (activeFilters.published === 'unpublished') {
      parts.push('仅看未上架')
    }
    if (activeFilters.retrieval === 'enabled') {
      parts.push('仅看参与检索')
    }
    if (activeFilters.retrieval === 'disabled') {
      parts.push('仅看未参与检索')
    }
    return parts.join(' · ') || '当前展示全部资料'
  }, [activeFilters])
  const categorySelectOptions = useMemo(() => {
    const values = new Set(categoryOptions)
    if (filterForm.category.trim()) {
      values.add(filterForm.category.trim())
    }
    return Array.from(values)
  }, [categoryOptions, filterForm.category])
  const derivedEditorState = useMemo(() => (currentDocument ? buildEditorState(currentDocument) : emptyEditorState), [currentDocument])
  const editorState = currentDocument ? editorDraft ?? derivedEditorState : emptyEditorState
  const canEnableRetrieval = !!currentDocument && currentDocument.importStatus === 'ready' && editorState.isPublished
  const importStageLabel = useMemo(
    () => getImportProgressTitle(activeImportDocument?.importStatus ?? ''),
    [activeImportDocument?.importStatus],
  )
  const importStageDescription = useMemo(
    () => getImportProgressDescription(activeImportDocument?.importStatus ?? ''),
    [activeImportDocument?.importStatus],
  )
  const importElapsedLabel = useMemo(() => formatElapsedSeconds(importElapsedSeconds), [importElapsedSeconds])
  const importDisplayFile = activeImportFile ?? (selectedImportFile ? { name: selectedImportFile.name, size: selectedImportFile.size } : null)

  const refreshDocuments = useCallback(
    async (options?: { page?: number; preferredSelectedSlug?: string | null; autoSelectFirst?: boolean }) => {
      const page = options?.page ?? 1
      const preferredSelectedSlug = options?.preferredSelectedSlug
      const autoSelectFirst = options?.autoSelectFirst ?? true
      try {
        setListLoadState('loading')
        setListError('')

        const listParams: RagDocumentListParams = {
          search: activeFilters.search,
          category: activeFilters.category,
          published: activeFilters.published === 'all' ? undefined : activeFilters.published === 'published',
          retrievalEnabled: activeFilters.retrieval === 'all' ? undefined : activeFilters.retrieval === 'enabled',
          page,
          pageSize: PAGE_SIZE,
        }
        const categoryParams: RagDocumentListParams = canManageLibrary ? {} : { published: true }

        const [listResponse, categorySeedRecords] = await Promise.all([
          listRagDocuments(listParams),
          listRagDocuments(categoryParams),
        ])

        setDocuments(listResponse.items)
        setTotalCount(listResponse.total)
        setCategoryOptions(
          Array.from(
            new Set(
              categorySeedRecords.items
                .map((document) => document.category.trim())
                .filter((category) => category !== ''),
            ),
          ),
        )
        setCurrentPage(listResponse.page)
        setSelectedDocumentSlug((current) => {
          if (preferredSelectedSlug === null) {
            return ''
          }
          if (preferredSelectedSlug && listResponse.items.some((document) => document.slug === preferredSelectedSlug)) {
            return preferredSelectedSlug
          }
          if (current && listResponse.items.some((document) => document.slug === current)) {
            return current
          }
          return autoSelectFirst ? listResponse.items[0]?.slug ?? '' : ''
        })
        setEditorDraft(null)
        setListLoadState('success')
      } catch (err) {
        setDocuments([])
        setTotalCount(0)
        setCategoryOptions([])
        setSelectedDocumentSlug('')
        setListError(err instanceof Error ? err.message : '无法加载资料库。')
        setListLoadState('error')
      }
    },
    [activeFilters, canManageLibrary],
  )

  useEffect(() => {
    setPageInput(String(currentPage))
  }, [currentPage])

  useEffect(() => {
    let cancelled = false

    Promise.resolve().then(() => {
      if (!cancelled) {
        void refreshDocuments({ autoSelectFirst: false })
      }
    })

    return () => {
      cancelled = true
    }
  }, [refreshDocuments])

  useEffect(() => {
    let cancelled = false

    if (!selectedDocumentSlug) {
      return () => {
        cancelled = true
      }
    }

    Promise.resolve().then(() => {
      if (cancelled) {
        return
      }

      async function loadDocumentDetail() {
        try {
          setDetailLoadState('loading')
          setDetailError('')
          const document = await getRagDocument(selectedDocumentSlug)
          if (!cancelled) {
            setDocumentDetail(document)
            setDetailLoadState('success')
          }
        } catch (err) {
          if (!cancelled) {
            setDocumentDetail(null)
            setDetailError(err instanceof Error ? err.message : '无法加载资料详情。')
            setDetailLoadState('error')
          }
        }
      }

      void loadDocumentDetail()
    })

    return () => {
      cancelled = true
    }
  }, [selectedDocumentSlug])

  useEffect(() => {
    if (importStartedAt === null) {
      return
    }

    setImportElapsedSeconds(Math.max(0, Math.floor((Date.now() - importStartedAt) / 1000)))
    const timer = window.setInterval(() => {
      setImportElapsedSeconds(Math.max(0, Math.floor((Date.now() - importStartedAt) / 1000)))
    }, 1000)

    return () => {
      window.clearInterval(timer)
    }
  }, [importStartedAt])

  useEffect(() => {
    let cancelled = false

    if (importLoadState !== 'loading' || !activeImportDocument?.slug) {
      return () => {
        cancelled = true
      }
    }

    const importSlug = activeImportDocument.slug

    async function pollImportStatus() {
      try {
        const document = await getRagDocument(importSlug)
        if (cancelled) {
          return
        }

        setActiveImportDocument(document)
        setDocumentDetail((current) => (current?.slug === document.slug ? document : current))
        setDocuments((current) =>
          current.some((item) => item.slug === document.slug)
            ? current.map((item) => (item.slug === document.slug ? document : item))
            : current,
        )

        if (!isTerminalImportStatus(document.importStatus)) {
          return
        }

        setImportStartedAt(null)
        setLastImportSummary((current) =>
          current
            ? {
                ...current,
                document,
                chunkCount: document.chunkCount,
              }
            : current,
        )

        if (document.importStatus === 'failed') {
          setImportSuccess('')
          setImportError(document.importErrorMessage || '导入资料失败。')
          setImportLoadState('error')
        } else {
          setImportError('')
          setImportSuccess(buildImportCompletionMessage(document))
          setImportLoadState('success')
        }

        void refreshDocuments({ page: currentPage, autoSelectFirst: false })
      } catch (err) {
        if (cancelled) {
          return
        }
        setImportError(err instanceof Error ? err.message : '无法获取导入状态。')
        setImportSuccess('')
        setImportLoadState('error')
        setImportStartedAt(null)
      }
    }

    void pollImportStatus()
    const timer = window.setInterval(() => {
      void pollImportStatus()
    }, IMPORT_POLL_INTERVAL_MS)

    return () => {
      cancelled = true
      window.clearInterval(timer)
    }
  }, [activeImportDocument?.slug, currentPage, importLoadState, refreshDocuments])

  function updateFilterField<K extends keyof DocumentFilterState>(field: K, value: DocumentFilterState[K]) {
    setFilterForm((current) => ({
      ...current,
      [field]: value,
    }))
  }

  function updateEditorField<K extends keyof DocumentEditorState>(field: K, value: DocumentEditorState[K]) {
    setEditorDraft((currentDraft) => {
      const base = currentDraft ?? derivedEditorState
      if (field === 'isPublished' && value === false) {
        return {
          ...base,
          isPublished: false,
          isRetrievalEnabled: false,
        }
      }
      return {
        ...base,
        [field]: value,
      }
    })
    setActionError('')
    setActionSuccess('')
  }

  function handleApplyFilters(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setActiveFilters(filterForm)
    setCurrentPage(1)
    void refreshDocuments({ page: 1, autoSelectFirst: false })
  }

  function handleResetFilters() {
    setFilterForm(defaultFilters)
    setActiveFilters(defaultFilters)
    setCurrentPage(1)
    void refreshDocuments({ page: 1, autoSelectFirst: false })
  }

  function handlePageChange(page: number) {
    if (page < 1 || page > totalPages || page === currentPage) return
    setCurrentPage(page)
    void refreshDocuments({ page, autoSelectFirst: false })
    document.querySelector('.library-list-compact')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }

  function submitPageInput() {
    const nextPage = parseInt(pageInput, 10)
    if (Number.isNaN(nextPage)) {
      setPageInput(String(currentPage))
      return
    }

    const clampedPage = Math.min(Math.max(nextPage, 1), totalPages)
    setPageInput(String(clampedPage))
    handlePageChange(clampedPage)
  }

  async function handleSaveDocument(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!currentDocument) {
      return
    }

    try {
      setSaveLoadState('loading')
      setActionError('')
      setActionSuccess('')

      const updatedDocument = await updateRagDocument(currentDocument.slug, {
        title: editorState.title.trim(),
        category: editorState.category.trim(),
        tags: parseTagInput(editorState.tagsText),
        summary: editorState.summary.trim(),
        isPublished: editorState.isPublished,
        isRetrievalEnabled: canEnableRetrieval ? editorState.isRetrievalEnabled : false,
      })

      setDocumentDetail(updatedDocument)
      setEditorDraft(null)
      setActionSuccess('资料信息已更新。')
      setSaveLoadState('success')
      await refreshDocuments({ preferredSelectedSlug: updatedDocument.slug, page: currentPage })
    } catch (err) {
      setActionError(err instanceof Error ? err.message : '更新资料失败。')
      setSaveLoadState('error')
    }
  }

  async function handleDeleteDocument() {
    if (!currentDocument) {
      return
    }

    try {
      setDeleteLoadState('loading')
      setActionError('')
      setActionSuccess('')
      await deleteRagDocument(currentDocument.slug)
      setDocumentDetail(null)
      setEditorDraft(null)
      setActionSuccess('资料已删除。')
      setDeleteLoadState('success')
      const nextPage = documents.length === 1 && currentPage > 1 ? currentPage - 1 : currentPage
      await refreshDocuments({ preferredSelectedSlug: null, page: nextPage, autoSelectFirst: false })
    } catch (err) {
      setActionError(err instanceof Error ? err.message : '删除资料失败。')
      setDeleteLoadState('error')
    }
  }

  async function handleDownloadDocument() {
    if (!currentDocument) return
    try {
      setDownloadLoadState('loading')
      setActionError('')
      await downloadRagDocument(currentDocument.slug)
      setDownloadLoadState('success')
    } catch (err) {
      setActionError(err instanceof Error ? err.message : '无法下载当前 PDF。')
      setDownloadLoadState('error')
    }
  }

  function handlePreviewDocument() {
    if (!currentDocument) {
      return
    }
    navigate(`/rag/library/${currentDocument.slug}/pdf`)
  }

  async function handleImportDocument(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()

    if (!selectedImportFile) {
      setImportError('请先选择一个 PDF 文件。')
      setImportSuccess('')
      return
    }

    const fileToImport = selectedImportFile

    try {
      setImportLoadState('loading')
      setImportStartedAt(Date.now())
      setImportElapsedSeconds(0)
      setLastImportSummary(null)
      setImportError('')
      setImportSuccess('')
      setActiveImportFile({ name: fileToImport.name, size: fileToImport.size })
      setActiveImportDocument(null)

      const response = await importRagPdf(fileToImport)
      if (!response.success || !response.document) {
        throw new Error(response.message || '导入资料失败。')
      }

      setSelectedImportFile(null)
      setEditorDraft(null)
      setLastImportSummary(response)
      setActiveImportDocument(response.document)
      await refreshDocuments({ page: currentPage, autoSelectFirst: false })

      if (response.document.importStatus === 'failed') {
        setImportError(response.document.importErrorMessage || response.message || '导入资料失败。')
        setImportLoadState('error')
        setImportStartedAt(null)
        return
      }

      if (isTerminalImportStatus(response.document.importStatus)) {
        setImportSuccess(buildImportSuccessMessage(response))
        setImportLoadState('success')
        setImportStartedAt(null)
      }
    } catch (err) {
      const msg = err instanceof Error ? err.message : '导入资料失败。'
      setImportError(msg)
      setImportSuccess('')
      setActiveImportFile(null)
      setActiveImportDocument(null)
      setImportLoadState('error')
      setImportStartedAt(null)
    }
  }

  return (
    <div className="page-stack page-stack--compact">
      <section className="hero-section">
        <div className="editorial-header">
          <span className="editorial-kicker">资料库</span>
          <h2 className="dashboard-title">围绕当前临床依据体系查看、筛选与维护资料</h2>
          <p className="hero-copy">医生可查看资料详情，管理员可完成导入、上架与检索控制。</p>
        </div>
      </section>

      <section className="section-block intake-layout editorial-split">
        <div className="intake-main patients-main-column">
          <section className="page-card">
            <div className="workspace-header">
              <div>
                <h2>资料列表</h2>
                <p className="page-card__description">先按关键词或分类定位当前需要查看的资料。</p>
              </div>
            </div>

            <form className="intake-form-grid library-filter-grid" onSubmit={handleApplyFilters}>
              <label className="form-field form-field--full">
                <span>关键词</span>
                <input
                  type="text"
                  value={filterForm.search}
                  onChange={(event) => updateFilterField('search', event.target.value)}
                  placeholder="搜索标题、标签、摘要或来源文件"
                  maxLength={120}
                />
              </label>

              <label className="form-field">
                <span>分类</span>
                <select
                  value={filterForm.category}
                  onChange={(event) => updateFilterField('category', event.target.value)}
                >
                  <option value="">全部分类</option>
                  {categorySelectOptions.map((category) => (
                    <option key={category} value={category}>
                      {category}
                    </option>
                  ))}
                </select>
              </label>

              {canManageLibrary ? (
                <>
                  <label className="form-field">
                    <span>医生侧可见</span>
                    <select
                      value={filterForm.published}
                      onChange={(event) => updateFilterField('published', event.target.value as PublishFilter)}
                    >
                      <option value="all">全部状态</option>
                      <option value="published">仅看已上架</option>
                      <option value="unpublished">仅看未上架</option>
                    </select>
                  </label>

                  <label className="form-field">
                    <span>参与检索</span>
                    <select
                      value={filterForm.retrieval}
                      onChange={(event) => updateFilterField('retrieval', event.target.value as RetrievalFilter)}
                    >
                      <option value="all">全部状态</option>
                      <option value="enabled">仅看已参与</option>
                      <option value="disabled">仅看未参与</option>
                    </select>
                  </label>
                </>
              ) : null}

              <div className="form-field form-field--full">
                <span>操作</span>
                <div className="page-card__actions page-card__actions--inline">
                  <button type="submit" className="primary-button" disabled={listLoadState === 'loading'}>
                    {listLoadState === 'loading' ? '筛选中…' : '应用筛选'}
                  </button>
                  <button type="button" className="secondary-button" onClick={handleResetFilters}>
                    重置筛选
                  </button>
                </div>
              </div>
            </form>

            {listError ? <p className="status-error">{listError}</p> : null}

            <div className="summary-list summary-list--inline">
              <div>
                <span>当前范围</span>
                <strong>{filterSummary}</strong>
              </div>
              <div>
                <span>资料数量</span>
                <strong>{documentCountLabel}</strong>
              </div>
            </div>

            {listLoadState === 'loading' ? (
              <div className="timeline-list library-list-compact">
                {[...Array(4)].map((_, i) => (
                  <div key={i} className="timeline-item timeline-item--skeleton">
                    <div className="skeleton-line skeleton-line--short" />
                    <div className="skeleton-line skeleton-line--long" />
                    <div className="skeleton-line skeleton-line--medium" />
                  </div>
                ))}
              </div>
            ) : documents.length === 0 ? (
              <div className="summary-note summary-note--soft library-empty-state">
                <p>当前筛选条件下暂无资料。</p>
                {canManageLibrary ? (
                  <p>可尝试调整筛选条件，或导入新的 PDF 资料。</p>
                ) : (
                  <p>暂无可用的临床依据资料，请联系管理员导入。</p>
                )}
              </div>
            ) : (
              <div className="timeline-list library-list-compact">
                {documents.map((document) => (
                  <article
                    key={document.slug}
                    className={`timeline-item timeline-item--selectable ${document.slug === selectedDocumentSlug ? 'timeline-item--active' : ''}`}
                    onClick={() => {
                      setSelectedDocumentSlug(document.slug)
                      setEditorDraft(null)
                      setActionError('')
                      setActionSuccess('')
                    }}
                  >
                    <div className="timeline-item__header">
                      <div>
                        <strong>{document.title}</strong>
                        <p>{document.category || '未分类'} · {document.originalFilename || '内置资料'}</p>
                      </div>
                      <div className="timeline-item__badges">
                        <span className="module-status">{getPublishLabel(document.isPublished)}</span>
                        <span className="module-status">{getSourceKindLabel(document.sourceKind)}</span>
                      </div>
                    </div>
                    <div className="summary-list timeline-item__summary summary-list--inline">
                      <div>
                        <span>检索状态</span>
                        <strong>{document.isRetrievalEnabled ? '参与中' : '未参与'}</strong>
                      </div>
                      <div>
                        <span>分片数</span>
                        <strong>{document.chunkCount}</strong>
                      </div>
                      <div>
                        <span>更新时间</span>
                        <strong>{formatDateTime(document.updatedAt)}</strong>
                      </div>
                    </div>
                  </article>
                ))}
              </div>
            )}

            {totalPages > 1 && (
              <div className="pagination-controls">
                <span className="pagination-info">共 {totalCount} 份</span>
                <div className="pagination-compact">
                  <button
                    type="button"
                    className="pagination-nav-btn"
                    onClick={() => handlePageChange(currentPage - 1)}
                    disabled={currentPage <= 1 || listLoadState === 'loading'}
                    aria-label="上一页"
                  >{'<'}</button>
                  <input
                    type="text"
                    inputMode="numeric"
                    className="pagination-page-field"
                    value={pageInput}
                    onChange={(event) => setPageInput(event.target.value.replace(/\D/g, ''))}
                    onBlur={submitPageInput}
                    onKeyDown={(event) => {
                      if (event.key === 'Enter') { submitPageInput(); event.currentTarget.blur() }
                    }}
                    aria-label="跳转到页码"
                  />
                  <span className="pagination-total">/{totalPages}页</span>
                  <button
                    type="button"
                    className="pagination-nav-btn"
                    onClick={() => handlePageChange(currentPage + 1)}
                    disabled={currentPage >= totalPages || listLoadState === 'loading'}
                    aria-label="下一页"
                  >{'>'}</button>
                </div>
              </div>
            )}
          </section>
        </div>

        <aside className="intake-sidepanel rag-sidepanel">
          <section className="page-card page-card--quiet">
            <div className="workspace-header">
              <div>
                <h2>资料详情</h2>
                <p className="page-card__description">查看资料说明、来源状态与是否参与当前依据体系。</p>
              </div>
            </div>

            {detailError ? <p className="status-error">{detailError}</p> : null}
            {actionError ? <p className="status-error">{actionError}</p> : null}
            {actionSuccess ? <p className="status-success">{actionSuccess}</p> : null}

            {currentDocument ? (
              <>
                <div className="Summary-list summary-list--inline summary-list--flat">
                  <div>
                    <span>资料标题</span>
                    <strong>{currentDocument.title}</strong>
                  </div>
                  <div>
                    <span>医生侧可见</span>
                    <strong>{getPublishLabel(currentDocument.isPublished)}</strong>
                  </div>
                  <div>
                    <span>参与依据检索</span>
                    <strong>{currentDocument.isRetrievalEnabled ? '是' : '否'}</strong>
                  </div>
                  <div>
                    <span>导入状态</span>
                    <strong>{getImportStatusLabel(currentDocument.importStatus)}</strong>
                  </div>
                </div>

                <div className="summary-note summary-note--soft">
                  <p>
                    <strong>分类：</strong>
                    {currentDocument.category || '暂未填写'}
                  </p>
                  <p>
                    <strong>标签：</strong>
                    {currentDocument.tags.length ? currentDocument.tags.join('、') : '暂未填写'}
                  </p>
                  <p>
                    <strong>摘要：</strong>
                    {currentDocument.summary || '暂未填写'}
                  </p>
                  <p>
                    <strong>来源文件：</strong>
                    {currentDocument.originalFilename || '内置资料'}
                  </p>
                  <p>
                    <strong>最近更新：</strong>
                    {formatDateTime(currentDocument.updatedAt)}
                  </p>
                </div>

                {canManageLibrary ? (
                  <form className="login-form library-editor-form" onSubmit={handleSaveDocument}>
                    <div className="workspace-header workspace-header--tight">
                      <div>
                        <h2>资料维护</h2>
                        <p className="page-card__description">调整标题、分类、摘要与资料对医生侧及检索的开放状态。</p>
                      </div>
                    </div>

                    <label className="form-field form-field--full">
                      <span>资料标题</span>
                      <input
                        type="text"
                        value={editorState.title}
                        onChange={(event) => updateEditorField('title', event.target.value)}
                        maxLength={200}
                      />
                    </label>

                    <label className="form-field form-field--full">
                      <span>分类</span>
                      <input
                        type="text"
                        value={editorState.category}
                        onChange={(event) => updateEditorField('category', event.target.value)}
                        placeholder="例如：基层处置 / 高危预警 / 妇幼"
                        maxLength={60}
                      />
                    </label>

                    <label className="form-field form-field--full">
                      <span>标签</span>
                      <input
                        type="text"
                        value={editorState.tagsText}
                        onChange={(event) => updateEditorField('tagsText', event.target.value)}
                        placeholder="可用逗号、顿号或换行分隔多个标签"
                        maxLength={240}
                      />
                    </label>

                    <label className="form-field form-field--full">
                      <span>摘要</span>
                      <textarea
                        value={editorState.summary}
                        onChange={(event) => updateEditorField('summary', event.target.value)}
                        rows={5}
                        maxLength={4000}
                        placeholder="补充这份资料的适用范围、可信度边界或临床场景说明"
                      />
                    </label>

                    <label className="form-field">
                      <span>医生侧可见</span>
                      <select
                        value={editorState.isPublished ? 'published' : 'unpublished'}
                        onChange={(event) => updateEditorField('isPublished', event.target.value === 'published')}
                      >
                        <option value="published">上架</option>
                        <option value="unpublished">下架</option>
                      </select>
                    </label>

                    <label className="form-field">
                      <span>参与依据检索</span>
                      <select
                        value={editorState.isRetrievalEnabled ? 'enabled' : 'disabled'}
                        onChange={(event) => updateEditorField('isRetrievalEnabled', event.target.value === 'enabled')}
                        disabled={!canEnableRetrieval}
                      >
                        <option value="disabled">不参与</option>
                        <option value="enabled">参与</option>
                      </select>
                    </label>

                    {!canEnableRetrieval ? (
                      <div className="summary-note summary-note--soft">
                        <p>只有已上架且导入状态正常的资料，才可参与依据检索。</p>
                      </div>
                    ) : null}

                    <div className="page-card__actions page-card__actions--inline page-card__actions--equal">
                      <button type="submit" className="primary-button" disabled={saveLoadState === 'loading'}>
                        {saveLoadState === 'loading' ? '保存中…' : '保存资料'}
                      </button>
                      <button
                        type="button"
                        className="danger-button"
                        onClick={handleDeleteDocument}
                        disabled={deleteLoadState === 'loading'}
                      >
                        {deleteLoadState === 'loading' ? '删除中…' : '删除资料'}
                      </button>
                    </div>
                  </form>
                ) : (
                  <div className="summary-note">
                    <p>仅供辅助参考，请结合患者实际情况与诊疗规范综合判断。</p>
                  </div>
                )}

                {currentDocument.sourceKind === 'uploaded_pdf' && currentDocument.fileSizeBytes > 0 ? (
                  <div className="doc-viewer-section">
                    <div className="page-card__actions page-card__actions--inline">
                      <button type="button" className="secondary-button" onClick={handlePreviewDocument}>
                        预览 PDF
                      </button>
                      <button
                        type="button"
                        className="primary-button"
                        onClick={handleDownloadDocument}
                        disabled={downloadLoadState === 'loading'}
                      >
                        {downloadLoadState === 'loading' ? '准备下载…' : '下载 PDF'}
                      </button>
                    </div>
                  </div>
                ) : currentDocument.sourceKind === 'seed' ? (
                  <p className="status-secondary doc-viewer-section">
                    内置示例资料，无原始 PDF 文件。如需下载，请联系管理员上传对应的指南文档。
                  </p>
                ) : (
                  <p className="status-secondary doc-viewer-section">
                    该资料暂无原始 PDF 文件。
                  </p>
                )}
              </>
            ) : detailLoadState === 'loading' ? (
              <div className="summary-note summary-note--soft">
                <div className="skeleton-line skeleton-line--short" />
                <div className="skeleton-line skeleton-line--long" />
                <div className="skeleton-line skeleton-line--medium" />
              </div>
            ) : (
              <div className="summary-note summary-note--soft">
                <p>请先从左侧选择一份资料。</p>
              </div>
            )}

            {canManageLibrary ? (
              <section className="doctor-review-section doctor-review-section--compact">
                <div className="workspace-header workspace-header--tight">
                  <div>
                    <h2>导入 PDF</h2>
                    <p className="page-card__description">新导入资料默认不会直接上架，也不会立即参与依据检索。</p>
                  </div>
                </div>

                <form className="login-form" onSubmit={handleImportDocument}>
                  <label className="form-field form-field--full">
                    <span>选择 PDF 文件</span>
                    <input
                      type="file"
                      accept="application/pdf,.pdf"
                      onChange={(event) => {
                        setSelectedImportFile(event.target.files?.[0] ?? null)
                        setLastImportSummary(null)
                        setActiveImportFile(null)
                        setActiveImportDocument(null)
                        setImportStartedAt(null)
                        setImportElapsedSeconds(0)
                        setImportError('')
                        setImportSuccess('')
                      }}
                    />
                  </label>

                  {importDisplayFile ? (
                    <div className="summary-note summary-note--soft">
                      <p>
                        <strong>当前文件：</strong>
                        {importDisplayFile.name}
                        <span className="status-secondary"> ({formatFileSize(importDisplayFile.size)})</span>
                      </p>
                    </div>
                  ) : null}

                  {importLoadState === 'loading' ? (
                    <div className="import-feedback import-feedback--loading">
                      <span className="import-feedback__icon import-feedback__icon--loading" aria-hidden="true" />
                      <div className="import-feedback__content">
                        <p>
                          <strong>{importStageLabel}</strong>
                        </p>
                        <p>{importStageDescription}</p>
                        <p>已等待 {importElapsedLabel}。大型 PDF 可能持续数分钟，提交后服务器会继续处理，请勿重复上传同一文件。</p>
                        <div className="summary-list summary-list--inline import-feedback__stats">
                          <div>
                            <span>服务端状态</span>
                            <strong>{getImportStatusLabel(activeImportDocument?.importStatus ?? '')}</strong>
                          </div>
                          <div>
                            <span>文件大小</span>
                            <strong>{importDisplayFile ? formatFileSize(importDisplayFile.size) : '待选择'}</strong>
                          </div>
                        </div>
                      </div>
                    </div>
                  ) : null}

                  {importError ? (
                    <div className="import-feedback import-feedback--error">
                      <span className="import-feedback__icon">⚠</span>
                      <p>{importError}</p>
                    </div>
                  ) : null}
                  {importSuccess ? (
                    <div className="import-feedback import-feedback--success">
                      <span className="import-feedback__icon">✓</span>
                      <div className="import-feedback__content">
                        <p>{importSuccess}</p>
                        {lastImportSummary ? (
                          <div className="summary-list summary-list--inline import-feedback__stats">
                            <div>
                              <span>解析页数</span>
                              <strong>{lastImportSummary.pageCount}</strong>
                            </div>
                            <div>
                              <span>生成分片</span>
                              <strong>{lastImportSummary.chunkCount}</strong>
                            </div>
                          </div>
                        ) : null}
                      </div>
                    </div>
                  ) : null}

                  <button type="submit" className="secondary-button" disabled={importLoadState === 'loading' || !selectedImportFile}>
                    {importLoadState === 'loading' ? '导入中，请稍候…' : '导入资料'}
                  </button>
                </form>
              </section>
            ) : null}
          </section>
        </aside>
      </section>
    </div>
  )
}

function parseTagInput(value: string): string[] {
  return Array.from(
    new Set(
      value
        .split(/[，,、\n]/)
        .map((tag) => tag.trim())
        .filter((tag) => tag !== ''),
    ),
  )
}

function formatDateTime(value: string): string {
  if (!value) {
    return '待补充'
  }

  const date = new Date(value)
  if (Number.isNaN(date.getTime())) {
    return value
  }

  return new Intl.DateTimeFormat('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  }).format(date)
}

function formatElapsedSeconds(value: number): string {
  if (value < 60) {
    return `${value} 秒`
  }

  const minutes = Math.floor(value / 60)
  const seconds = value % 60
  if (seconds === 0) {
    return `${minutes} 分钟`
  }
  return `${minutes} 分 ${seconds} 秒`
}

function formatFileSize(bytes: number): string {
  if (bytes < 1024) {
    return `${bytes} B`
  }
  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`
  }
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

function buildImportSuccessMessage(response: RagDocumentImportResponse): string {
  const metrics: string[] = []
  if (response.pageCount > 0) {
    metrics.push(`${response.pageCount} 页`)
  }
  if (response.chunkCount > 0) {
    metrics.push(`${response.chunkCount} 个分片`)
  }
  const metricSuffix = metrics.length ? `（${metrics.join('，')}）` : ''
  return `${response.message || '资料已导入资料库。'}${metricSuffix}`
}

function buildImportCompletionMessage(document: RagDocumentRecord): string {
  const metrics: string[] = []
  if (document.chunkCount > 0) {
    metrics.push(`${document.chunkCount} 个分片`)
  }
  const metricSuffix = metrics.length ? `，共生成${metrics.join('，')}` : ''
  return `《${document.title}》已完成导入，可继续决定是否上架或参与检索${metricSuffix}。`
}

function isTerminalImportStatus(importStatus: string): boolean {
  return importStatus === 'ready' || importStatus === 'failed' || importStatus === 'superseded'
}

function getImportProgressTitle(importStatus: string): string {
  if (importStatus === 'queued') {
    return '文件已上传，正在排队导入'
  }
  if (importStatus === 'parsing') {
    return '正在提取 PDF 正文'
  }
  if (importStatus === 'embedding') {
    return '正在生成检索向量'
  }
  if (importStatus === 'persisting') {
    return '正在写入资料库'
  }
  if (importStatus === 'failed') {
    return '导入失败'
  }
  if (importStatus === 'ready') {
    return '导入完成'
  }
  if (importStatus === 'superseded') {
    return '已被新版本替代'
  }
  return '服务器正在处理导入任务'
}

function getImportProgressDescription(importStatus: string): string {
  if (importStatus === 'queued') {
    return '文件已提交成功，服务器会在后台继续处理。'
  }
  if (importStatus === 'parsing') {
    return '正在读取页面并提取可检索的正文内容。'
  }
  if (importStatus === 'embedding') {
    return '正在为知识片段生成向量，这通常是最耗时的一步。'
  }
  if (importStatus === 'persisting') {
    return '正在保存分片与索引，完成后会自动刷新结果。'
  }
  if (importStatus === 'failed') {
    return '服务器未能完成导入，请查看失败原因后重新上传。'
  }
  if (importStatus === 'ready') {
    return '资料已可用于后续维护与检索配置。'
  }
  if (importStatus === 'superseded') {
    return '该资料已被同标题的新版本替代，不再作为当前版本。'
  }
  return '服务器正在后台继续处理导入任务。'
}

function getSourceKindLabel(sourceKind: string): string {
  if (sourceKind === 'uploaded_pdf') {
    return '上传资料'
  }
  if (sourceKind === 'seed') {
    return '内置资料'
  }
  return sourceKind || '资料来源'
}

function getPublishLabel(isPublished: boolean): string {
  return isPublished ? '已上架' : '未上架'
}

function getImportStatusLabel(importStatus: string): string {
  if (importStatus === 'queued') {
    return '排队中'
  }
  if (importStatus === 'parsing') {
    return '解析正文中'
  }
  if (importStatus === 'embedding') {
    return '生成向量中'
  }
  if (importStatus === 'persisting') {
    return '写入资料库中'
  }
  if (importStatus === 'ready') {
    return '可用'
  }
  if (importStatus === 'failed') {
    return '导入失败'
  }
  if (importStatus === 'superseded') {
    return '已被新版本替代'
  }
  return importStatus || '待确认'
}
