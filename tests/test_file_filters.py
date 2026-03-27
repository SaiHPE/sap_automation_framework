from src.gui.views.files import list_managed_files


def test_list_managed_files_ignores_excel_lock_artifacts(tmp_path):
    real_export = tmp_path / "ST06_20260327_111254.xlsx"
    office_lock = tmp_path / "~$ST06_20260327_111254.xlsx"
    libre_lock = tmp_path / ".~lock.ST06_20260327_111254.xlsx#"
    other_noise = tmp_path / "notes.txt"

    real_export.write_text("real", encoding="utf-8")
    office_lock.write_text("lock", encoding="utf-8")
    libre_lock.write_text("lock", encoding="utf-8")
    other_noise.write_text("noise", encoding="utf-8")

    files = list_managed_files(tmp_path, "excel")

    assert files == [real_export]


def test_list_managed_files_honors_category_extensions(tmp_path):
    pdf_file = tmp_path / "report.pdf"
    image_file = tmp_path / "screen.png"

    pdf_file.write_text("pdf", encoding="utf-8")
    image_file.write_text("png", encoding="utf-8")

    assert list_managed_files(tmp_path, "pdf") == [pdf_file]
    assert list_managed_files(tmp_path, "screenshots") == [image_file]
