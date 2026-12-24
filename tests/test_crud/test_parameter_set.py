from datetime import datetime

import pytest
from sqlalchemy.exc import IntegrityError

from orc_api import crud, db


def _make_set(session, model="log_shore"):
    parameter_set = db.ParameterSet(
        model=model,
        parameters={"k_st": 30.0, "S0": 0.001},
        short_start=datetime(2025, 1, 1),
        short_end=datetime(2025, 3, 31),
        n_videos=50,
    )
    return crud.parameter_set.add(session, parameter_set)


def test_activate_deactivates_previous_active_set(session_empty):
    first = _make_set(session_empty)
    second = _make_set(session_empty)
    crud.parameter_set.activate(session_empty, first.id)
    crud.parameter_set.activate(session_empty, second.id)
    session_empty.refresh(first)
    session_empty.refresh(second)
    assert not first.is_active
    assert second.is_active
    assert crud.parameter_set.get_active(session_empty).id == second.id


def test_database_rejects_two_active_parameter_sets(session_empty):
    first = _make_set(session_empty)
    second = _make_set(session_empty)
    first.is_active = True
    second.is_active = True
    with pytest.raises(IntegrityError):
        session_empty.commit()
    session_empty.rollback()


def test_deleting_set_cascades_model_fits_and_clears_time_series_reference(session_empty):
    parameter_set = _make_set(session_empty)
    time_series = db.TimeSeries(timestamp=datetime(2025, 2, 1), h=1.0, parameter_set_id=parameter_set.id, q_model=2.0)
    session_empty.add(time_series)
    session_empty.commit()
    model_fit = db.ModelFit(parameter_set_id=parameter_set.id, time_series_id=time_series.id, rmse=0.1, bias=0.0)
    crud.model_fit.add_many(session_empty, [model_fit])
    session_empty.expire_all()

    crud.parameter_set.delete(session_empty, parameter_set.id)
    session_empty.expire_all()
    # after deleting the parameter set, also associated model fits should be deleted
    assert session_empty.query(db.ModelFit).count() == 0
    remaining = session_empty.query(db.TimeSeries).one()
    assert remaining.parameter_set_id is None
    assert remaining.q_model == 2.0


def test_quality_flag_follows_current_thresholds(session_empty):
    parameter_set = _make_set(session_empty)
    time_series = db.TimeSeries(timestamp=datetime(2025, 2, 1), h=1.0)
    session_empty.add(time_series)
    session_empty.commit()
    model_fit = db.ModelFit(parameter_set_id=parameter_set.id, time_series_id=time_series.id, rmse=0.3, bias=-0.05)
    crud.model_fit.add_many(session_empty, [model_fit])
    settings = crud.model_settings.get(session_empty)

    assert model_fit.quality_flag(settings) == db.QualityFlag.OK
    crud.model_settings.update(session_empty, {"rmse_threshold": 0.2})
    assert model_fit.quality_flag(settings) == db.QualityFlag.HIGH_RMSE
    crud.model_settings.update(session_empty, {"rmse_threshold": None, "bias_threshold": 0.01})
    assert model_fit.quality_flag(settings) == db.QualityFlag.HIGH_BIAS


def test_manual_exclude_takes_precedence_over_quality_checks(session_empty):
    parameter_set = _make_set(session_empty)
    time_series = db.TimeSeries(timestamp=datetime(2025, 2, 1), h=1.0, manual_exclude=True)
    session_empty.add(time_series)
    session_empty.commit()
    model_fit = db.ModelFit(parameter_set_id=parameter_set.id, time_series_id=time_series.id, rmse=5.0)
    crud.model_fit.add_many(session_empty, [model_fit])
    settings = crud.model_settings.update(session_empty, {"rmse_threshold": 0.1})
    assert model_fit.quality_flag(settings) == db.QualityFlag.MANUAL_EXCLUDED
