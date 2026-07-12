class AeroCastServiceError(Exception):
    """Base class for safe, expected service failures."""


class ConfigurationError(AeroCastServiceError):
    """Required deployment configuration is unavailable."""


class ExternalServiceError(AeroCastServiceError):
    """An external provider failed or returned invalid data."""


class InsufficientHistoryError(AeroCastServiceError):
    """There are too few complete observations for the model."""


class FeaturePipelineError(AeroCastServiceError):
    """Production inputs cannot reproduce the trained feature pipeline."""


class ModelArtifactError(AeroCastServiceError):
    """A saved model artifact is absent or incompatible."""
