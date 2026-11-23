# ScholarDesk Platform Roadmap (GSD)

## Phase 1: Core Minimum Viable Platform (Completed ✓)
- [x] Full-stack architecture scaffolding (FastAPI + React Vite).
- [x] Role-based authentication (JWT, Bcrypt, admin seeding).
- [x] Manuscript submission tracks: Article (fixed ₹1,000), Thesis, Project (custom quote).
- [x] Academic integrity confirmation safeguard.
- [x] Author dashboard with visual status tracker stepper.
- [x] Anonymous editorial admin dashboard, quote setting & deliverable upload.
- [x] Razorpay order creation, client signature verification & webhook listener.
- [x] Double-blind anonymous comment messaging.

---

## Phase 2: Production Hardening & Cloud Integrations (Upcoming)
- [ ] AWS S3 / Cloudflare R2 direct pre-signed URL uploads for multi-gigabyte research datasets.
- [ ] SendGrid / AWS SES live SMTP production mailer integration.
- [ ] WhatsApp & SMS notifications via Twilio / Gupshup for urgent deadline alerts.
- [ ] Multi-currency conversion (USD, EUR, GBP) via Razorpay international currencies.
- [ ] Automated Plagiarism Check integration (Turnitin / Copyleaks API).
