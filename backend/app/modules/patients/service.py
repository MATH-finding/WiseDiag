from sqlalchemy.orm import Session

from app.api.schemas.patients import PatientCreateRequest, PatientRecord, PatientUpdateRequest
from app.core.settings import settings
from app.modules.patients.models import PatientModel
from app.modules.patients.repository import PatientRepository


class PatientNotFoundError(Exception):
    pass


_INITIAL_PATIENTS = [
    PatientRecord(
        id="P-001",
        patient_name="张秀兰",
        age="67",
        gender="女",
        special_population="老人",
        chief_complaint="胸痛 2 小时，伴出汗",
        present_illness="今晨活动后出现持续胸痛，向左肩放射，伴胸闷、大汗，无明显缓解。",
        past_history="高血压 10 年，2 型糖尿病 6 年，既往有冠心病病史。",
        allergy_history="无明确药物过敏史。",
        medication_history="长期服用缬沙坦、二甲双胍、阿司匹林。",
        vital_signs="BP 158/92 mmHg，P 108 次/分，SpO2 94%",
        chronic_tags=["高血压", "糖尿病", "冠心病"],
        last_visit="2026-04-06",
        last_doctor_note="建议尽快完善心电图与肌钙蛋白检查。",
    ),
    PatientRecord(
        id="P-002",
        patient_name="李明浩",
        age="8",
        gender="男",
        special_population="儿童",
        chief_complaint="持续高热 1 天",
        present_illness="昨晚起发热至 39.4℃，伴咽痛、乏力，退热后仍反复升高。",
        past_history="既往体健，无癫痫史。",
        allergy_history="阿奇霉素皮疹史。",
        medication_history="家属已自行口服退热药。",
        vital_signs="T 39.4℃，P 122 次/分，RR 26 次/分",
        chronic_tags=["高热观察"],
        last_visit="2026-04-07",
        last_doctor_note="建议密切观察精神状态与补液情况。",
    ),
    PatientRecord(
        id="P-003",
        patient_name="王静",
        age="31",
        gender="女",
        special_population="孕妇",
        chief_complaint="咳嗽伴呼吸困难 6 小时",
        present_illness="今晨开始咳嗽加重，午后出现气促，活动后明显，夜间平卧不适。",
        past_history="孕 24 周，既往无哮喘病史。",
        allergy_history="无明确过敏史。",
        medication_history="近期仅补充叶酸与复合维生素。",
        vital_signs="P 110 次/分，RR 24 次/分，SpO2 93%",
        chronic_tags=["孕期", "呼吸道症状"],
        last_visit="2026-04-08",
        last_doctor_note="建议优先评估呼吸状态与产科风险。",
    ),
]


def list_patients(session: Session, search: str = "") -> list[PatientRecord]:
    repository = PatientRepository(session)
    return [_to_patient_record(patient) for patient in repository.list(search)]


def create_patient(session: Session, payload: PatientCreateRequest) -> PatientRecord:
    repository = PatientRepository(session)
    patient = PatientModel(
        id=_generate_patient_id(repository),
        **_normalize_patient_data(payload.model_dump()),
    )
    return _to_patient_record(repository.add(patient))


def update_patient(session: Session, patient_id: str, payload: PatientUpdateRequest) -> PatientRecord:
    repository = PatientRepository(session)
    patient = _get_patient(repository, patient_id)
    updates = {
        key: value
        for key, value in payload.model_dump(exclude_unset=True).items()
        if value is not None
    }

    for key, value in _normalize_patient_data(updates).items():
        setattr(patient, key, value)

    return _to_patient_record(repository.save(patient))


def delete_patient(session: Session, patient_id: str) -> None:
    repository = PatientRepository(session)
    repository.delete(_get_patient(repository, patient_id))


def seed_patients(session: Session) -> None:
    if not settings.patients_seed_on_startup:
        return

    repository = PatientRepository(session)
    if repository.count() > 0:
        return

    repository.add_many([PatientModel(**patient.model_dump()) for patient in _INITIAL_PATIENTS])


def _get_patient(repository: PatientRepository, patient_id: str) -> PatientModel:
    patient = repository.get(patient_id)
    if patient is None:
        raise PatientNotFoundError(f"Patient {patient_id} not found")
    return patient


def _generate_patient_id(repository: PatientRepository) -> str:
    return f"P-{repository.get_next_patient_number():03d}"


def _to_patient_record(patient: PatientModel) -> PatientRecord:
    return PatientRecord(
        id=patient.id,
        patient_name=patient.patient_name or "",
        age=patient.age or "",
        gender=patient.gender or "",
        special_population=patient.special_population or "",
        chief_complaint=patient.chief_complaint or "",
        present_illness=patient.present_illness or "",
        past_history=patient.past_history or "",
        allergy_history=patient.allergy_history or "",
        medication_history=patient.medication_history or "",
        vital_signs=patient.vital_signs or "",
        chronic_tags=patient.chronic_tags or [],
        last_visit=patient.last_visit or "",
        last_doctor_note=patient.last_doctor_note or "",
    )


def _normalize_patient_data(data: dict[str, object]) -> dict[str, object]:
    normalized_data: dict[str, object] = {}

    for key, value in data.items():
        if key == "chronic_tags":
            normalized_data[key] = _normalize_tags(value)
            continue

        if isinstance(value, str):
            normalized_data[key] = value.strip()
            continue

        normalized_data[key] = value

    return normalized_data


def _normalize_tags(value: object) -> list[str]:
    if not isinstance(value, list):
        return []

    normalized_tags = [tag.strip() for tag in value if isinstance(tag, str) and tag.strip()]
    return list(dict.fromkeys(normalized_tags))
