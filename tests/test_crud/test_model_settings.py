import pytest

from orc_api import crud


def test_model_settings_get_creates_defaults(session_empty):
    settings = crud.model_settings.get(session_empty)
    assert settings.id is not None
    assert settings.model == "log_shore"
    assert settings.enabled is False
    assert crud.model_settings.get(session_empty).id == settings.id


def test_model_settings_update_persists_values(session_empty):
    crud.model_settings.update(session_empty, {"enabled": True, "run_utc_offset_hours": 2.0})
    settings = crud.model_settings.get(session_empty)
    assert settings.enabled is True
    assert settings.run_utc_offset_hours == 2.0


@pytest.mark.parametrize(
    ("field", "value", "match"),
    [
        ("run_utc_offset_hours", 25.0, "must be between 0 and 23"),  # larger than 24 hours
        ("fraction_velocimetry_threshold", 150.0, "must be between 0 and 100"),  # larger than 100%
        ("long_window_percentile", 100.0, "must be larger than 0 and smaller than 100"),  # larger than allowed maximum
        ("model", "  ", "must be a non-empty string"),  # empty or whitespace-only model name
    ],
)
def test_model_settings_rejects_invalid_values(session_empty, field, value, match):
    settings = crud.model_settings.get(session_empty)
    with pytest.raises(ValueError, match=match):
        setattr(settings, field, value)
