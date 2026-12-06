# Financial Validation Report

## Verified Financial Calculations (`backend/app/routers/commercial.py`)
- **Gross Revenue:** Sum of `Payment.amount` where `Payment.status == VERIFIED`. Verified in `J26` (`₹1,000`).
- **Refunds & Net Revenue:** `net_revenue = gross_revenue - sum(Request.refund_amount for REFUNDED)`. Verified in `J25` (`₹1,000 - ₹1,000 = ₹0`).
- **Expenses & Estimated Profit:** `estimated_profit = net_revenue - sum(Expense.amount)`. Verified in `J26` (`₹1,000 - ₹300 = ₹700`).
- **Invoice Numbering & Receipts:** Auto-assigned `INV-{order_ref}` on `verify_payment` and returned by `GET /api/v1/requests/{id}/receipt` (`J20`).
- **CSV Export:** `GET /api/v1/admin/finance/export.csv` streams authenticated transaction records (`J27`).
- **Coupon Integrity:** Server-side discount calculation, usage-limit enforcement, expiry check, and single-coupon-per-order lock (`J13`–`J16`).
