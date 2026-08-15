from collections.abc import Sequence

from papercast.domain.enums import EpisodeFormat
from papercast.domain.schemas import EpisodeConfig, EpisodeOutline, OutlineSection

FORMAT_SECTIONS: dict[EpisodeFormat, tuple[tuple[str, str], ...]] = {
    EpisodeFormat.SEMINAR: (
        ("Opening orientation", "Frame the learning goal"),
        ("Why this matters", "Explain motivation and stakes"),
        ("Prerequisites", "Define required concepts"),
        ("Research question", "State the question precisely"),
        ("Approach", "Explain methods"),
        ("Results", "Teach supported findings"),
        ("Interpretation", "Connect evidence to meaning"),
        ("Limitations", "Surface uncertainty and constraints"),
        ("Connections", "Compare sources and implications"),
        ("Recap and questions", "Consolidate learning"),
    ),
    EpisodeFormat.QUICK_BRIEFING: (
        ("Bottom line", "Lead with the main takeaway"),
        ("Why it matters", "Explain decision relevance"),
        ("Best evidence", "Summarize the strongest support"),
        ("Caveat", "State the most important limitation"),
    ),
    EpisodeFormat.LECTURE: (
        ("Foundations", "Build prerequisites"),
        ("Core mechanism", "Develop the central model"),
        ("Advanced result", "Derive the paper contribution"),
        ("Worked interpretation", "Apply the model"),
        ("Summary", "Reinforce the conceptual ladder"),
    ),
    EpisodeFormat.JOURNAL_CLUB: (
        ("Claim under review", "State the research claim"),
        ("Methods audit", "Examine design and assumptions"),
        ("Evidence quality", "Evaluate strength and threats"),
        ("Limitations", "Identify boundaries"),
        ("Discussion questions", "Prompt critical discussion"),
    ),
    EpisodeFormat.ROLE_LENS: (
        ("Evidence baseline", "Establish unchanged factual grounding"),
        ("Role implications", "Translate implications for the selected role"),
        ("Actions and tradeoffs", "Identify role-specific choices"),
        ("Watchouts", "State evidence boundaries"),
    ),
    EpisodeFormat.PANEL: (
        ("Shared evidence", "Establish the common evidence base"),
        ("Researcher view", "Assess scientific contribution"),
        ("Engineer view", "Assess implementation consequences"),
        ("Product manager view", "Assess user and product implications"),
        ("Skeptic challenge", "Test claims without inventing conflict"),
        ("Panel synthesis", "Reconcile supported perspectives"),
    ),
}


def build_outline(config: EpisodeConfig) -> EpisodeOutline:
    speakers: Sequence[str] = ("narrator",)
    sections: list[OutlineSection] = []
    panel_speakers = ("researcher", "engineer", "product_manager", "skeptic")
    for index, (title, purpose) in enumerate(FORMAT_SECTIONS[config.format]):
        selected: list[str] = (
            [panel_speakers[(index - 1) % 4]]
            if config.format is EpisodeFormat.PANEL
            else list(speakers)
        )
        if config.format is EpisodeFormat.ROLE_LENS and config.role:
            purpose = f"{purpose}: {config.role.value.replace('_', ' ')}"
        sections.append(OutlineSection(title=title, purpose=purpose, speakers=selected))
    return EpisodeOutline(
        format=config.format,
        sections=sections,
        target_word_min=config.target_minutes * 130,
        target_word_max=config.target_minutes * 160,
    )
