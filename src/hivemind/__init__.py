"""Hivemind. On Windows the installed app's bundled tools go on PATH first
(datapaths.use_bundled_tesseract says why)."""
import os

if os.name == "nt":                                  # pragma: no cover (Windows)
    from .datapaths import pass_utf8_mode_on, use_bundled_tesseract
    use_bundled_tesseract()
    pass_utf8_mode_on()
