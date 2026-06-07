from minicut.infra.ffprobe_adapter import _parse_frame_rate


def test_parse_frame_rate_fraction() -> None:
    assert _parse_frame_rate("30000/1001") == 30000 / 1001


def test_parse_frame_rate_float() -> None:
    assert _parse_frame_rate("24") == 24.0


def test_parse_frame_rate_invalid() -> None:
    assert _parse_frame_rate("0/0") is None
    assert _parse_frame_rate("bad") is None
    assert _parse_frame_rate(None) is None
