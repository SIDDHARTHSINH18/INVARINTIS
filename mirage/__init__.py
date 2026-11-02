"""MIRAGE public SDK (installable, model-agnostic reliability verification).

Public surface: :mod:`mirage.api`. Internal engine modules (`engine/*`) are
not part of the compatibility contract and may change without a major version.

Observe-only by default: importing or instantiating this package never runs
fault injection, never mutates the host, and never alters agent behaviour.
"""

__version__ = "0.2.0"
API_VERSION = "v1"

__all__ = ["__version__", "API_VERSION", "api"]