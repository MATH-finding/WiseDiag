import { useState, useRef, useEffect } from 'react'
import './ChatFollowUp.css'

type Message = {
  id: string
  role: 'ai' | 'user'
  content: string
  timestamp: Date
}

type ChatFollowUpProps = {
  chiefComplaint: string
  presentIllness: string
  onFieldUpdate: (field: string, value: string) => void
}

export function ChatFollowUp({ chiefComplaint, onFieldUpdate }: ChatFollowUpProps) {
  const [messages, setMessages] = useState<Message[]>([])
  const [inputValue, setInputValue] = useState('')
  const [isAiTyping, setIsAiTyping] = useState(false)
  const [currentQuestionIndex, setCurrentQuestionIndex] = useState(0)
  const messagesEndRef = useRef<HTMLDivElement>(null)

  // OPQRST 追问问题序列
  const questions = [
    { field: 'onset', question: '症状是什么时候开始的？是突然发作还是逐渐出现的？' },
    { field: 'provocation', question: '有什么因素会让症状加重或缓解吗？比如活动、休息、进食等？' },
    { field: 'quality', question: '能描述一下症状的性质吗？比如疼痛是刺痛、胀痛还是绞痛？' },
    { field: 'region', question: '症状主要在哪个部位？有没有向其他地方放射？' },
    { field: 'severity', question: '症状严重程度如何？用 1-10 分来评价，10 分是最严重的？' },
    { field: 'time', question: '症状持续了多久？是持续性的还是间歇性的？' },
  ]

  // 自动滚动到底部
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  // 初始化：AI 发送第一个问题
  useEffect(() => {
    if (messages.length === 0 && chiefComplaint) {
      setTimeout(() => {
        addAiMessage(`您好！我是 AI 助手，我会帮您完善病史信息。让我们开始吧！\n\n${questions[0].question}`)
      }, 500)
    }
  }, [chiefComplaint])

  function addAiMessage(content: string) {
    setIsAiTyping(true)
    setTimeout(() => {
      setMessages((prev) => [
        ...prev,
        {
          id: Date.now().toString(),
          role: 'ai',
          content,
          timestamp: new Date(),
        },
      ])
      setIsAiTyping(false)
    }, 800) // 模拟打字延迟
  }

  function handleSendMessage() {
    if (!inputValue.trim()) return

    // 添加用户消息
    const userMessage: Message = {
      id: Date.now().toString(),
      role: 'user',
      content: inputValue,
      timestamp: new Date(),
    }
    setMessages((prev) => [...prev, userMessage])

    // 更新表单字段
    const currentQuestion = questions[currentQuestionIndex]
    onFieldUpdate(currentQuestion.field, inputValue)

    setInputValue('')

    // AI 回复并提出下一个问题
    setTimeout(() => {
      const nextIndex = currentQuestionIndex + 1
      if (nextIndex < questions.length) {
        addAiMessage(`好的，我已记录。\n\n${questions[nextIndex].question}`)
        setCurrentQuestionIndex(nextIndex)
      } else {
        addAiMessage('非常感谢！病史信息已经收集完整了。您可以继续填写其他信息或提交问诊记录。')
      }
    }, 1000)
  }

  function handleKeyPress(e: React.KeyboardEvent) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSendMessage()
    }
  }

  return (
    <div className="chat-followup">
      <div className="chat-followup__messages">
        {messages.map((msg) => (
          <div key={msg.id} className={`chat-message chat-message--${msg.role}`}>
            <div className="chat-message__bubble">
              <div className="chat-message__content">{msg.content}</div>
              <div className="chat-message__time">
                {msg.timestamp.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })}
              </div>
            </div>
          </div>
        ))}

        {isAiTyping && (
          <div className="chat-message chat-message--ai">
            <div className="chat-message__bubble">
              <div className="chat-typing">
                <span></span>
                <span></span>
                <span></span>
              </div>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      <div className="chat-followup__input">
        <textarea
          value={inputValue}
          onChange={(e) => setInputValue(e.target.value)}
          onKeyPress={handleKeyPress}
          placeholder="输入您的回答..."
          rows={2}
          disabled={currentQuestionIndex >= questions.length}
        />
        <button
          type="button"
          onClick={handleSendMessage}
          disabled={!inputValue.trim() || currentQuestionIndex >= questions.length}
          className="primary-button"
        >
          发送
        </button>
      </div>
    </div>
  )
}
