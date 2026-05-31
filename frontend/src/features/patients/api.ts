import { API_BASE_URL } from '../../shared/config/api'
import { deleteJson, getJson, patchJson, postForBlob, postJson } from '../../shared/lib/http'

export type ConsultationReviewStatus = 'pending' | 'reviewed' | 'needs_followup'
export type ConsultationReviewDisposition = 'accept' | 'accept_with_edits' | 'needs_followup'

export type PatientRecord = {
  id: string
  patientName: string
  age: string
  gender: string
  specialPopulation: string
  chiefComplaint: string
  presentIllness: string
  pastHistory: string
  allergyHistory: string
  medicationHistory: string
  vitalSigns: string
  chronicTags: string[]
  lastVisit: string
  lastDoctorNote: string
}

export type ConsultationReplayDraft = {
  consultationId: string
  patientId: string
  patientName: string
  age: string
  gender: string
  specialPopulation: string
  chiefComplaint: string
  presentIllness: string
  pastHistory: string
  allergyHistory: string
  medicationHistory: string
  vitalSigns: string
}

export type ConsultationRecord = {
  id: string
  patientId: string
  createdAt: string
  ageSnapshot: string
  genderSnapshot: string
  specialPopulation: string
  chiefComplaint: string
  presentIllness: string
  pastHistory: string
  allergyHistory: string
  medicationHistory: string
  vitalSigns: string
  chronicTags: string[]
  doctorNote: string
  visitDate: string
  riskLevel: string
  detectedFlags: string[]
  referralSuggestion: string
  safetyNote: string
  disclaimer: string
  reviewStatus: ConsultationReviewStatus
  reviewDisposition: '' | ConsultationReviewDisposition
  reviewNote: string
  reviewedByDoctorId: string
  reviewedByDoctorName: string
  reviewedAt: string
}

export type ConsultationQueueRecord = ConsultationRecord & {
  patientName: string
  waitingDurationLabel: string
}

export type ConsultationCreatePayload = Omit<
  ConsultationRecord,
  | 'id'
  | 'patientId'
  | 'createdAt'
  | 'reviewStatus'
  | 'reviewDisposition'
  | 'reviewNote'
  | 'reviewedByDoctorId'
  | 'reviewedByDoctorName'
  | 'reviewedAt'
>

export type ConsultationReviewPayload = {
  reviewDisposition: ConsultationReviewDisposition
  reviewNote: string
}

export type PatientUpsertPayload = Omit<PatientRecord, 'id'>

type ApiPatientRecord = {
  id: string
  patient_name: string
  age: string
  gender: string
  special_population: string
  chief_complaint: string
  present_illness: string
  past_history: string
  allergy_history: string
  medication_history: string
  vital_signs: string
  chronic_tags: string[]
  last_visit: string
  last_doctor_note: string
}

type ApiConsultationRecord = {
  id: string
  patient_id: string
  created_at: string
  age_snapshot: string
  gender_snapshot: string
  special_population: string
  chief_complaint: string
  present_illness: string
  past_history: string
  allergy_history: string
  medication_history: string
  vital_signs: string
  chronic_tags: string[]
  doctor_note: string
  visit_date: string
  risk_level: string
  detected_flags: string[]
  referral_suggestion: string
  safety_note: string
  disclaimer: string
  review_status: ConsultationReviewStatus
  review_disposition: '' | ConsultationReviewDisposition
  review_note: string
  reviewed_by_doctor_id: string
  reviewed_by_doctor_name: string
  reviewed_at: string
}

type ApiConsultationQueueRecord = ApiConsultationRecord & {
  patient_name: string
  waiting_duration_label: string
}

type ApiPatientUpsertPayload = {
  patient_name: string
  age: string
  gender: string
  special_population: string
  chief_complaint: string
  present_illness: string
  past_history: string
  allergy_history: string
  medication_history: string
  vital_signs: string
  chronic_tags: string[]
  last_visit: string
  last_doctor_note: string
}

type ApiConsultationCreatePayload = {
  age_snapshot: string
  gender_snapshot: string
  special_population: string
  chief_complaint: string
  present_illness: string
  past_history: string
  allergy_history: string
  medication_history: string
  vital_signs: string
  chronic_tags: string[]
  doctor_note: string
  visit_date: string
  risk_level: string
  detected_flags: string[]
  referral_suggestion: string
  safety_note: string
  disclaimer: string
}

type ApiConsultationReviewPayload = {
  review_disposition: ConsultationReviewDisposition
  review_note: string
}

type ApiReviewQueueCount = {
  status: ConsultationReviewStatus
  count: number
}


export async function listPatients(search = ''): Promise<PatientRecord[]> {
  const query = search.trim() ? `?search=${encodeURIComponent(search.trim())}` : ''
  const response = await getJson<ApiPatientRecord[]>(`${API_BASE_URL}/patients${query}`)
  return response.map(mapApiPatientRecord)
}

export async function createPatient(payload: PatientUpsertPayload): Promise<PatientRecord> {
  const response = await postJson<ApiPatientRecord, ApiPatientUpsertPayload>(
    `${API_BASE_URL}/patients`,
    toApiPatientUpsertPayload(payload),
  )
  return mapApiPatientRecord(response)
}

export async function updatePatient(id: string, payload: PatientUpsertPayload): Promise<PatientRecord> {
  const response = await patchJson<ApiPatientRecord, ApiPatientUpsertPayload>(
    `${API_BASE_URL}/patients/${id}`,
    toApiPatientUpsertPayload(payload),
  )
  return mapApiPatientRecord(response)
}

export async function deletePatient(id: string): Promise<void> {
  await deleteJson(`${API_BASE_URL}/patients/${id}`)
}

export async function createConsultation(
  patientId: string,
  payload: ConsultationCreatePayload,
): Promise<ConsultationRecord> {
  const response = await postJson<ApiConsultationRecord, ApiConsultationCreatePayload>(
    `${API_BASE_URL}/patients/${patientId}/consultations`,
    toApiConsultationCreatePayload(payload),
  )
  return mapApiConsultationRecord(response)
}

export async function listConsultations(patientId: string): Promise<ConsultationRecord[]> {
  const response = await getJson<ApiConsultationRecord[]>(`${API_BASE_URL}/patients/${patientId}/consultations`)
  return response.map(mapApiConsultationRecord)
}

export async function listReviewQueue(
  status: ConsultationReviewStatus,
  limit = 20,
  offset = 0,
): Promise<ConsultationQueueRecord[]> {
  const query = `?status=${encodeURIComponent(status)}&limit=${limit}&offset=${offset}`
  const response = await getJson<ApiConsultationQueueRecord[]>(`${API_BASE_URL}/consultations/review-queue${query}`)
  return response.map(mapApiConsultationQueueRecord)
}

export async function getReviewQueueCount(status: ConsultationReviewStatus): Promise<number> {
  const query = `?status=${encodeURIComponent(status)}`
  const response = await getJson<ApiReviewQueueCount>(`${API_BASE_URL}/consultations/review-queue/count${query}`)
  return response.count
}

export type ConsultationPdfExportResult = {
  blob: Blob
  fileName: string
}

export async function exportConsultationPdf(consultationId: string): Promise<ConsultationPdfExportResult> {
  const response = await postForBlob(`${API_BASE_URL}/consultations/${consultationId}/export-pdf`)
  return {
    blob: await response.blob(),
    fileName: getFilenameFromContentDisposition(response.headers.get('Content-Disposition')) || `consultation-${consultationId}.pdf`,
  }
}

export async function reviewConsultation(
  consultationId: string,
  payload: ConsultationReviewPayload,
): Promise<ConsultationRecord> {
  const response = await patchJson<ApiConsultationRecord, ApiConsultationReviewPayload>(
    `${API_BASE_URL}/consultations/${consultationId}/review`,
    toApiConsultationReviewPayload(payload),
  )
  return mapApiConsultationRecord(response)
}

export function createEmptyPatientDraft(): PatientUpsertPayload {
  return {
    patientName: '',
    age: '',
    gender: '',
    specialPopulation: '',
    chiefComplaint: '',
    presentIllness: '',
    pastHistory: '',
    allergyHistory: '',
    medicationHistory: '',
    vitalSigns: '',
    chronicTags: [],
    lastVisit: '',
    lastDoctorNote: '',
  }
}

export function toConsultationReplayDraft(
  consultation: ConsultationRecord,
  patient?: Pick<PatientRecord, 'patientName'>,
): ConsultationReplayDraft {
  return {
    consultationId: consultation.id,
    patientId: consultation.patientId,
    patientName: patient?.patientName ?? '',
    age: consultation.ageSnapshot,
    gender: consultation.genderSnapshot,
    specialPopulation: consultation.specialPopulation,
    chiefComplaint: consultation.chiefComplaint,
    presentIllness: consultation.presentIllness,
    pastHistory: consultation.pastHistory,
    allergyHistory: consultation.allergyHistory,
    medicationHistory: consultation.medicationHistory,
    vitalSigns: consultation.vitalSigns,
  }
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

function mapApiPatientRecord(record: ApiPatientRecord): PatientRecord {
  return {
    id: record.id,
    patientName: record.patient_name,
    age: record.age,
    gender: record.gender,
    specialPopulation: record.special_population,
    chiefComplaint: record.chief_complaint,
    presentIllness: record.present_illness,
    pastHistory: record.past_history,
    allergyHistory: record.allergy_history,
    medicationHistory: record.medication_history,
    vitalSigns: record.vital_signs,
    chronicTags: record.chronic_tags,
    lastVisit: record.last_visit,
    lastDoctorNote: record.last_doctor_note,
  }
}

function mapApiConsultationRecord(record: ApiConsultationRecord): ConsultationRecord {
  return {
    id: record.id,
    patientId: record.patient_id,
    createdAt: record.created_at,
    ageSnapshot: record.age_snapshot,
    genderSnapshot: record.gender_snapshot,
    specialPopulation: record.special_population,
    chiefComplaint: record.chief_complaint,
    presentIllness: record.present_illness,
    pastHistory: record.past_history,
    allergyHistory: record.allergy_history,
    medicationHistory: record.medication_history,
    vitalSigns: record.vital_signs,
    chronicTags: record.chronic_tags,
    doctorNote: record.doctor_note,
    visitDate: record.visit_date,
    riskLevel: record.risk_level,
    detectedFlags: record.detected_flags,
    referralSuggestion: record.referral_suggestion,
    safetyNote: record.safety_note,
    disclaimer: record.disclaimer,
    reviewStatus: record.review_status,
    reviewDisposition: record.review_disposition,
    reviewNote: record.review_note,
    reviewedByDoctorId: record.reviewed_by_doctor_id,
    reviewedByDoctorName: record.reviewed_by_doctor_name,
    reviewedAt: record.reviewed_at,
  }
}

function mapApiConsultationQueueRecord(record: ApiConsultationQueueRecord): ConsultationQueueRecord {
  return {
    ...mapApiConsultationRecord(record),
    patientName: record.patient_name,
    waitingDurationLabel: record.waiting_duration_label,
  }
}

function toApiPatientUpsertPayload(payload: PatientUpsertPayload): ApiPatientUpsertPayload {
  return {
    patient_name: payload.patientName.trim(),
    age: payload.age.trim(),
    gender: payload.gender.trim(),
    special_population: payload.specialPopulation.trim(),
    chief_complaint: payload.chiefComplaint.trim(),
    present_illness: payload.presentIllness.trim(),
    past_history: payload.pastHistory.trim(),
    allergy_history: payload.allergyHistory.trim(),
    medication_history: payload.medicationHistory.trim(),
    vital_signs: payload.vitalSigns.trim(),
    chronic_tags: payload.chronicTags.map((tag) => tag.trim()).filter(Boolean),
    last_visit: payload.lastVisit.trim(),
    last_doctor_note: payload.lastDoctorNote.trim(),
  }
}

function toApiConsultationCreatePayload(payload: ConsultationCreatePayload): ApiConsultationCreatePayload {
  return {
    age_snapshot: payload.ageSnapshot.trim(),
    gender_snapshot: payload.genderSnapshot.trim(),
    special_population: payload.specialPopulation.trim(),
    chief_complaint: payload.chiefComplaint.trim(),
    present_illness: payload.presentIllness.trim(),
    past_history: payload.pastHistory.trim(),
    allergy_history: payload.allergyHistory.trim(),
    medication_history: payload.medicationHistory.trim(),
    vital_signs: payload.vitalSigns.trim(),
    chronic_tags: payload.chronicTags.map((tag) => tag.trim()).filter(Boolean),
    doctor_note: payload.doctorNote.trim(),
    visit_date: payload.visitDate.trim(),
    risk_level: payload.riskLevel.trim(),
    detected_flags: payload.detectedFlags.map((flag) => flag.trim()).filter(Boolean),
    referral_suggestion: payload.referralSuggestion.trim(),
    safety_note: payload.safetyNote.trim(),
    disclaimer: payload.disclaimer.trim(),
  }
}

function toApiConsultationReviewPayload(payload: ConsultationReviewPayload): ApiConsultationReviewPayload {
  return {
    review_disposition: payload.reviewDisposition,
    review_note: payload.reviewNote.trim(),
  }
}
