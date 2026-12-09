export const HELP_CATEGORIES = [
  { id: 'all', label: 'All Topics' },
  { id: 'account', label: 'Account and authentication' },
  { id: 'submission', label: 'Manuscript submission' },
  { id: 'services', label: 'Editorial services' },
  { id: 'files', label: 'Upload and download issues' },
  { id: 'payments', label: 'Payments and UTR verification' },
  { id: 'refunds', label: 'Refunds and cancellations' },
  { id: 'tools', label: 'Academic tools' },
  { id: 'technical', label: 'Technical issues' },
];

export const HELP_FAQS = [
  {
    id: 'create-account',
    category: 'account',
    question: 'How do I create an account?',
    answer:
      'Go to /register (or click Get Started in the navigation bar), enter your full name, academic or professional email, and a password of at least 8 characters, then accept the Terms of Service and Privacy Policy. You can also sign up using Continue with Google. After registration, check your inbox and verify your email address before submitting manuscripts.',
  },
  {
    id: 'submit-manuscript',
    category: 'submission',
    question: 'How do I submit a manuscript?',
    answer:
      'Once signed in with a verified email, click Submit Research (or New Submission), choose your service category (Research Article, Journal Paper, Thesis & Dissertation, or Research Project), fill in the manuscript metadata and editorial instructions, confirm the original work declaration, and upload your draft PDF or DOCX file.',
  },
  {
    id: 'track-manuscript',
    category: 'submission',
    question: 'How do I track a manuscript?',
    answer:
      'Open My Submissions (/dashboard) to see all your orders and their current status badges. Click any request to view its full timeline, editorial comments, preview availability, payment details, and deliverables. Active orders automatically refresh when you return to the tab or every 20 seconds.',
  },
  {
    id: 'upload-supporting-docs',
    category: 'files',
    question: 'How do I upload supporting documents?',
    answer:
      'During submission or from your request detail page, use the file uploader to attach supported documents (.pdf, .docx, .xlsx, .csv, .png, .jpg/.jpeg up to 20 MB per file). Files are stored privately on the server and are never exposed via public URLs.',
  },
  {
    id: 'upload-fail',
    category: 'files',
    question: 'Why might an upload fail?',
    answer:
      'Uploads are rejected if the file is empty, exceeds 20 MB, has a mismatched extension or unsupported MIME type, is a password-protected/encrypted PDF, contains embedded JavaScript/launch actions, or exceeds the 1,000-page / 100 MB decompressed archive safety limits. Temporary network interruptions can also interrupt uploads—check the error message and retry.',
  },
  {
    id: 'watermarked-preview',
    category: 'files',
    question: 'How do I view a watermarked preview?',
    answer:
      'When your manuscript transitions to Ready (ready), open the request detail page and click the preview link. Marginly serves a server-generated, watermarked first-page PDF preview with sensitive metadata stripped so you can inspect formatting before paying.',
  },
  {
    id: 'upi-payment',
    category: 'payments',
    question: 'How do I make a UPI payment?',
    answer:
      'When your request reaches Ready status, the Payment section displays the exact payable INR amount, the Marginly UPI ID, and the payment QR code. Scan the QR code or pay the exact amount using any UPI app, and note the 12-digit numeric UTR reference.',
  },
  {
    id: 'submit-utr',
    category: 'payments',
    question: 'How do I submit a UTR?',
    answer:
      'On the request detail page under Payment, enter your 12-digit numeric UTR transaction reference, confirm the amount paid, optionally attach a payment screenshot, and click Submit Payment Verification. Submitting a UTR records a payment claim and transitions the order to payment_submitted.',
  },
  {
    id: 'payment-verification',
    category: 'payments',
    question: 'How does payment verification work?',
    answer:
      'Submitting a UTR does not automatically confirm payment or unlock files. An administrator reconciles the submitted UTR and amount against actual received bank transactions. Once verified, your order moves to paid and full deliverables unlock; if rejected, you receive the rejection reason and can resubmit a valid UTR.',
  },
  {
    id: 'download-deliverables',
    category: 'files',
    question: 'How do I download final deliverables?',
    answer:
      'After an administrator verifies your payment (paid or delivered status), the Deliverables section on your request detail page provides temporary 5-minute cryptographically signed download links for your final PDF and DOCX files. If a link expires, refresh the page to generate a new 5-minute link.',
  },
  {
    id: 'request-revisions',
    category: 'services',
    question: 'How do I request revisions?',
    answer:
      'After payment/delivery, open your request detail page and submit a revision request describing the specific editorial adjustments needed, or message the editorial team in the request comment thread. The order moves to revision_requested for review.',
  },
  {
    id: 'refunds-cancellations',
    category: 'refunds',
    question: 'How do cancellations and refunds work?',
    answer:
      'You can cancel an eligible request prior to payment from the request detail page. For paid orders, refund requests are reviewed by an administrator and tracked through refund_pending and refunded states according to the Refund Policy (/refund).',
  },
  {
    id: 'academic-tools-help',
    category: 'tools',
    question: 'How do the free Academic Tools work?',
    answer:
      'Marginly provides deterministic pre-submission tools at /tools including Word Count, Abstract Checker, Section Analysis, Duplicate Reference Detection, Citation Consistency, DOI Verification, Readability Analysis, Journal Checklist, Statistical Reporting Checks, Readiness Report, and Manuscript Health Check. These tools assist preparation and do not guarantee journal acceptance.',
  },
  {
    id: 'login-problems',
    category: 'account',
    question: 'How do I resolve login problems?',
    answer:
      'Verify your email and password, use the password visibility eye icon to check for typos, or click Forgot password? on /login to receive a reset link. If your session expired (?expired=1), sign in again. If you use Google Sign-In, ensure browser pop-ups are allowed for Marginly.',
  },
  {
    id: 'timeout-errors',
    category: 'technical',
    question: 'How should I handle or report timeout errors?',
    answer:
      'If the backend is waking up from inactivity or temporarily slow, wait a few seconds and click Retry on the alert banner. If timeouts persist, note the reference ID shown in the error message (if present) and submit a support ticket below with the page URL and time of occurrence.',
  },
  {
    id: 'contact-editorial-team',
    category: 'services',
    question: 'How do I contact the editorial team?',
    answer:
      'For order-specific questions, use the discussion thread inside your manuscript request detail page. For general or account support, submit a Support Ticket on this page or use the Contact page (/contact).',
  },
];

export const TICKET_CATEGORIES = [
  'Account & Authentication',
  'Manuscript Submission',
  'Payments & UTR Verification',
  'Upload / Download Issue',
  'Editorial Service / Revision',
  'Technical Issue',
];
