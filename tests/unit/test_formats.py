import pytest
from pydantic import ValidationError

from papercast.domain.enums import EpisodeFormat, Role
from papercast.domain.formats import build_outline
from papercast.domain.schemas import EpisodeConfig


def test_all_formats_are_structurally_distinct() -> None:
    signatures: set[tuple[str, ...]] = set()
    for episode_format in EpisodeFormat:
        role = Role.PRODUCT_MANAGER if episode_format is EpisodeFormat.ROLE_LENS else None
        outline = build_outline(EpisodeConfig(format=episode_format, role=role))
        signatures.add(tuple(section.title for section in outline.sections))
        assert outline.target_word_min == 45 * 130
        assert outline.target_word_max == 45 * 160
    assert len(signatures) == 6


def test_seminar_has_ten_sections_and_panel_has_stable_roles() -> None:
    seminar = build_outline(EpisodeConfig())
    panel = build_outline(EpisodeConfig(format=EpisodeFormat.PANEL))
    assert len(seminar.sections) == 10
    assert {s.speakers[0] for s in panel.sections[1:5]} == {
        "researcher",
        "engineer",
        "product_manager",
        "skeptic",
    }


def test_role_and_duration_validation() -> None:
    with pytest.raises(ValidationError):
        EpisodeConfig(format=EpisodeFormat.ROLE_LENS)
    with pytest.raises(ValidationError):
        EpisodeConfig(target_minutes=91)
