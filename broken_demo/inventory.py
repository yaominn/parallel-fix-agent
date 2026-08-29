"""A tiny inventory ledger.

NOTE: this module is unfinished. add_item works; the rest is not implemented yet.
"""


class Inventory:
    def __init__(self):
        self.items = {}

    def add_item(self, name, quantity, unit_price):
        """Add stock. Adding an existing name increases its quantity."""
        if name in self.items:
            self.items[name]["quantity"] += quantity
        else:
            self.items[name] = {"quantity": quantity, "unit_price": unit_price}

    def remove_item(self, name, quantity):
        """Remove `quantity` units of `name`.

        Drop the entry entirely once its quantity reaches zero. Raise KeyError if
        the name is unknown, ValueError if there is not enough stock.
        """
        raise NotImplementedError

    def total_value(self):
        """Sum of quantity * unit_price across all items."""
        raise NotImplementedError

    def item_count(self):
        """Number of distinct item names currently held."""
        raise NotImplementedError
