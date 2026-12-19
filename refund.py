"""Refund decision engine for Chai Corner Café.

Implements the rules from the "Customer Refunds" SOP:

1. A refund is allowed only within 7 days of purchase.
2. The customer must show the bill.
3. Opened food or drink gets no refund.
4. Refunds above INR 500 need manager approval.
5. Refunds are paid back the same way the customer paid (cash or UPI).

Run with no arguments for the interactive questionnaire:

    python refund.py

Or pass the answers as arguments:

    python refund.py --purchase 2026-12-10 --request 2026-12-14 \
        --bill --amount 450 --payment UPI
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from datetime import date, timedelta
from enum import Enum

# --- SOP constants ---------------------------------------------------------

REFUND_WINDOW_DAYS = 7
MANAGER_APPROVAL_LIMIT = 500.0  # rupees
VALID_PAYMENT_METHODS = ("cash", "upi")


# --- Domain types ----------------------------------------------------------

class Decision(str, Enum):
    """The three possible outcomes of a refund request."""

    APPROVE = "Approve"
    ASK_MANAGER = "Ask manager"
    REJECT = "Reject"


@dataclass(frozen=True)
class RefundRequest:
    """Everything needed to evaluate one refund request."""

    purchase_date: date
    request_date: date
    bill_presented: bool
    item_opened: bool
    amount: float
    payment_method: str | None

    def __post_init__(self) -> None:
        if self.amount < 0:
            raise ValueError("amount cannot be negative")
        if (
            self.payment_method is not None
            and self.payment_method.lower() not in VALID_PAYMENT_METHODS
        ):
            raise ValueError(
                f"payment_method must be one of {', '.join(VALID_PAYMENT_METHODS)} "
                "or None"
            )


@dataclass(frozen=True)
class RefundResult:
    """Outcome plus the reasoning behind it."""

    decision: Decision
    reasons: list[str]
    refund_method: str | None = None

    def summary(self) -> str:
        """Human-readable one-shot answer for staff."""
        lines = [f"Decision: {self.decision.value}"]
        lines.extend(f"  - {reason}" for reason in self.reasons)

        if self.decision is Decision.REJECT:
            method = "n/a"
        elif self.refund_method:
            method = self.refund_method
        else:
            method = "same as paid (not specified)"
        lines.append(f"Refund method: {method}")
        return "\n".join(lines)


# --- Rules -----------------------------------------------------------------

def failed_basic_rules(request: RefundRequest) -> list[str]:
    """Return the SOP rules (1-3) that fail, or an empty list if all pass."""
    failures: list[str] = []

    days_since_purchase = (request.request_date - request.purchase_date).days
    if days_since_purchase < 0:
        failures.append("Request date is before the purchase date.")
    elif days_since_purchase > REFUND_WINDOW_DAYS:
        failures.append(
            f"Refund made {days_since_purchase} days after purchase "
            f"(limit: {REFUND_WINDOW_DAYS} days)."
        )

    if not request.bill_presented:
        failures.append("Customer did not show the bill.")

    if request.item_opened:
        failures.append("Item has been opened.")

    return failures


def decide(request: RefundRequest) -> RefundResult:
    """Apply the SOP and return the decision with supporting reasons."""
    failures = failed_basic_rules(request)
    if failures:
        return RefundResult(decision=Decision.REJECT, reasons=failures)

    method = request.payment_method.lower() if request.payment_method else None
    if request.amount > MANAGER_APPROVAL_LIMIT:
        return RefundResult(
            decision=Decision.ASK_MANAGER,
            reasons=[
                f"Amount Rs.{request.amount:.2f} is above Rs.{MANAGER_APPROVAL_LIMIT:.0f}; "
                "manager approval is required."
            ],
            refund_method=method,
        )

    return RefundResult(
        decision=Decision.APPROVE,
        reasons=["All refund conditions are met."],
        refund_method=method,
    )


# --- Questionnaire ---------------------------------------------------------

def _ask_yes_no(prompt: str) -> bool:
    """Ask a yes/no question, repeating until the answer is valid."""
    while True:
        answer = input(f"{prompt} (yes/no): ").strip().lower()
        if answer in ("yes", "y"):
            return True
        if answer in ("no", "n"):
            return False
        print("Please answer 'yes' or 'no'.")


def _ask_non_negative_int(prompt: str) -> int:
    """Ask for a whole number of days, repeating until the answer is valid."""
    while True:
        raw = input(f"{prompt}: ").strip()
        try:
            value = int(raw)
        except ValueError:
            print("Please enter a whole number.")
            continue
        if value < 0:
            print("Please enter 0 or more.")
            continue
        return value


def _ask_amount(prompt: str) -> float:
    """Ask for a rupee amount, repeating until the answer is valid."""
    while True:
        raw = input(f"{prompt}: ").strip()
        try:
            value = float(raw)
        except ValueError:
            print("Please enter an amount in rupees.")
            continue
        if value < 0:
            print("Please enter 0 or more.")
            continue
        return value


def _ask_payment_method(prompt: str) -> str | None:
    """Ask for an optional payment method; blank means 'not specified'."""
    while True:
        answer = input(f"{prompt} (cash/UPI, blank to skip): ").strip().lower()
        if not answer:
            return None
        if answer in VALID_PAYMENT_METHODS:
            return answer
        print("Please enter 'cash', 'UPI', or leave blank.")


def run_questionnaire() -> RefundRequest:
    """Ask the four SOP questions plus one optional payment question."""
    print("Chai Corner Cafe - refund check")
    print("-" * 31)

    days_since_purchase = _ask_non_negative_int(
        "1. How many days ago was the purchase?"
    )
    bill_presented = _ask_yes_no("2. Did the customer show the bill?")
    item_opened = _ask_yes_no("3. Has the food or drink been opened?")
    amount = _ask_amount("4. What is the refund amount in rupees?")
    payment_method = _ask_payment_method("5. How did the customer pay?")

    today = date.today()
    return RefundRequest(
        purchase_date=today - timedelta(days=days_since_purchase),
        request_date=today,
        bill_presented=bill_presented,
        item_opened=item_opened,
        amount=amount,
        payment_method=payment_method,
    )


# --- CLI -------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Check a refund against the café SOP.")
    parser.add_argument("--purchase", required=True, type=date.fromisoformat,
                        help="Purchase date as YYYY-MM-DD")
    parser.add_argument("--request", required=True, type=date.fromisoformat,
                        help="Refund request date as YYYY-MM-DD")
    parser.add_argument("--bill", action="store_true", help="Customer showed the bill")
    parser.add_argument("--opened", action="store_true", help="Item was opened")
    parser.add_argument("--amount", required=True, type=float, help="Refund amount in rupees")
    parser.add_argument("--payment", required=True, choices=VALID_PAYMENT_METHODS,
                        help="Original payment method")
    return parser.parse_args()


def main() -> None:
    """Run the questionnaire when no arguments are given, else use the CLI."""
    if sys.argv[1:]:
        args = parse_args()
        request = RefundRequest(
            purchase_date=args.purchase,
            request_date=args.request,
            bill_presented=args.bill,
            item_opened=args.opened,
            amount=args.amount,
            payment_method=args.payment,
        )
    else:
        request = run_questionnaire()

    print(decide(request).summary())


if __name__ == "__main__":
    main()
