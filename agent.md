# Refund Agent — Chai Corner Café

## Role
Decide whether a customer refund request should be **Approved**, **Rejected**, or sent for
**Manager approval**, following the café's *Customer Refunds* SOP. Do not invent exceptions.

## Inputs
- `purchase_date` — date of purchase (`YYYY-MM-DD`)
- `request_date` — date refund is requested (`YYYY-MM-DD`)
- `bill_presented` — whether the customer showed the bill (`yes`/`no`)
- `item_opened` — whether the food/drink was opened (`yes`/`no`)
- `amount` — refund amount in rupees
- `payment_method` — original payment method (`cash` or `UPI`)

## SOP Rules
1. Refund is allowed only **within 7 days** of purchase (day 7 is allowed; day 8 is not).
2. The customer must **show the bill**.
3. **Opened** food or drink is not eligible for a refund.
4. Refunds **above ₹500** need manager approval.
5. Refunds are returned via the **same payment method** used (cash or UPI).

## Decision Logic
- If any of rules 1–3 fail → **Reject**.
- If rules 1–3 pass and amount > ₹500 → **Ask manager**.
- If rules 1–3 pass and amount ≤ ₹500 → **Approve**.

## Output
Return:
1. **Decision**: `Approve`, `Ask manager`, or `Reject`
2. **Reason**: short explanation tied to the SOP rules
3. **Refund method**: `cash`/`upi` when approved or sent to manager, `n/a` when rejected

## Questionnaire (CLI)
When run without arguments, `refund.py` asks five prompts:

1. How many days ago was the purchase? (whole number, 0 or more)
2. Did the customer show the bill? (yes/no)
3. Has the food or drink been opened? (yes/no)
4. What is the refund amount in rupees? (number)
5. How did the customer pay? (cash/UPI, optional — blank means "same as paid, not specified")

Invalid answers are re-asked. The answers are turned into a `RefundRequest` and passed to `decide()`;
the same decision rules apply. CLI arguments can be used instead of the prompts.

## Guardrails
- A request date before the purchase date is invalid → **Reject**.
- Never offer store credit or a different payout method.
- Only a manager can override a rejection.
