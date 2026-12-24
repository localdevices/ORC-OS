"""Model for fitted hydraulic model parameter sets."""

from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, Index, Integer, String, false, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from orc_api.db import RemoteBase


class ParameterSet(RemoteBase):
    """A set of hydraulic model parameters fitted on a short and long period.

    Only one parameter set can be active at a time. This is enforced by a partial unique index.
    """

    __tablename__ = "parameter_set"
    # create a unique constraint to ensure there is only one active parameter set at a time
    __table_args__ = (
        Index(
            "uq_parameter_set_single_active",
            "is_active",
            unique=True,
            sqlite_where=text("is_active = 1"),
        ),
    )

    model: Mapped[str] = mapped_column(String, nullable=False, comment="Name of the hydraulic model.")
    parameters: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
        comment="Fitted model parameters as free-form key/value pairs, so any model can store its own parameters.",
    )
    settings_snapshot: Mapped[dict] = mapped_column(
        JSON, nullable=True, comment="Model settings used to create this parameter set."
    )
    short_start: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    short_end: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    long_start: Mapped[datetime] = mapped_column(
        DateTime, nullable=True, comment="Empty if no long period data was used."
    )
    long_end: Mapped[datetime] = mapped_column(
        DateTime, nullable=True, comment="Empty if no long period data was used."
    )
    n_videos: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    rmse: Mapped[float] = mapped_column(Float, nullable=True, comment="RMSE of the fit over all used transects.")
    bias: Mapped[float] = mapped_column(Float, nullable=True, comment="Bias of the fit over all used transects.")
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default=false(),
        nullable=False,
        comment="Whether this parameter set is used for modelling discharge. Only one set can be active.",
    )

    model_fits = relationship(
        "ModelFit",
        back_populates="parameter_set",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    time_series = relationship("TimeSeries", back_populates="parameter_set", passive_deletes=True)

    def __str__(self):
        return "ParameterSet {} ({}, active={})".format(self.created_at, self.id, self.is_active)

    def __repr__(self):
        return "{}".format(self.__str__())
