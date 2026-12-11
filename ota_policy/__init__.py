"""Version comparison and an explicit update decision for OTA firmware.

The decision is a pure function of the current version, the offered version and
a policy, so a device can log exactly why it did or did not update, and a test
can pin that reason.
"""

from .policy import Decision, UpdatePolicy, decide
from .version import Version

__all__ = ["Version", "UpdatePolicy", "Decision", "decide"]

__version__ = "0.1.0"
