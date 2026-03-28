from src.domain.models import Settings
from src.utils.constants import APP_DATA_ROOT


def test_settings_from_dict_applies_defaults_and_type_conversion() -> None:
    settings = Settings.from_dict(
        {
            "storage_root": "C:/Temp/SAP Automation",
            "export_retention_days": "7",
            "history_retention_days": 14,
            "debug_log_retention_days": "21",
            "windows_event_logging_enabled": 0,
        }
    )

    assert settings.storage_root == "C:/Temp/SAP Automation"
    assert settings.export_retention_days == 7
    assert settings.history_retention_days == 14
    assert settings.debug_log_retention_days == 21
    assert settings.windows_event_logging_enabled is False


def test_settings_from_dict_uses_defaults_for_missing_values() -> None:
    settings = Settings.from_dict(None)

    assert settings.storage_root == str(APP_DATA_ROOT)
    assert settings.export_retention_days == 30
    assert settings.history_retention_days == 90
    assert settings.debug_log_retention_days == 30
    assert settings.windows_event_logging_enabled is True
