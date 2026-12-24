"""CRUD operations for time series used in parameter sets."""

from sqlalchemy.orm import Session

from orc_api import db as models


def add_many(db: Session, model_fits: list[models.ModelFit]):
    """Add several model fits in one transaction."""
    db.add_all(model_fits)
    db.commit()
    return model_fits


def list_for_parameter_set(db: Session, parameter_set_id: int):
    """List all model fits of a parameter set."""
    return (
        db.query(models.ModelFit)
        .filter(models.ModelFit.parameter_set_id == parameter_set_id)
        .order_by(models.ModelFit.time_series_id)
        .all()
    )


def quality_flags(db: Session, parameter_set_id: int, settings: models.ModelSettings):
    """Return the quality flag of each model fit in a parameter set, evaluated with the current settings.

    Returns a list of (time_series_id, QualityFlag) tuples. Nothing is written to the database.
    """
    return [(fit.time_series_id, fit.quality_flag(settings)) for fit in list_for_parameter_set(db, parameter_set_id)]
