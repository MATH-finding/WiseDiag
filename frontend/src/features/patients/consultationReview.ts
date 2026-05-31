import type { ConsultationReviewDisposition, ConsultationReviewStatus } from './api'

export type ConsultationReviewFormState = {
  reviewDisposition: ConsultationReviewDisposition
  reviewNote: string
}

export const consultationReviewDispositionOptions: Array<{
  value: ConsultationReviewDisposition
  label: string
  description: string
}> = [
  { value: 'accept', label: '采纳当前结论', description: '当前问诊快照可作为医生后续判断与处置参考。' },
  {
    value: 'accept_with_edits',
    label: '采纳并补充',
    description: '保留当前快照，但医生已结合线下判断补充说明或修正。',
  },
  { value: 'needs_followup', label: '需补充随访', description: '当前信息仍不足，需要继续评估、复诊观察或转诊跟进。' },
]

export function createEmptyConsultationReviewDraft(): ConsultationReviewFormState {
  return {
    reviewDisposition: 'accept',
    reviewNote: '',
  }
}

export function getSelectedReviewDispositionOption(reviewDisposition: ConsultationReviewDisposition) {
  return consultationReviewDispositionOptions.find((option) => option.value === reviewDisposition) ?? consultationReviewDispositionOptions[0]
}

export function getReviewStatusLabel(status: ConsultationReviewStatus): string {
  if (status === 'reviewed') {
    return '已复核'
  }

  if (status === 'needs_followup') {
    return '需补充'
  }

  return '待复核'
}

export function getReviewDispositionLabel(disposition: '' | ConsultationReviewDisposition): string {
  if (disposition === 'accept') {
    return '采纳当前结论'
  }

  if (disposition === 'accept_with_edits') {
    return '采纳并补充'
  }

  if (disposition === 'needs_followup') {
    return '需补充随访'
  }

  return '待复核'
}

export function getReviewBadgeClassName(status: ConsultationReviewStatus): string {
  if (status === 'reviewed') {
    return 'review-badge review-badge--reviewed'
  }

  if (status === 'needs_followup') {
    return 'review-badge review-badge--followup'
  }

  return 'review-badge review-badge--pending'
}
