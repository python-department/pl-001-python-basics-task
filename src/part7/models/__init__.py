"""Data models for part7.

The package re-exports the models of its modules:

* :class:`~src.part7.models.product.Product` -- a product with a
  normalised name and price;
* :class:`~src.part7.models.stats.CallStat` -- the call statistics of a
  single function.
"""

from typing import Final

from .product import Product
from .stats import CallStat


__all__: Final[list[str]] = [
    "CallStat",
    "Product",
]
