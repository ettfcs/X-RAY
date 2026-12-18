"""Make unittest discover -s tests -t . importable in extracted ZIPs.

Also keeps the tests away from the owner's real list of known records: every test
process gets a list of its own, removed when the process ends.
"""

import atexit
import os
import shutil
import tempfile

if "XRAY_KNOWN_RECORDS" not in os.environ:
    _known = tempfile.mkdtemp(prefix="xray-known-")
    os.environ["XRAY_KNOWN_RECORDS"] = _known
    atexit.register(shutil.rmtree, _known, True)
