"""Model for hydraulic model fitting settings."""

from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, validates

from orc_api.db import Base


class ModelSettings(Base):
    """Settings for the daily fitting of hydraulic model parameters and modelled discharge."""

    __tablename__ = "model_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now())
    enabled: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False, comment="Whether to fit parameters and model discharge."
    )
    model: Mapped[str] = mapped_column(
        String,
        default="log_shore",
        nullable=False,
        comment="Name of the hydraulic model used for fitting and discharge modelling.",
    )
    model_options: Mapped[dict] = mapped_column(
        JSON,
        default=dict,
        nullable=False,
        comment="Model specific options, such as fixed parameters (S0 is always given by the user).",
    )
    run_utc_offset_hours: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
        comment="Offset in hours from UTC at which the daily recalculation runs, e.g. 2.0 for UTC+2.",
    )
    auto_activate: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        comment="Whether a newly, latest fitted parameter set is activated automatically.",
    )
    fraction_velocimetry_threshold: Mapped[float] = mapped_column(
        Float,
        default=0.75,
        nullable=False,
        comment="Minimum fraction_velocimetry (optical coverage) for a time series to be used in fitting.",
    )
    short_window_days: Mapped[int] = mapped_column(
        Integer,
        default=60,
        nullable=False,
        comment="Number of days back from today for which all accepted analyses, based on the fraction threshold, "
        "are considered.",
    )
    long_window_days: Mapped[int] = mapped_column(
        Integer,
        default=365,
        nullable=False,
        comment="Number of days back from today for which only analyses with a high percentile water level are "
        "considered.",
    )
    long_window_percentile: Mapped[float] = mapped_column(
        Float,
        default=97.0,
        nullable=False,
        comment="Percentile of water levels in the long period above which time series are used in fitting.",
    )
    min_videos_short: Mapped[int] = mapped_column(
        Integer,
        default=250,
        nullable=False,
        comment="Minimum number of videos with sufficient optical coverage required in the short period to fit.",
    )
    rmse_threshold: Mapped[float] = mapped_column(
        Float,
        nullable=True,
        comment="RMSE above which a time series is flagged to be not included in fitting. Empty disables the check.",
    )
    bias_threshold: Mapped[float] = mapped_column(
        Float,
        nullable=True,
        comment="Absolute bias above which a time series is flagged to be not included in fitting. Empty disables "
        "the check.",
    )

    @validates("model")
    def validate_model(self, key, value):
        """Validate that a model name is given."""
        if not isinstance(value, str) or not value.strip():
            raise ValueError("model must be a non-empty string.")
        return value

    @validates("model_options")
    def validate_model_options(self, key, value):
        """Validate that model options are a dictionary."""
        if not isinstance(value, dict):
            raise ValueError("model_options must be a dictionary.")
        return value

    @validates("run_utc_offset_hours")
    def validate_run_utc_offset_hours(self, key, value):
        """Validate that the UTC offset is a valid timezone offset."""
        if value is None or not 0 <= value <= 23:
            raise ValueError("run_utc_offset_hours must be between 0 and 23.")
        return value

    @validates("fraction_velocimetry_threshold")
    def validate_fraction_velocimetry_threshold(self, key, value):
        """Validate that the optical coverage threshold is a fraction."""
        if value is None or not 0 <= value <= 100:
            raise ValueError("fraction_velocimetry_threshold must be between 0 and 100.")
        return value

    @validates("short_window_days")
    def validate_window_days(self, key, value):
        """Validate that window lengths are at least one day."""
        if value is None or value < 30:
            raise ValueError(f"{key} must be at least 30 day.")
        return value

    @validates("long_window_percentile")
    def validate_long_window_percentile(self, key, value):
        """Validate that the percentile is strictly between 0 and 100."""
        if value is None or not 0 < value < 100:
            raise ValueError("long_window_percentile must be larger than 0 and smaller than 100.")
        return value

    @validates("min_videos_short")
    def validate_min_videos_short(self, key, value):
        """Validate that the minimum number of videos is not negative."""
        if value is None or value < 10:
            raise ValueError("min_videos_short must be at least 10.")
        return value

    @validates("long_window_days")
    def validate_long_window_days(self, key, value):
        """Validate that the long window length is longer than the short window length and at least 30 days."""
        if value is None or value < 30:
            raise ValueError("long_window_days must be at least 30.")
        if (
            hasattr(self, "short_window_days")
            and self.short_window_days is not None
            and value <= self.short_window_days
        ):
            raise ValueError("long_window_days must be longer than short_window_days.")
        return value

    @validates("rmse_threshold", "bias_threshold", "outlier_threshold")
    def validate_thresholds(self, key, value):
        """Validate that quality thresholds are not negative when set."""
        if value is not None and value < 0:
            raise ValueError(f"{key} must be zero or larger when set.")
        return value

    def __str__(self):
        return "ModelSettings {} ({})".format(self.created_at, self.id)

    def __repr__(self):
        return "{}".format(self.__str__())
