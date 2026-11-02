"""INVARIANTIS private verification service (server side, NOT distributed).

Wraps the proprietary MIRAGE engine behind an authenticated HTTP API that only
runs allowlisted, predefined demonstration scenarios. Customer code is never
accepted or executed. Standard library only.
"""

PRODUCT = "INVARIANTIS"
SERVICE_VERSION = "1.0.0-beta.1"
API_VERSION = "v1"
