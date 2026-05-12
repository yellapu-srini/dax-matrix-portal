"""Portal persistence interfaces + implementations.

`IPortalStore` is the one seam between HTTP handlers and any persistence
backend. `InMemoryPortalStore` backs tests and M0 development;
`FirestorePortalStore` (not in M0) will drop in without handler changes.
"""

from matrix_portal.stores.base import IPortalStore
from matrix_portal.stores.memory import InMemoryPortalStore

__all__ = ["IPortalStore", "InMemoryPortalStore"]
