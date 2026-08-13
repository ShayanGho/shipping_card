import csv
from math import ceil
# Your task is to implement a shopping cart component that supports:
#   1. Adding and removing items
#   2. Calculating subtotal
#   3. Applying taxes (you can assume 5% on taxable products)
#   4. Applying shipping
#   5. Applying a specific promotional deal:
#      - Bundle Deal: Buy a tent and a sleeping bag then flashlight 50% off
#      - Buy two get one free: Buy a tent and a sleeping bag then get the flashlight free

SHIPPING_CENTS_PER_KG = 50
TAX_RATE = 0.05

class Product:
    def __init__(
        self,
        sku: str,
        name: str,
        price_cents: int,
        taxable: bool,
        weight_grams: int,
    ):
        self.sku = sku
        self.name = name
        self.price_cents = price_cents
        self.taxable = taxable
        self.weight_grams = weight_grams

    @classmethod
    def catalog_from_csv(cls, filepath) -> list["Product"]:
        with open(filepath, newline="") as f:
            return [
                cls(
                    sku=row["sku"],
                    name=row["name"].lower(),
                    price_cents=int(row["price_cents"]),
                    taxable=row["taxable"].strip().lower() == "true",
                    weight_grams=int(row["weight_grams"]),
                )
                for row in csv.DictReader(f)
            ]


class Promotion:
    def __init__(self, requirements: dict[str, int] | None = None, discounted_sku: str | None = None, percentage: float | None = None):
        self.requirements = requirements
        self.discounted_sku = discounted_sku
        self.percentage = percentage

    def apply(self, items, catalog) -> float:
        """
        need to make sure all the requirements are met for the promotion to be applied
        Example: Buy a tent and a sleeping bag then flashlight 50% off
        so both tent and sleeping bag should be in the cart to apply the promotion
        and only 1 flashlight will be discounted per 1 tent and 1 sleeping bag
        applied to the cart.        
        """

        bundles = min(items.get(sku, 0) // qty for sku, qty in self.requirements.items())
        units = min(bundles, items.get(self.discounted_sku, 0))
        per_unit = catalog[self.discounted_sku].price_cents * self.percentage // 100
        return units * per_unit


class ShoppingCart:

    def __init__(self, catalog: list[Product], promotions: list[Promotion] | None = None):
        self.catalog = {p.sku: p for p in catalog}
        self.promotions = promotions or []
        self.items: dict[str, int] = {}

    def add_item(self, sku: str, quantity: int=1, all=False):
        """
        add an item to the cart
        if the item is already in the cart, and all is False, then add the quantity to the item
        if the item is not in the cart, then add the item to the cart with the quantity
        if all is True, then add the item to the cart with the quantity and remove the item from the cart
        """
        if sku not in self.catalog:
            return False
        if sku in self.items and not all:
            self.items[sku] += quantity
        else:
            self.items[sku] = quantity

    def remove_item(self, sku: str, quantity: int=1, all=False):
        """
        remove an item from the cart
        if the item is not in the cart, then raise an error
        if the item is in the cart, and all is False, then remove the quantity from the item
        if all is True, then remove the item from the cart
        """
        if sku not in self.items:
            return
        if all or quantity >= self.items[sku]:
            del self.items[sku]
        else:
            self.items[sku] -= quantity
        return True

    def sku_subtotal(self, sku: str) -> float:
        """calculate the subtotal per sku post-promotion (pre-tax)"""

        # calculate subtotal per sku quantity * price and apply promotion if applicable
        quantity = self.items[sku]
        price = self.catalog[sku].price_cents
        gross = quantity * price

        for promotion in self.promotions:
            if sku == promotion.discounted_sku:
                gross -= promotion.apply(self.items, self.catalog)
        return gross

    def sub_totals_by_sku(self) -> dict[str, float]:
        """calculate the subtotal per sku post-promotion (pre-tax)"""
        return {sku: self.sku_subtotal(sku) for sku in self.items}

    def total(self) -> float:
        """calculate the total cost of the items in cart"""
        subtotals = self.sub_totals_by_sku()
        subtotal = sum(subtotals.values())
        tax = round(sum(cents for sku, cents in subtotals.items()
                        if self.catalog[sku].taxable) * TAX_RATE)
        weight = sum(self.catalog[sku].weight_grams * qty
                     for sku, qty in self.items.items())
        shipping = ceil(weight / 1000) * SHIPPING_CENTS_PER_KG if weight else 0
        return (subtotal + tax + shipping) / 100
       
def test_buy_two_get_one_free_deal():
    catalog = Product.catalog_from_csv("product_catalog.csv")
    deal = Promotion(requirements={"SKU1": 1, "SKU2": 1}, discounted_sku="SKU3", percentage=100)
    cart = ShoppingCart(catalog, promotions=[deal])

    cart.add_item("SKU1")               # tent          20000
    cart.add_item("SKU2")             # sleeping bag  10000
    cart.add_item("SKU3")            # flashlight     3000 -> 0 (free)
    cart.add_item("SKU4")               # water bottle    150 (not taxable)

    assert cart.sku_subtotal("SKU3") == 0
    assert cart.sub_totals_by_sku() == {
        "SKU1": 20000, "SKU2": 10000, "SKU3": 0, "SKU4": 150,
    }
    # subtotal 30150 + tax 5% of 30150 = 1500 + shipping 9 kg = 450
    assert cart.total() == 321.00
    print("test_buy_two_get_one_free_deal passed")


def test_buy_two_get_one_50_percent_off_deal():
    catalog = Product.catalog_from_csv("product_catalog.csv")
    deal = Promotion(requirements={"SKU1": 1, "SKU2": 1}, discounted_sku="SKU3", percentage=50)
    cart = ShoppingCart(catalog, promotions=[deal])
    cart.add_item("SKU1")               # tent          20000
    cart.add_item("SKU2")             # sleeping bag  10000
    cart.add_item("SKU3")            # flashlight     3000 -> 1500 (deal)
    cart.add_item("SKU4")               # water bottle    150 (not taxable)

    assert cart.sku_subtotal("SKU3") == 1500
    assert cart.sub_totals_by_sku() == {
        "SKU1": 20000, "SKU2": 10000, "SKU3": 1500, "SKU4": 150,
    }
    # subtotal 31650 + tax 5% of 31650 = 1575 + shipping 9 kg = 450
    assert cart.total() == 336.75
    print("test_buy_two_get_one_50_percent_off_deal passed")


if __name__ == "__main__":
    test_buy_two_get_one_free_deal()
    test_buy_two_get_one_50_percent_off_deal()