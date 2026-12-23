"""Private exact-native-epoch diagnostics; importing never loads native science."""

from .capture import CaptureSession, EpochCaptureError, qualified_clock

__all__ = ["CaptureSession", "EpochCaptureError", "qualified_clock"]
