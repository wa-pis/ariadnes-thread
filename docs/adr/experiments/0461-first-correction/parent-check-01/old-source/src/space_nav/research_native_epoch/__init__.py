"""Optional epoch and terminal diagnostics; imports never load native science."""

from .capture import CaptureSession, EpochCaptureError, qualified_clock

__all__ = ["CaptureSession", "EpochCaptureError", "qualified_clock"]
