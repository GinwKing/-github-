"""Backward-compatible entry point.

The original chapter-2 script kept this filename, so PyCharm can still run it.
New code lives in the ``ai_partner_app`` package; both files start the same app.
"""

from ai_partner_app.main import main

if __name__ == "__main__":
    main()
