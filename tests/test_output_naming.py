from pathlib import Path

from minicut.infra.output_naming_fs import FsOutputNamingService


def test_output_naming_uses_suffix_and_collision_increment(tmp_path: Path) -> None:
    service = FsOutputNamingService(tmp_path / "processed")
    source = tmp_path / "sample.mp4"
    source.write_text("x", encoding="utf-8")

    first = service.reserve_output_path(source)
    assert first.name == "sample_processed.mp4"
    first.write_text("done", encoding="utf-8")

    second = service.reserve_output_path(source)
    assert second.name == "sample_processed_1.mp4"
