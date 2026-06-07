from pathlib import Path
import os

from minicut.api.routes_media import _find_latest_processed_variant, _list_processed_variants, _processed_count_map


def test_find_latest_processed_variant_supports_mixed_extensions(tmp_path: Path) -> None:
    source = tmp_path / "clip.mkv"
    output_dir = tmp_path / "processed"
    output_dir.mkdir(parents=True, exist_ok=True)

    older = output_dir / "clip_processed.webm"
    newer = output_dir / "clip_processed_1.mov"
    ignored = output_dir / "clip_processed_tmp"
    other = output_dir / "other_processed.mp4"

    older.write_text("old", encoding="utf-8")
    newer.write_text("new", encoding="utf-8")
    ignored.write_text("ignore", encoding="utf-8")
    other.write_text("other", encoding="utf-8")

    os.utime(older, (1000, 1000))
    os.utime(newer, (2000, 2000))

    latest = _find_latest_processed_variant(source, output_dir)
    assert latest is not None
    assert latest.name == "clip_processed_1.mov"


def test_list_processed_variants_returns_all_in_rank_order(tmp_path: Path) -> None:
    source = tmp_path / "clip.mkv"
    output_dir = tmp_path / "processed"
    output_dir.mkdir(parents=True, exist_ok=True)

    base = output_dir / "clip_processed.mp4"
    idx1 = output_dir / "clip_processed_1.webm"
    idx2 = output_dir / "clip_processed_2.mov"

    base.write_text("base", encoding="utf-8")
    idx1.write_text("one", encoding="utf-8")
    idx2.write_text("two", encoding="utf-8")

    os.utime(base, (1000, 1000))
    os.utime(idx1, (1500, 1500))
    os.utime(idx2, (1200, 1200))

    items = _list_processed_variants(source, output_dir)
    assert [item.name for item in items] == [
        "clip_processed_2.mov",
        "clip_processed_1.webm",
        "clip_processed.mp4",
    ]


def test_processed_count_map_counts_by_source_stem(tmp_path: Path) -> None:
    output_dir = tmp_path / "processed"
    output_dir.mkdir(parents=True, exist_ok=True)

    (output_dir / "clip_processed.mp4").write_text("1", encoding="utf-8")
    (output_dir / "clip_processed_1.webm").write_text("2", encoding="utf-8")
    (output_dir / "other_processed.mov").write_text("3", encoding="utf-8")
    (output_dir / "noise.txt").write_text("n", encoding="utf-8")

    counts = _processed_count_map(output_dir)
    assert counts["clip"] == 2
    assert counts["other"] == 1
    assert "noise" not in counts
