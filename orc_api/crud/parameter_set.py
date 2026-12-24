"""CRUD operations for hydraulic model parameter sets."""

from sqlalchemy.orm import Session

from orc_api import db as models


def add(db: Session, parameter_set: models.ParameterSet):
    """Add a parameter set. The set is inactive until activated."""
    parameter_set.is_active = False
    db.add(parameter_set)
    db.commit()
    return parameter_set


def get(db: Session, parameter_set_id: int):
    """Get a parameter set by id."""
    return db.query(models.ParameterSet).filter(models.ParameterSet.id == parameter_set_id).first()


def get_active(db: Session):
    """Get the active parameter set, or None if no set is active."""
    return db.query(models.ParameterSet).filter(models.ParameterSet.is_active).first()


def list_all(db: Session):
    """List all parameter sets, most recent first."""
    return db.query(models.ParameterSet).order_by(models.ParameterSet.created_at.desc()).all()


def activate(db: Session, parameter_set_id: int):
    """Activate a parameter set and deactivate the previously active set in one transaction.

    The previous set is deactivated and flushed before the new set is activated, so the database
    unique index on the active flag is never violated.
    """
    parameter_set = get(db, parameter_set_id)
    if parameter_set is None:
        raise ValueError(f"No parameter set with id {parameter_set_id}.")
    try:
        db.query(models.ParameterSet).filter(
            models.ParameterSet.is_active,
            models.ParameterSet.id != parameter_set_id,
        ).update({"is_active": False}, synchronize_session="fetch")
        db.flush()
        parameter_set.is_active = True
        db.commit()
    except Exception:
        db.rollback()
        raise
    return parameter_set


def deactivate(db: Session, parameter_set_id: int):
    """Deactivate a parameter set."""
    parameter_set = get(db, parameter_set_id)
    if parameter_set is None:
        raise ValueError(f"No parameter set with id {parameter_set_id}.")
    parameter_set.is_active = False
    db.commit()
    return parameter_set


def delete(db: Session, parameter_set_id: int):
    """Delete a parameter set and its model fits."""
    db.query(models.ParameterSet).filter(models.ParameterSet.id == parameter_set_id).delete()
    db.commit()
