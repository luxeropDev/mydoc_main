import re
from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator, model_validator

from app.utils.privacy import is_valid_dob_ddmmyyyy, is_valid_iin, normalize_phone_digits


class CreatePatientRequest(BaseModel):
    branch_id: int = Field(..., gt=0)
    source: int = Field(..., gt=0)
    country_id: int = Field(..., gt=0)
    cl_name: str = Field(..., min_length=2, max_length=200)
    cl_dob: str = Field(..., description="Формат dd.mm.YYYY")
    cl_sex: Literal["0", "1"]
    cl_phone: str = Field(..., min_length=10, max_length=20)
    cl_resident: Literal[0, 1] = 1
    cl_iin: Optional[str] = None
    cl_passport: Optional[str] = None
    rec_address: Optional[str] = Field(default=None, max_length=255)
    rec_client_flat: Optional[str] = Field(default=None, max_length=50)

    @field_validator("cl_dob")
    @classmethod
    def validate_dob(cls, v: str) -> str:
        if not is_valid_dob_ddmmyyyy(v):
            raise ValueError("Дата рождения должна быть в формате ДД.ММ.ГГГГ (например, 15.05.1990).")
        return v.strip()

    @field_validator("cl_phone")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        digits = normalize_phone_digits(v)
        if len(digits) < 10 or len(digits) > 15:
            raise ValueError("Телефон должен содержать только цифры с префиксом страны (например, 77771234567).")
        return digits

    @model_validator(mode="after")
    def validate_residency(self) -> "CreatePatientRequest":
        if self.cl_resident == 1:
            if not self.cl_iin or not is_valid_iin(self.cl_iin):
                raise ValueError("Для резидента РК требуется корректный ИИН из 12 цифр.")
            self.cl_iin = self.cl_iin.strip()
        else:
            if not self.cl_passport or len(self.cl_passport.strip()) < 4:
                raise ValueError("Для нерезидента требуется указать номер паспорта.")
            self.cl_passport = self.cl_passport.strip()
        return self


class CreateAppointmentRequest(BaseModel):
    branch_id: int = Field(..., gt=0)
    master_id: int = Field(..., gt=0)
    service_ids: str = Field(..., min_length=1, description="CSV ID услуг, например '3517' или '3517,3687'")
    day: str = Field(..., description="YYYY-MM-DD")
    time_from: str = Field(..., description="HH:MM")
    country_id: int = Field(..., gt=0)
    source: int = Field(..., gt=0)

    # Scenario A: existing patient
    cl_id: Optional[int] = Field(default=None, gt=0)

    # Scenario B: new / lookup patient
    cl_name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    cl_dob: Optional[str] = None
    cl_sex: Optional[Literal["0", "1"]] = None
    cl_phone: Optional[str] = None
    cl_resident: Optional[Literal[0, 1]] = 1
    cl_iin: Optional[str] = None
    cl_passport: Optional[str] = None
    rec_address: Optional[str] = Field(default=None, max_length=255)
    rec_client_flat: Optional[str] = Field(default=None, max_length=50)
    cl_need_update: Optional[Literal[0, 1]] = 1

    @field_validator("day")
    @classmethod
    def validate_day(cls, v: str) -> str:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", (v or "").strip()):
            raise ValueError("Дата записи должна быть в формате YYYY-MM-DD.")
        return v.strip()

    @field_validator("time_from")
    @classmethod
    def validate_time_from(cls, v: str) -> str:
        if not re.fullmatch(r"\d{2}:\d{2}", (v or "").strip()):
            raise ValueError("Время записи должно быть в формате HH:MM.")
        return v.strip()

    @field_validator("service_ids")
    @classmethod
    def validate_service_ids(cls, v: str) -> str:
        parts = [p.strip() for p in (v or "").split(",") if p.strip()]
        if not parts or not all(p.isdigit() for p in parts):
            raise ValueError("service_ids должен содержать числовые ID услуг через запятую.")
        return ",".join(parts)

    @property
    def has_scenario_b_fields(self) -> bool:
        return any(
            v is not None and (not isinstance(v, str) or bool(v.strip()))
            for v in (
                self.cl_name,
                self.cl_dob,
                self.cl_sex,
                self.cl_phone,
                self.cl_iin,
                self.cl_passport,
                self.rec_address,
                self.rec_client_flat,
            )
        )

    @model_validator(mode="after")
    def validate_patient_scenario(self) -> "CreateAppointmentRequest":
        if self.cl_id is not None:
            return self
        # When cl_id is omitted and NO Scenario B fields are provided, allow schema creation so
        # the route handler can bind session.patient_id for patient sessions (or reject with 422 for doctors).
        if not self.has_scenario_b_fields:
            return self
        # Scenario B requires full patient data
        if not self.cl_name or len(self.cl_name.strip()) < 2:
            raise ValueError("Укажите ФИО пациента.")
        if not self.cl_dob or not is_valid_dob_ddmmyyyy(self.cl_dob):
            raise ValueError("Укажите дату рождения в формате ДД.ММ.ГГГГ.")
        if self.cl_sex not in ("0", "1"):
            raise ValueError("Укажите пол пациента (0 — женский, 1 — мужской).")
        if not self.cl_phone:
            raise ValueError("Укажите номер телефона пациента.")
        digits = normalize_phone_digits(self.cl_phone)
        if len(digits) < 10 or len(digits) > 15:
            raise ValueError("Телефон должен содержать только цифры с префиксом страны (например, 77771234567).")
        self.cl_phone = digits
        resident = 1 if self.cl_resident is None else self.cl_resident
        self.cl_resident = resident
        if resident == 1:
            if not self.cl_iin or not is_valid_iin(self.cl_iin):
                raise ValueError("Для резидента РК требуется корректный ИИН из 12 цифр.")
            self.cl_iin = self.cl_iin.strip()
        else:
            if not self.cl_passport or len(self.cl_passport.strip()) < 4:
                raise ValueError("Для нерезидента требуется указать паспорт.")
            self.cl_passport = self.cl_passport.strip()
        return self

    def to_mydoc_payload(self) -> dict:
        base: dict = {
            "branch_id": self.branch_id,
            "master_id": self.master_id,
            "service_ids": self.service_ids,
            "day": self.day,
            "time_from": self.time_from,
            "country_id": self.country_id,
            "source": self.source,
        }
        if self.cl_id is not None:
            base["cl_id"] = self.cl_id
            return base

        base.update(
            {
                "cl_name": self.cl_name.strip() if self.cl_name else "",
                "cl_dob": self.cl_dob.strip() if self.cl_dob else "",
                "cl_sex": self.cl_sex,
                "cl_phone": self.cl_phone,
                "cl_resident": self.cl_resident,
                "cl_need_update": self.cl_need_update if self.cl_need_update is not None else 1,
            }
        )
        if self.cl_resident == 1 and self.cl_iin:
            base["cl_iin"] = self.cl_iin
        if self.cl_resident == 0 and self.cl_passport:
            base["cl_passport"] = self.cl_passport
        if self.rec_address:
            base["rec_address"] = self.rec_address
        if self.rec_client_flat:
            base["rec_client_flat"] = self.rec_client_flat
        return base


class RescheduleAppointmentRequest(BaseModel):
    day: str = Field(..., description="YYYY-MM-DD")
    time_from: str = Field(..., description="HH:MM")
    master_id: int = Field(..., gt=0)
    service_ids: str = Field(..., min_length=1)
    branch_id: Optional[int] = Field(
        default=None,
        gt=0,
        description="Опционально для проверки доступа к филиалу и актуальности слота на BFF (в MyDoc PATCH не передаётся).",
    )

    @field_validator("day")
    @classmethod
    def validate_day(cls, v: str) -> str:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", (v or "").strip()):
            raise ValueError("Дата должна быть в формате YYYY-MM-DD.")
        return v.strip()

    @field_validator("time_from")
    @classmethod
    def validate_time_from(cls, v: str) -> str:
        if not re.fullmatch(r"\d{2}:\d{2}", (v or "").strip()):
            raise ValueError("Время должно быть в формате HH:MM.")
        return v.strip()

    @field_validator("service_ids")
    @classmethod
    def validate_service_ids(cls, v: str) -> str:
        parts = [p.strip() for p in (v or "").split(",") if p.strip()]
        if not parts or not all(p.isdigit() for p in parts):
            raise ValueError("service_ids должен содержать числовые ID услуг через запятую.")
        return ",".join(parts)

    def to_mydoc_payload(self) -> dict:
        return {
            "day": self.day,
            "time_from": self.time_from,
            "master_id": self.master_id,
            "service_ids": self.service_ids,
        }
