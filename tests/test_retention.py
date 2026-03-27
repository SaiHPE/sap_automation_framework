from src.config.settings import Settings
import src.services.retention as retention


def test_delete_files_older_than_only_removes_expired_files(tmp_path):
    old_file = tmp_path / "old.log"
    new_file = tmp_path / "new.log"
    old_file.write_text("old", encoding="utf-8")
    new_file.write_text("new", encoding="utf-8")

    old_timestamp = 1_700_000_000
    new_timestamp = 4_000_000_000
    old_file.touch()
    new_file.touch()

    import os

    os.utime(old_file, (old_timestamp, old_timestamp))
    os.utime(new_file, (new_timestamp, new_timestamp))

    removed = retention._delete_files_older_than(tmp_path, days=30)

    assert removed == 1
    assert not old_file.exists()
    assert new_file.exists()


def test_run_retention_cleanup_reports_counts_and_emits_audit_event(monkeypatch, tmp_path):
    exports_dir = tmp_path / "exports"
    logs_dir = tmp_path / "logs"
    exports_dir.mkdir()
    logs_dir.mkdir()

    events = []

    def fake_delete(root, days):
        if root == exports_dir:
            return 3
        if root == logs_dir:
            return 1
        raise AssertionError(f"Unexpected root: {root}")

    monkeypatch.setattr(retention, "EXPORTS_DIR", exports_dir)
    monkeypatch.setattr(retention, "LOGS_DIR", logs_dir)
    monkeypatch.setattr(retention, "_delete_files_older_than", fake_delete)
    monkeypatch.setattr(retention, "prune_history", lambda days: 2)
    monkeypatch.setattr(retention, "audit_event", lambda **payload: events.append(payload))

    summary = retention.run_retention_cleanup(
        settings=Settings(
            export_retention_days=10, debug_log_retention_days=5, history_retention_days=15
        ),
        trigger_mode="scheduled",
    )

    assert summary == {
        "exports_removed": 3,
        "logs_removed": 1,
        "history_removed": 2,
    }
    assert events == [
        {
            "action": "retention_cleanup",
            "result": "success",
            "trigger_mode": "scheduled",
            "details": summary,
        }
    ]
