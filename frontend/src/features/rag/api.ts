import { API_BASE_URL } from '../../shared/config/api'
import { deleteJson, getForBlob, getJson, patchJson, postFormData } from '../../shared/lib/http'

export type RagDocumentRecord = {
  id: number
  slug: string
  title: string
  category: string
  tags: string[]
  summary: string
  sourceKind: string
  updatedLabel: string
  originalFilename: string
  mimeType: string
  importStatus: string
  importErrorMessage: string
  chunkCount: number
  fileSizeBytes: number
  isActive: boolean
  isPublished: boolean
  isRetrievalEnabled: boolean
  publishedAt: string
  importStartedAt: string
  importFinishedAt: string
  createdAt: string
  updatedAt: string
}

export type RagDocumentListParams = {
  search?: string
  category?: string
  published?: boolean
  retrievalEnabled?: boolean
  page?: number
  pageSize?: number
}

export type RagDocumentUpdatePayload = {
  title?: string
  category?: string
  tags?: string[]
  summary?: string
  isPublished?: boolean
  isRetrievalEnabled?: boolean
}

export type RagDocumentImportResponse = {
  success: boolean
  document: RagDocumentRecord | null
  pageCount: number
  chunkCount: number
  message: string
}

export type RagDocumentFileResult = {
  blob: Blob
  fileName: string
}

type ApiRagDocumentRecord = {
  id: number
  slug: string
  title: string
  category: string
  tags: string[]
  summary: string
  source_kind: string
  updated_label: string
  original_filename: string
  mime_type: string
  import_status: string
  import_error_message: string
  chunk_count: number
  file_size_bytes: number
  is_active: boolean
  is_published: boolean
  is_retrieval_enabled: boolean
  published_at: string
  import_started_at: string
  import_finished_at: string
  created_at: string
  updated_at: string
}

type ApiRagDocumentUpdatePayload = {
  title?: string
  category?: string
  tags?: string[]
  summary?: string
  is_published?: boolean
  is_retrieval_enabled?: boolean
}

type ApiRagDocumentImportResponse = {
  success: boolean
  document: ApiRagDocumentRecord | null
  page_count: number
  chunk_count: number
  message: string
}

export type RagDocumentListResponse = {
  items: RagDocumentRecord[]
  total: number
  page: number
  page_size: number
}

type ApiRagDocumentListResponse = {
  items: ApiRagDocumentRecord[]
  total: number
  page: number
  page_size: number
}

export async function listRagDocuments(params: RagDocumentListParams = {}): Promise<RagDocumentListResponse> {
  const raw = await getJson<ApiRagDocumentListResponse>(buildDocumentsUrl(params))
  return {
    items: raw.items.map(mapApiRagDocumentRecord),
    total: raw.total,
    page: raw.page,
    page_size: raw.page_size,
  }
}

export async function getRagDocument(slug: string): Promise<RagDocumentRecord> {
  return mapApiRagDocumentRecord(await getJson<ApiRagDocumentRecord>(`${API_BASE_URL}/rag/documents/${slug}`))
}

export async function updateRagDocument(slug: string, payload: RagDocumentUpdatePayload): Promise<RagDocumentRecord> {
  const response = await patchJson<ApiRagDocumentRecord, ApiRagDocumentUpdatePayload>(`${API_BASE_URL}/rag/documents/${slug}`, {
    title: payload.title,
    category: payload.category,
    tags: payload.tags,
    summary: payload.summary,
    is_published: payload.isPublished,
    is_retrieval_enabled: payload.isRetrievalEnabled,
  })
  return mapApiRagDocumentRecord(response)
}

export async function deleteRagDocument(slug: string): Promise<void> {
  await deleteJson(`${API_BASE_URL}/rag/documents/${slug}`)
}

export async function getRagDocumentFile(slug: string): Promise<RagDocumentFileResult> {
  const response = await getForBlob(`${API_BASE_URL}/rag/documents/${slug}/download`)
  return {
    blob: await response.blob(),
    fileName: getFilenameFromContentDisposition(response.headers.get('Content-Disposition')) || `${slug}.pdf`,
  }
}

export async function downloadRagDocument(slug: string): Promise<void> {
  const { blob, fileName } = await getRagDocumentFile(slug)
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = fileName
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
  URL.revokeObjectURL(url)
}

export async function importRagPdf(file: File): Promise<RagDocumentImportResponse> {
  const formData = new FormData()
  formData.append('file', file)

  const response = await postFormData<ApiRagDocumentImportResponse>(`${API_BASE_URL}/rag/documents/import`, formData)
  return {
    success: response.success,
    document: response.document ? mapApiRagDocumentRecord(response.document) : null,
    pageCount: response.page_count,
    chunkCount: response.chunk_count,
    message: response.message,
  }
}

function buildDocumentsUrl(params: RagDocumentListParams): string {
  const searchParams = new URLSearchParams()

  if (params.search?.trim()) {
    searchParams.set('search', params.search.trim())
  }
  if (params.category?.trim()) {
    searchParams.set('category', params.category.trim())
  }
  if (typeof params.published === 'boolean') {
    searchParams.set('published', String(params.published))
  }
  if (typeof params.retrievalEnabled === 'boolean') {
    searchParams.set('retrieval_enabled', String(params.retrievalEnabled))
  }
  if (typeof params.page === 'number' && params.page > 1) {
    searchParams.set('page', String(params.page))
  }
  if (typeof params.pageSize === 'number' && params.pageSize !== 20) {
    searchParams.set('page_size', String(params.pageSize))
  }

  const query = searchParams.toString()
  return query ? `${API_BASE_URL}/rag/documents?${query}` : `${API_BASE_URL}/rag/documents`
}

function getFilenameFromContentDisposition(contentDisposition: string | null): string {
  if (!contentDisposition) {
    return ''
  }

  const utf8Match = contentDisposition.match(/filename\*=UTF-8''([^;]+)/i)
  if (utf8Match?.[1]) {
    try {
      return decodeURIComponent(utf8Match[1])
    } catch {
      return utf8Match[1]
    }
  }

  const quotedMatch = contentDisposition.match(/filename="([^"]+)"/i)
  if (quotedMatch?.[1]) {
    return quotedMatch[1]
  }

  const plainMatch = contentDisposition.match(/filename=([^;]+)/i)
  return plainMatch?.[1]?.trim() ?? ''
}

function mapApiRagDocumentRecord(record: ApiRagDocumentRecord): RagDocumentRecord {
  return {
    id: record.id,
    slug: record.slug,
    title: record.title,
    category: record.category,
    tags: record.tags,
    summary: record.summary,
    sourceKind: record.source_kind,
    updatedLabel: record.updated_label,
    originalFilename: record.original_filename,
    mimeType: record.mime_type,
    importStatus: record.import_status,
    importErrorMessage: record.import_error_message ?? '',
    chunkCount: record.chunk_count,
    fileSizeBytes: record.file_size_bytes ?? 0,
    isActive: record.is_active,
    isPublished: record.is_published,
    isRetrievalEnabled: record.is_retrieval_enabled,
    publishedAt: record.published_at,
    importStartedAt: record.import_started_at ?? '',
    importFinishedAt: record.import_finished_at ?? '',
    createdAt: record.created_at,
    updatedAt: record.updated_at,
  }
}
