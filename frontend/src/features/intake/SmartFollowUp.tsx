/**
 * 重点追问面板 - 基于规则匹配的静态追问列表
 */
import './SmartFollowUp.css'

type SmartFollowUpProps = {
  formState: {
    chiefComplaint: string
    presentIllness: string
    onset: string
    provocation: string
    quality: string
    region: string
    severity: string
    time: string
  }
  onFieldUpdate: (field: string, value: string) => void
}

type FollowUpRule = {
  match: (text: string) => boolean
  questions: string[]
}

const defaultFollowUpQuestions = [
  '症状持续了多久？是否呈进行性加重？',
  '是否伴随发热、呕吐、意识改变或明显呼吸困难？',
  '本次发作前是否已有类似情况，是否自行用药或处理过？',
]

const followUpRules: FollowUpRule[] = [
  {
    match: (text) => /胸痛|胸闷|心悸/.test(text),
    questions: [
      '胸痛 / 胸闷是何时开始的？是否向左肩、背部或下颌放射？',
      '是否伴随大汗、恶心、呼吸困难、心悸或活动后明显加重？',
      '休息后是否缓解？既往是否有冠心病、高血压或类似发作史？',
    ],
  },
  {
    match: (text) => /呼吸困难|气促|咳嗽|喘|发热/.test(text),
    questions: [
      '症状起病多久了？咳嗽是否伴痰、喘息、胸痛或夜间加重？',
      '是否测过体温、血氧或呼吸频率？活动后气促是否明显加重？',
      '近期是否接触呼吸道感染者，或已有肺部 / 心脏基础病？',
    ],
  },
  {
    match: (text) => /腹痛|腹泻|呕吐|恶心|便血|黑便/.test(text),
    questions: [
      '腹痛主要位于哪里？是持续痛还是阵发痛，是否向其他部位转移？',
      '是否伴随呕吐、腹泻、便血 / 黑便、发热或明显脱水表现？',
      '近期饮食、用药、出差或类似发作情况如何？',
    ],
  },
  {
    match: (text) => /头痛|头晕|抽搐|意识|昏迷|乏力/.test(text),
    questions: [
      '症状是突然出现还是逐渐加重？是否伴随言语不清、肢体无力或抽搐？',
      '是否存在外伤、高血压、发热、低血糖或既往神经系统病史？',
      '发作时意识是否清楚，旁人是否观察到异常行为或跌倒？',
    ],
  },
  {
    match: (text) => /儿童|小儿|孩子|婴儿|幼儿/.test(text),
    questions: [
      '儿童当前精神反应、进食饮水、尿量和家属观察到的异常表现如何？',
      '是否有发热、呕吐、腹泻、皮疹或呼吸急促等伴随症状？',
      '近期疫苗接种、用药史、过敏史或类似发作情况如何？',
    ],
  },
]

function buildFollowUpQuestions(chiefComplaint: string, presentIllness: string): string[] {
  const combinedText = `${chiefComplaint} ${presentIllness}`.toLowerCase()

  for (const rule of followUpRules) {
    if (rule.match(combinedText)) {
      return rule.questions
    }
  }

  return defaultFollowUpQuestions
}

export function SmartFollowUp({ formState }: SmartFollowUpProps) {
  const questions = buildFollowUpQuestions(formState.chiefComplaint, formState.presentIllness)

  const hasContent = formState.chiefComplaint.trim() || formState.presentIllness.trim()

  if (!hasContent) {
    return (
      <div className="smart-followup-simple">
        <div className="followup-incomplete">
          <p className="page-card__description">请先填写主诉或现病史，系统将自动匹配相关追问</p>
        </div>
      </div>
    )
  }

  return (
    <div className="smart-followup-simple">
      <ul className="followup-questions-list" style={{
        listStyle: 'disc',
        paddingLeft: '1.5rem',
        margin: 0
      }}>
        {questions.map((question, index) => (
          <li key={index} style={{
            marginBottom: '0.75rem',
            lineHeight: '1.6',
            color: '#333'
          }}>
            {question}
          </li>
        ))}
      </ul>
    </div>
  )
}
