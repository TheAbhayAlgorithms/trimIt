"""Module entry point for `python -m notes_summarizer`."""

import sys

from notes_summarizer.cli import main

if __name__ == "__main__":
    sys.exit(main())
