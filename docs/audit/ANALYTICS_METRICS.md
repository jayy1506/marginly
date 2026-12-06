# Analytics & Business Intelligence Metrics

## Endpoint: `GET /api/v1/admin/bi/metrics`
All metrics are computed from real database rows (`users`, `leads`, `requests`, `payments`, `analytics_events`, `referral_rewards`). Unavailable metrics are explicitly returned as `"unavailable"` rather than fabricated.

| Metric | Source / Formula |
| :--- | :--- |
| `unique_visitors` | `COUNT(analytics_events WHERE event_name = 'page_view')` |
| `free_assessment_usage` | `COUNT(analytics_events WHERE event_name = 'free_assessment')` |
| `new_registrations` | `COUNT(users)` |
| `new_leads` / `qualified_leads` | `COUNT(leads)` / `COUNT(leads WHERE stage IN ('interested','quotation_sent','converted'))` |
| `gross_revenue_inr` | `SUM(payments.amount WHERE status = 'verified')` |
| `net_revenue_inr` | `gross_revenue_inr - SUM(requests.refund_amount WHERE status = 'refunded')` |
| `average_order_value_inr` | `gross_revenue_inr / COUNT(verified payments)` |
| `customer_lifetime_value_inr` | `net_revenue_inr / COUNT(DISTINCT paid users)` |
| `repeat_purchase_rate_pct` | `(repeat paid users / total paid users) * 100` |
| `customer_acquisition_cost` | `"unavailable"` (requires external ad-spend integration) |
| `editorial_turnaround_hours` | `"unavailable"` (requires stage-transition timestamp aggregation) |
