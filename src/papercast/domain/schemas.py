from pydantic import BaseModel, Field, model_validator

from papercast.domain.enums import EpisodeFormat, Role


class EpisodeConfig(BaseModel):
    format: EpisodeFormat = EpisodeFormat.SEMINAR
    role: Role | None = None
    target_minutes: int = Field(default=45, ge=5, le=90)
    review_required: bool = True

    @model_validator(mode="after")
    def validate_role(self) -> "EpisodeConfig":
        if self.format is EpisodeFormat.ROLE_LENS and self.role is None:
            raise ValueError("role_lens requires a role")
        if self.format is not EpisodeFormat.ROLE_LENS and self.role is not None:
            raise ValueError("role is only valid for role_lens")
        return self


class OutlineSection(BaseModel):
    title: str
    purpose: str
    speakers: list[str] = Field(default_factory=lambda: ["narrator"])


class EpisodeOutline(BaseModel):
    format: EpisodeFormat
    sections: list[OutlineSection]
    target_word_min: int
    target_word_max: int


class Evidence(BaseModel):
    evidence_id: str
    source_id: str
    kind: str
    content: str
    page: int | None = None
    section: str | None = None
