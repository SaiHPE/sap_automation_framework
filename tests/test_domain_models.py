from src.domain.models import (
    LOGIN_STRATEGY_EXISTING_SESSION,
    BatchDraft,
    ProfileDraft,
)


def test_profile_draft_build_normalizes_fields() -> None:
    profile = ProfileDraft(
        name="  Prod Ops  ",
        connection_id=" conn-1 ",
        connection_name="  PRD ",
        sid=" prd ",
        server=" host.example.local ",
        client=" 200 ",
        username=" demo ",
        language=" en ",
        login_strategy="unknown",
    ).build()

    assert profile.name == "Prod Ops"
    assert profile.connection_id == "conn-1"
    assert profile.connection_name == "PRD"
    assert profile.sid == "prd"
    assert profile.server == "host.example.local"
    assert profile.client == "200"
    assert profile.username == "demo"
    assert profile.language == "EN"
    assert profile.login_strategy == LOGIN_STRATEGY_EXISTING_SESSION


def test_batch_draft_build_normalizes_schedule_and_transactions() -> None:
    batch = BatchDraft(
        name="  Morning Check  ",
        profile_id=" profile-1 ",
        transactions=(" sm50 ", "DB02", ""),
        schedule_times=(" 08:00 ", "09:15", ""),
        enabled=True,
    ).build()

    assert batch.name == "Morning Check"
    assert batch.profile_id == "profile-1"
    assert batch.transactions == ("SM50", "DB02")
    assert batch.schedule_times == ("08:00", "09:15")
    assert batch.enabled is True
