export const DOC_MODULES = [
  {
    id: 'getting-started',
    title: 'Module 1 — Getting Started',
    adminOnly: false,
    articles: [
      {
        id: 'intro-account',
        title: 'Introduction, Registration & Sign-In',
        summary: 'How Marginly works, creating an author account, email verification, and Google Sign-In.',
        sections: [
          {
            id: 'introduction',
            heading: 'Introduction to Marginly',
            body: 'Marginly is an academic manuscript editing, journal template formatting, statistical reporting review, and structured editorial feedback platform. All manuscript files are stored privately and served only through authenticated, short-lived signed links.',
          },
          {
            id: 'creating-account',
            heading: 'Creating an Account & Email Verification',
            body: 'Register at /register with your full name, email address, and an 8+ character password, then accept the Terms of Service and Privacy Policy. A verification link is sent to your inbox; email verification is required before submitting manuscript requests.',
          },
          {
            id: 'google-auth',
            heading: 'Signing In & Google Authentication',
            body: 'Sign in on /login with email and password or click Continue with Google. Your session token is attached automatically to API requests and cleared on logout or expiration (?expired=1).',
          },
          {
            id: 'customer-dashboard',
            heading: 'Understanding the Customer Dashboard',
            body: 'Your Author Dashboard (/dashboard) lists all submitted orders, current status badges, action-required alerts, and direct links to each request tracker. Active requests refresh automatically on tab focus and every 20 seconds.',
          },
        ],
      },
    ],
  },
  {
    id: 'editorial-services',
    title: 'Module 2 — Editorial Services',
    adminOnly: false,
    articles: [
      {
        id: 'service-catalog-pricing',
        title: 'Service Categories, Pricing & Academic Integrity',
        summary: 'Research articles, journal papers, theses, research projects, and integrity commitments.',
        sections: [
          {
            id: 'service-types',
            heading: 'Available Service Categories',
            body: 'Marginly supports four service tracks: Research Article (article), Journal Paper (journal_paper), Thesis & Dissertation (thesis), and Research Project (project).',
          },
          {
            id: 'fixed-vs-quote',
            heading: 'Fixed Pricing vs. Custom Quotations',
            body: 'Research Articles and Journal Papers use transparent fixed pricing configured on the backend (/api/v1/pricing). Theses and Research Projects receive an upfront custom quotation from an administrator after scope review.',
          },
          {
            id: 'integrity',
            heading: 'Academic Integrity Requirements',
            body: 'Every submission requires explicit confirmation that the manuscript is original author work. Marginly provides editorial language, structure, formatting, and statistical reporting checks—never ghostwriting or fabricated research.',
          },
        ],
      },
    ],
  },
  {
    id: 'manuscript-submission',
    title: 'Module 3 — Manuscript Submission',
    adminOnly: false,
    articles: [
      {
        id: 'submitting-manuscript',
        title: 'Submitting & Tracking a Manuscript',
        summary: 'Completing submission forms, uploading drafts, and tracking editorial progress.',
        sections: [
          {
            id: 'submission-form',
            heading: 'Selecting a Service & Completing Forms',
            body: 'Open /new-request (or use Guided Onboarding at /onboarding), select your service type, enter the manuscript title, target journal or citation style, word count, and editorial requirements.',
          },
          {
            id: 'uploading-drafts',
            heading: 'Uploading Supported Documents',
            body: 'Attach your manuscript and optional guidelines (.pdf, .docx, .xlsx, .csv, .png, .jpg/.jpeg, max 20 MB per file). Files are validated for MIME type, file signature, page count (<= 1,000 pages), and absence of encryption or active PDF scripts.',
          },
          {
            id: 'tracking-progress',
            heading: 'Reviewing & Tracking Submission Progress',
            body: 'After submission, open your order from /dashboard to view its live status, deadline, editorial messages, and uploaded files.',
          },
        ],
      },
    ],
  },
  {
    id: 'editorial-workflow',
    title: 'Module 4 — Editorial Workflow',
    adminOnly: false,
    articles: [
      {
        id: 'request-statuses',
        title: 'Manuscript RequestStatus Lifecycle & Workflow',
        summary: 'Exact backend RequestStatus values, review, quotations, previews, and revisions.',
        sections: [
          {
            id: 'status-enum',
            heading: 'Backend RequestStatus Enumeration',
            body: 'Every order follows the validated backend RequestStatus state machine: submitted (initial intake), approved (accepted for fixed-price processing), rejected (declined with reason), quoted (custom price issued), in_progress (active editorial work), ready (deliverables uploaded & watermarked preview available), payment_submitted (UTR claim under admin review), paid (payment verified & deliverables unlocked), delivered (completed delivery), revision_requested (author requested adjustments), completed (finalized), cancelled (cancelled before payment), refund_pending, and refunded.',
          },
          {
            id: 'review-quote-processing',
            heading: 'Admin Review, Quotation & Editorial Processing',
            body: 'Administrators review submitted manuscripts, approve fixed-price orders or issue a custom quotation (quoted), and move accepted work to in_progress during editing.',
          },
          {
            id: 'preview-and-messaging',
            heading: 'Preview Generation & Editorial Messaging',
            body: 'Once editing finishes, the backend generates a watermarked first-page PDF preview and transitions the order to ready. You can exchange double-blind messages with the editorial team on the request detail page.',
          },
          {
            id: 'revisions',
            heading: 'Revision Requests',
            body: 'After delivery, you can submit a revision request from the request detail page, transitioning the order to revision_requested for follow-up deliverables.',
          },
        ],
      },
    ],
  },
  {
    id: 'payments',
    title: 'Module 5 — Payments',
    adminOnly: false,
    articles: [
      {
        id: 'upi-utr-verification',
        title: 'UPI Payments, UTR Claims & Verification',
        summary: 'Paying editorial fees via UPI, submitting a 12-digit UTR, coupons, and receipts.',
        sections: [
          {
            id: 'viewing-fees',
            heading: 'Viewing Editorial Fees & UPI Instructions',
            body: 'When an order reaches ready status, the Payment panel shows the payable INR amount, Marginly UPI ID, and QR code. Apply any eligible coupon code before submitting payment.',
          },
          {
            id: 'utr-claim',
            heading: 'Submitting a 12-Digit UTR (Claim Only)',
            body: 'Pay the exact amount via UPI and enter the 12-digit numeric UTR reference (with optional screenshot) in the Payment form. Submitting a UTR records a payment claim (payment_submitted) and does NOT automatically confirm payment or unlock deliverables.',
          },
          {
            id: 'verification-rejection',
            heading: 'Verification, Rejection & Receipts',
            body: 'An administrator reconciles the UTR against actual received bank transactions. Verified payments transition the order to paid and generate an invoice receipt (/api/v1/requests/{id}/receipt). Rejected claims return to ready with a reason so you can submit a corrected UTR.',
          },
          {
            id: 'coupons-referrals',
            heading: 'Coupons & Referral Rewards',
            body: 'Valid coupon codes are validated server-side against minimum order value, expiry, and usage limits. Referral rewards are granted only after verified paid purchases.',
          },
        ],
      },
    ],
  },
  {
    id: 'deliverables',
    title: 'Module 6 — Deliverables',
    adminOnly: false,
    articles: [
      {
        id: 'previews-and-downloads',
        title: 'Previews, Signed Downloads & Revisions',
        summary: 'Inspecting watermarked previews and downloading paid PDF and DOCX files.',
        sections: [
          {
            id: 'watermarked-preview',
            heading: 'Viewing Watermarked Previews',
            body: 'Before payment, you can view the server-generated, watermarked first-page PDF preview (/api/v1/requests/{id}/preview). Original metadata and hidden attachments are stripped.',
          },
          {
            id: 'signed-downloads',
            heading: 'Unlocking & Downloading PDF and DOCX Files',
            body: 'Once payment is verified (paid or delivered), /api/v1/requests/{id}/deliverables issues 5-minute HMAC-signed download URLs for your PDF and DOCX deliverables.',
          },
          {
            id: 'expired-links',
            heading: 'Expired Download Links & Troubleshooting',
            body: 'Signed download links expire after 5 minutes for confidentiality. If a link expires, refresh the request detail page to generate a fresh 5-minute link. Never share signed URLs publicly.',
          },
        ],
      },
    ],
  },
  {
    id: 'academic-tools',
    title: 'Module 7 — Academic Tools',
    adminOnly: false,
    articles: [
      {
        id: 'tools-reference',
        title: 'Pre-Submission Academic Intelligence Tools',
        summary: 'Purpose, usage, and limitations of all 11 deterministic tools on /tools.',
        sections: [
          {
            id: 'structure-readability',
            heading: 'Word Count, Abstract, Section & Readability Tools',
            body: 'Word Count (/tools/word-count) counts words, characters, and reading estimates. Abstract Checker (/tools/abstract-check) checks structured abstract elements. Section Analysis (/tools/section-analysis) detects IMRaD headings. Readability Analysis (/tools/readability) computes Flesch-style complexity metrics.',
          },
          {
            id: 'references-doi',
            heading: 'Duplicate References, Citation Consistency & DOI Verification',
            body: 'Duplicate Reference Detection (/tools/duplicate-references) flags repeated bibliography entries. Citation Consistency (/tools/citation-consistency) cross-checks in-text citations against the reference list. DOI Verification (/tools/verify-dois) validates DOI syntax and availability.',
          },
          {
            id: 'checklists-readiness',
            heading: 'Journal Checklist, Statistical Check, Readiness Report & Health Check',
            body: 'Journal Checklist (/tools/journal-checklist) lists style-specific formatting items. Statistical Reporting Checks (/tools/statistical-check) flag missing sample sizes, p-values, or effect sizes. Readiness Report (/tools/readiness-report) and Manuscript Health Check (/tools/health-check) aggregate deterministic checks. Limitation: these tools do not replace peer review or guarantee acceptance.',
          },
        ],
      },
    ],
  },
  {
    id: 'troubleshooting',
    title: 'Module 8 — Troubleshooting',
    adminOnly: false,
    articles: [
      {
        id: 'common-issues',
        title: 'Connectivity, Auth, Upload & Download Troubleshooting',
        summary: 'Safe steps to resolve timeouts, login errors, upload rejections, and status sync issues.',
        sections: [
          {
            id: 'server-timeouts',
            heading: 'Unable to Reach Server, Timeouts & Slow Loading',
            body: 'If the backend is waking up from inactivity, wait a few seconds and click Retry. Auth requests allow 30s and file uploads allow 120s. If errors persist, check your internet connection and note any reference ID in the alert.',
          },
          {
            id: 'auth-issues',
            heading: 'Failed Login & Expired Sessions',
            body: 'Use the password visibility toggle to verify your password or reset it at /forgot-password. If redirected with ?expired=1, sign in again to obtain a fresh session token.',
          },
          {
            id: 'upload-download-issues',
            heading: 'Upload Failures, Unsupported Formats & Download Failures',
            body: 'Ensure files are <= 20 MB, unencrypted, and match allowed extensions (.pdf, .docx, .xlsx, .csv, .png, .jpg/.jpeg). For failed downloads, refresh the request page to mint a new 5-minute signed URL.',
          },
          {
            id: 'status-sync',
            heading: 'Manuscript Status Not Updating',
            body: 'Active orders poll every 20 seconds and refresh on tab focus. Click Refresh or reload the request detail page to fetch the latest database state.',
          },
        ],
      },
    ],
  },
  {
    id: 'account-privacy',
    title: 'Module 9 — Account and Privacy',
    adminOnly: false,
    articles: [
      {
        id: 'privacy-security',
        title: 'Account Preferences, Confidentiality & Legal Policies',
        summary: 'Managing preferences, password recovery, deletion requests, and privacy protections.',
        sections: [
          {
            id: 'preferences-recovery',
            heading: 'Account Preferences & Password Recovery',
            body: 'Update marketing communication consent via /api/v1/auth/preferences and recover forgotten passwords at /forgot-password.',
          },
          {
            id: 'confidentiality-policies',
            heading: 'Session Security, Confidentiality & Deletion',
            body: 'Manuscripts are stored privately (never public URLs) and downloaded only via short-lived signed tokens. Review /privacy, /terms, /refund, and /academic-integrity for full policy details, or request account deletion from your account settings.',
          },
        ],
      },
    ],
  },
  {
    id: 'admin-operations',
    title: 'Module 10 — Administrator Operations',
    adminOnly: true,
    articles: [
      {
        id: 'admin-guide',
        title: 'Editorial Queue, Deliverables, Payments & Support',
        summary: 'Restricted operational guide for authenticated Marginly administrators.',
        sections: [
          {
            id: 'queue-quotations',
            heading: 'Managing Requests, Approvals, Quotations & Statuses',
            body: 'Use Admin Operations (/admin) to filter incoming requests, approve fixed-price orders, reject ineligible submissions with a reason, set custom quotations, and transition orders to in_progress.',
          },
          {
            id: 'deliverables-previews',
            heading: 'Uploading Final Deliverables & Previews',
            body: 'Open Upload Final Deliverables on an in_progress or ready request, attach both the final PDF and DOCX (<= 20 MB each), and monitor upload progress. The backend validates both files, stores them privately, generates the watermarked page-1 preview, and transitions the request to ready.',
          },
          {
            id: 'reconciliation-refunds',
            heading: 'Payment Reconciliation & Refund Management',
            body: 'Verify submitted UTR claims in the Payments tab only after confirming receipt in bank records. Verifying unlocks deliverables and generates an invoice number; rejecting returns the order to ready. Refunds are processed via /api/v1/admin/requests/{id}/refund.',
          },
          {
            id: 'tickets-finance-settings',
            heading: 'Support Tickets, Finance, Analytics & Settings',
            body: 'Reply to customer support tickets on /help (Administrator Support Queue) or /admin, monitor revenue/expenses/CSV exports, and configure UPI ID, QR code, and quote expiry days in Admin Settings.',
          },
        ],
      },
    ],
  },
];
