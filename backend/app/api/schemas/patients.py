from pydantic import BaseModel, Field


class PatientRecord(BaseModel):
    id: str
    patient_name: str = Field(min_length=1, max_length=80)
    age: str = Field(default="", max_length=20)
    gender: str = Field(default="", max_length=10)
    special_population: str = Field(default="", max_length=20)
    chief_complaint: str = Field(default="", max_length=400)
    present_illness: str = Field(default="", max_length=2000)
    past_history: str = Field(default="", max_length=1000)
    allergy_history: str = Field(default="", max_length=1000)
    medication_history: str = Field(default="", max_length=1000)
    vital_signs: str = Field(default="", max_length=500)
    chronic_tags: list[str] = Field(default_factory=list)
    last_visit: str = Field(default="", max_length=20)
    last_doctor_note: str = Field(default="", max_length=1000)


class PatientCreateRequest(BaseModel):
    patient_name: str = Field(min_length=1, max_length=80)
    age: str = Field(default="", max_length=20)
    gender: str = Field(default="", max_length=10)
    special_population: str = Field(default="", max_length=20)
    chief_complaint: str = Field(default="", max_length=400)
    present_illness: str = Field(default="", max_length=2000)
    past_history: str = Field(default="", max_length=1000)
    allergy_history: str = Field(default="", max_length=1000)
    medication_history: str = Field(default="", max_length=1000)
    vital_signs: str = Field(default="", max_length=500)
    chronic_tags: list[str] = Field(default_factory=list)
    last_visit: str = Field(default="", max_length=20)
    last_doctor_note: str = Field(default="", max_length=1000)


class PatientUpdateRequest(BaseModel):
    patient_name: str | None = Field(default=None, min_length=1, max_length=80)
    age: str | None = Field(default=None, max_length=20)
    gender: str | None = Field(default=None, max_length=10)
    special_population: str | None = Field(default=None, max_length=20)
    chief_complaint: str | None = Field(default=None, max_length=400)
    present_illness: str | None = Field(default=None, max_length=2000)
    past_history: str | None = Field(default=None, max_length=1000)
    allergy_history: str | None = Field(default=None, max_length=1000)
    medication_history: str | None = Field(default=None, max_length=1000)
    vital_signs: str | None = Field(default=None, max_length=500)
    chronic_tags: list[str] | None = None
    last_visit: str | None = Field(default=None, max_length=20)
    last_doctor_note: str | None = Field(default=None, max_length=1000)
