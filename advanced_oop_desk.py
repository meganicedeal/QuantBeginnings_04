"""
QUANT BEGINNINGS 04 - ADVANCED OOP FOR A TRADING DESK
========================================================
QuantBeginnings_01 covered core OOP (classes, encapsulation, abstraction,
inheritance, polymorphism, constructors, this/super). This file goes one
level deeper into Python-specific OOP tools that quant codebases lean on
constantly: @staticmethod / @classmethod, @property, OPERATOR OVERLOADING
(dunder methods), MIXINS (Python's alternative to multiple inheritance),
Enum, and dataclasses.
"""

from enum import Enum, auto
from dataclasses import dataclass, field


# ---------------------------------------------------------------------------
# 1. ENUM
# ---------------------------------------------------------------------------
# Instead of comparing fragile strings like "BUY"/"buy"/"Buy", an Enum
# gives you a fixed, typo-proof set of named constants -- essential for
# order sides, order status, etc.
class OrderSide(Enum):
    BUY = auto()
    SELL = auto()


class OrderStatus(Enum):
    PENDING = auto()
    FILLED = auto()
    REJECTED = auto()


# ---------------------------------------------------------------------------
# 2. DATACLASSES
# ---------------------------------------------------------------------------
# @dataclass auto-generates __init__, __repr__ and __eq__ for simple
# "data container" classes, so you don't hand-write boilerplate for
# something as simple as a single trade record.
@dataclass
class Trade:
    ticker: str
    quantity: int
    price: float
    side: OrderSide
    status: OrderStatus = OrderStatus.PENDING
    tags: list = field(default_factory=list)  # avoids the mutable-default trap

    @property
    def notional(self):
        # PROPERTY on a dataclass too -> computed fields work fine here.
        return self.quantity * self.price


# ---------------------------------------------------------------------------
# 3. @staticmethod vs @classmethod vs instance method
# ---------------------------------------------------------------------------
class Position:
    """
    Demonstrates the three method "flavors":
    - instance method  -> needs self, operates on ONE position
    - @classmethod     -> needs cls, can build/alter the class itself
                          (used here as an alternative constructor)
    - @staticmethod    -> needs neither, just lives inside the class for
                          organization (a pure utility function)
    """
    contract_multiplier = 1  # class-level attribute (shared by all instances)

    def __init__(self, ticker, quantity, avg_price):
        self.ticker = ticker
        self.quantity = quantity
        self.avg_price = avg_price

    # --- instance method ---
    def market_value(self, current_price):
        return self.quantity * current_price * Position.contract_multiplier

    # --- classmethod: alternative constructor from a raw trade dict ---
    @classmethod
    def from_trade_dict(cls, trade_dict):
        return cls(
            ticker=trade_dict["ticker"],
            quantity=trade_dict["qty"],
            avg_price=trade_dict["price"],
        )

    # --- classmethod: changes something shared by the WHOLE class ---
    @classmethod
    def set_contract_multiplier(cls, multiplier):
        cls.contract_multiplier = multiplier

    # --- staticmethod: doesn't need self or cls at all ---
    @staticmethod
    def round_lot(quantity, lot_size=100):
        """Rounds a quantity down to the nearest tradeable lot size."""
        return (quantity // lot_size) * lot_size


# ---------------------------------------------------------------------------
# 4. @property (getter/setter without ugly get_x() / set_x() calls)
# ---------------------------------------------------------------------------
class RiskLimit:
    """
    ENCAPSULATION revisited with Python's idiomatic tool: @property lets
    'limit.max_leverage = 5' look like plain attribute access while still
    running validation behind the scenes -- nicer than explicit
    get_max_leverage()/set_max_leverage() from QuantBeginnings_01.
    """
    def __init__(self, max_leverage):
        self._max_leverage = None
        self.max_leverage = max_leverage  # goes through the setter below

    @property
    def max_leverage(self):
        return self._max_leverage

    @max_leverage.setter
    def max_leverage(self, value):
        if value <= 0:
            raise ValueError("Leverage limit must be positive")
        self._max_leverage = value


# ---------------------------------------------------------------------------
# 5. OPERATOR OVERLOADING (dunder methods)
# ---------------------------------------------------------------------------
class Money:
    """
    Overloads +, -, ==, <, and str() so Money objects behave like numbers
    but stay currency-safe. This is POLYMORPHISM again, but applied to
    Python's own operators instead of a custom method name.
    """
    def __init__(self, amount, currency="USD"):
        self.amount = amount
        self.currency = currency

    def __add__(self, other):          # enables: money1 + money2
        self._check_same_currency(other)
        return Money(self.amount + other.amount, self.currency)

    def __sub__(self, other):          # enables: money1 - money2
        self._check_same_currency(other)
        return Money(self.amount - other.amount, self.currency)

    def __eq__(self, other):           # enables: money1 == money2
        return self.amount == other.amount and self.currency == other.currency

    def __lt__(self, other):           # enables: money1 < money2
        self._check_same_currency(other)
        return self.amount < other.amount

    def __repr__(self):                # controls how it prints
        return f"{self.amount:,.2f} {self.currency}"

    def _check_same_currency(self, other):
        if self.currency != other.currency:
            raise ValueError("Cannot combine different currencies")


# ---------------------------------------------------------------------------
# 6. MIXINS (Python's clean alternative to problematic multiple inheritance)
# ---------------------------------------------------------------------------
class SerializableMixin:
    """A mixin adds ONE reusable capability to any class that inherits it."""
    def to_dict(self):
        return {k: v for k, v in self.__dict__.items() if not k.startswith("_")}


class LoggableMixin:
    """A second, independent capability -- combined via multiple inheritance."""
    def log(self, message):
        print(f"  [LOG:{type(self).__name__}] {message}")


class Instrument(SerializableMixin, LoggableMixin):
    """
    Instrument gets BOTH to_dict() and log() for free, without a deep,
    fragile single-parent inheritance chain -- each capability comes from
    its own small, focused mixin.
    """
    def __init__(self, ticker, sector):
        self.ticker = ticker
        self.sector = sector


# ---------------------------------------------------------------------------
# PUTTING IT ALL TOGETHER
# ---------------------------------------------------------------------------
def run_demo():
    print("=== QuantBeginnings_04: Advanced OOP for a Trading Desk ===\n")

    # Enum + dataclass
    t1 = Trade(ticker="JSQ", quantity=100, price=182.35, side=OrderSide.BUY)
    t1.status = OrderStatus.FILLED
    print(f"Trade: {t1}")
    print(f"Notional (dataclass property): {t1.notional:.2f}")

    # static / class methods
    pos = Position.from_trade_dict({"ticker": "HRT", "qty": 250, "price": 44.10})
    print(f"\nPosition built via classmethod: {pos.ticker} x{pos.quantity}")
    Position.set_contract_multiplier(100)   # e.g. switching to futures contracts
    print(f"Market value with multiplier=100: {pos.market_value(45.0):,.2f}")
    print(f"Rounded lot (staticmethod): {Position.round_lot(347)}")

    # property
    print("\n--- RiskLimit with @property validation ---")
    limit = RiskLimit(max_leverage=5)
    print(f"Current max leverage: {limit.max_leverage}")
    try:
        limit.max_leverage = -1
    except ValueError as e:
        print(f"Rejected bad value as expected: {e}")

    # operator overloading
    print("\n--- Money with operator overloading ---")
    cash = Money(10_000)
    fee = Money(49.99)
    after_fee = cash - fee
    print(f"{cash} - {fee} = {after_fee}")
    print(f"Is remaining cash less than starting cash? {after_fee < cash}")

    # mixins
    print("\n--- Instrument using two mixins at once ---")
    inst = Instrument(ticker="XTX", sector="Market Making")
    inst.log("created new instrument")
    print(f"Serialized via mixin: {inst.to_dict()}")


if __name__ == "__main__":
    run_demo()
