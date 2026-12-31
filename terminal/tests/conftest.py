"""Tests ask no exchange: the lists of what NSE and BSE have are the repository's copy, and what a test puts there."""
import os
import tempfile

os.environ["ANUMAAN_LISTS_OFF"] = "1"
os.environ["ANUMAAN_LISTS"] = tempfile.mkdtemp(prefix="anumaan-test-lists-")
