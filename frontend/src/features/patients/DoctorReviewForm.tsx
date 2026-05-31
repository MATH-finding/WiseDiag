import type { FormEventHandler } from 'react'

import type { ConsultationReviewDisposition } from './api'
import { consultationReviewDispositionOptions, getSelectedReviewDispositionOption } from './consultationReview'

type DoctorReviewFormProps = {
  reviewDisposition: ConsultationReviewDisposition
  reviewNote: string
  doctorLabel?: string
  description?: string
  notePlaceholder: string
  submitLabel: string
  submittingLabel: string
  submitDisabled: boolean
  submitting: boolean
  onSubmit: FormEventHandler<HTMLFormElement>
  onReviewDispositionChange(value: ConsultationReviewDisposition): void
  onReviewNoteChange(value: string): void
}

export function DoctorReviewForm({
  reviewDisposition,
  reviewNote,
  doctorLabel,
  description,
  notePlaceholder,
  submitLabel,
  submittingLabel,
  submitDisabled,
  submitting,
  onSubmit,
  onReviewDispositionChange,
  onReviewNoteChange,
}: DoctorReviewFormProps) {
  const selectedOption = getSelectedReviewDispositionOption(reviewDisposition)

  return (
    <>
      {description ? <p className="page-card__description doctor-review-section__description">{description}</p> : null}

      <form className="doctor-review-form" onSubmit={onSubmit}>
        <label className="form-field form-field--full">
          <span>复核结论</span>
          <select
            value={reviewDisposition}
            onChange={(event) => onReviewDispositionChange(event.target.value as ConsultationReviewDisposition)}
          >
            {consultationReviewDispositionOptions.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </label>

        <div className="doctor-review-tip">
          <strong>{selectedOption.label}</strong>
          <p>{selectedOption.description}</p>
          <p>当前医生：{doctorLabel || '当前登录医生'}</p>
        </div>

        <label className="form-field form-field--full">
          <span>复核备注</span>
          <textarea
            value={reviewNote}
            onChange={(event) => onReviewNoteChange(event.target.value)}
            placeholder={notePlaceholder}
            rows={4}
          />
        </label>

        <div className="page-card__actions">
          <button type="submit" className="primary-button" disabled={submitDisabled}>
            {submitting ? submittingLabel : submitLabel}
          </button>
        </div>
      </form>
    </>
  )
}
