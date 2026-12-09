# Payment Test Report

- Verified 12-digit UTR format, amount matching, duplicate active UTR blocking, and rejected UTR reusability (`test_duplicate_utr_blocked_and_rejected_utr_reusable`, `J18`–`J20`).
- Verified admin-only payment approval/rejection, double-verification prevention, invoice numbering (`INV-MRG-*`), refunds, expenses, net profit, and CSV export (`J25`–`J27`).
- Verified coupon percentage/fixed discounts, minimum order value, expiry, usage limits, and anti-stacking (`J13`–`J16`).
