"""Hivemind. On Windows the installed app's bundled tools go on PATH first
(datapaths.use_bundled_tesseract says why)."""
import os

if os.name == "nt":                                  # pragma: no cover (Windows)
    from .datapaths import (open_images_by_any_name, pass_utf8_mode_on,
                            print_any_letter, use_bundled_tesseract)
    use_bundled_tesseract()
    pass_utf8_mode_on()
    print_any_letter()
    if not all(p.isascii() for p in (__file__, *(os.environ.get(k, "") for k in
                                     ("LOCALAPPDATA", "APPDATA", "TEMP", "USERPROFILE")))):
        open_images_by_any_name()        # only a PC that needs it: it imports cv2
