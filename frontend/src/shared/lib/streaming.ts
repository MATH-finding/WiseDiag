/**
 * 流式查询工具函数
 * 使用 EventSource 接收 Server-Sent Events
 */

export type StreamEvent =
  | { type: 'start'; message: string }
  | { type: 'progress'; message: string }
  | { type: 'citations'; count: number; topics: string[]; citations: any[] }
  | { type: 'summary'; status: string; summary: string }
  | { type: 'answer_start'; message: string }
  | { type: 'answer_chunk'; content: string }
  | { type: 'safety_note'; content: string }
  | { type: 'done'; message: string }
  | { type: 'error'; message: string }

export type StreamCallbacks = {
  onStart?: (message: string) => void
  onProgress?: (message: string) => void
  onCitations?: (data: { count: number; topics: string[]; citations: any[] }) => void
  onSummary?: (data: { status: string; summary: string }) => void
  onAnswerStart?: (message: string) => void
  onAnswerChunk?: (content: string) => void
  onSafetyNote?: (content: string) => void
  onDone?: (message: string) => void
  onError?: (message: string) => void
}

/**
 * 流式查询 RAG
 */
export async function streamRagQuery(
  payload: {
    clinical_question: string
    patient_context: string
    special_population: string
  },
  callbacks: StreamCallbacks,
  apiBaseUrl: string,
  authToken: string
): Promise<void> {
  const url = `${apiBaseUrl}/rag/stream-query`

  const response = await fetch(url, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${authToken}`,
    },
    body: JSON.stringify(payload),
  })

  if (!response.ok) {
    throw new Error(`HTTP ${response.status}: ${response.statusText}`)
  }

  if (!response.body) {
    throw new Error('Response body is null')
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  try {
    while (true) {
      const { done, value } = await reader.read()

      if (done) {
        break
      }

      // 解码数据块
      buffer += decoder.decode(value, { stream: true })

      // 按行分割
      const lines = buffer.split('\n')
      buffer = lines.pop() || '' // 保留最后一个不完整的行

      for (const line of lines) {
        if (!line.trim() || !line.startsWith('data: ')) {
          continue
        }

        try {
          const jsonStr = line.slice(6) // 移除 "data: " 前缀
          const event = JSON.parse(jsonStr) as StreamEvent

          // 根据事件类型调用回调
          switch (event.type) {
            case 'start':
              callbacks.onStart?.(event.message)
              break
            case 'progress':
              callbacks.onProgress?.(event.message)
              break
            case 'citations':
              callbacks.onCitations?.({
                count: event.count,
                topics: event.topics,
                citations: event.citations,
              })
              break
            case 'summary':
              callbacks.onSummary?.({
                status: event.status,
                summary: event.summary,
              })
              break
            case 'answer_start':
              callbacks.onAnswerStart?.(event.message)
              break
            case 'answer_chunk':
              callbacks.onAnswerChunk?.(event.content)
              break
            case 'safety_note':
              callbacks.onSafetyNote?.(event.content)
              break
            case 'done':
              callbacks.onDone?.(event.message)
              break
            case 'error':
              callbacks.onError?.(event.message)
              break
          }
        } catch (err) {
          console.error('Failed to parse SSE event:', line, err)
        }
      }
    }
  } finally {
    reader.releaseLock()
  }
}
