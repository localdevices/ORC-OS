"""Model for time series used in a parameter set."""

import enum

from sqlalchemy import Boolean, Float, ForeignKey, Integer, UniqueConstraint, false
from sqlalchemy.orm import Mapped, mapped_column, relationship

from orc_api.db import Base


class QualityFlag(enum.Enum):
    """Quality flag of a time series with respect to a parameter set."""

    OK = "ok"
    MANUAL_EXCLUDED = "manual_excluded"
    HIGH_RMSE = "high_rmse"
    HIGH_BIAS = "high_bias"


class ModelFit(Base):
    """Stores the fit statistics of one time series in one parameter set.

    The quality flag is not stored. It is evaluated on the fly from the thresholds in the current model settings,
    so changing a threshold changes the flags without rewriting any records.
    """

    __tablename__ = "model_fit"
    __table_args__ = (UniqueConstraint("parameter_set_id", "time_series_id", name="uq_model_fit_set_time_series"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    parameter_set_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("parameter_set.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    time_series_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("time_series.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    included: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default=false(),
        nullable=False,
        comment="Whether this time series was used in the fit.",
    )
    rmse: Mapped[float] = mapped_column(Float, nullable=True, comment="RMSE between modelled and measured velocities.")
    bias: Mapped[float] = mapped_column(Float, nullable=True, comment="Bias between modelled and measured velocities.")

    parameter_set = relationship("ParameterSet", back_populates="model_fits")
    time_series = relationship("TimeSeries")

    def quality_flag(self, settings) -> QualityFlag:
        """Evaluate the quality flag using the thresholds in the given model settings.

        Manual exclusion takes precedence, followed by outlier, high RMSE and high bias. Checks are skipped when
        their threshold is not set or the value is not available.
        """
        if self.time_series is not None and self.time_series.manual_exclude:
            return QualityFlag.MANUAL_EXCLUDED
        if settings.rmse_threshold is not None and self.rmse is not None:
            if self.rmse > settings.rmse_threshold:
                return QualityFlag.HIGH_RMSE
        if settings.bias_threshold is not None and self.bias is not None:
            if abs(self.bias) > settings.bias_threshold:
                return QualityFlag.HIGH_BIAS
        return QualityFlag.OK
