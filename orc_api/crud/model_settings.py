"""CRUD operations for the hydraulic model settings."""

from sqlalchemy.orm import Session

from orc_api import db as models


def get(db: Session):
    """Get the model settings, creating default settings if none exist."""
    model_settings = db.query(models.ModelSettings).first()
    if model_settings is None:
        model_settings = models.ModelSettings()
        db.add(model_settings)
        db.commit()
    return model_settings


def update(db: Session, values: dict):
    """Update the model settings with the given values and return the updated settings."""
    model_settings = get(db)
    for key, value in values.items():
        setattr(model_settings, key, value)
    db.commit()
    return model_settings
