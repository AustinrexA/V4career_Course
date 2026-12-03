# BrandName Student Onboarding Extension

## Added
- Admin Student Enquiries page with manual add/resend and IMAP sync action.
- IMAP importer for unread enquiry emails.
- Unique 48-hour, single-use registration invitation links.
- Email OTP verification (10-minute expiry, five attempts).
- Mandatory student profile and CV upload (PDF/DOC/DOCX, max 8 MB).
- CV bytes stored in Neon PostgreSQL (`student_profile.cv_data`).
- Course catalogue, cart, checkout, learning and course detail routes gated by profile completion.

## Required configuration
Configure SMTP and IMAP separately in Render environment variables. SMTP sends messages; IMAP reads the enquiry inbox. Use an app password where your provider requires it. Do not use your normal mailbox password if MFA is enabled.

`ENQUIRY_SENDER_FILTER` should be a stable sender address/domain from V4Career notifications. `ENQUIRY_SUBJECT_FILTER` should match a stable part of the enquiry notification subject. The parser currently expects plain-text labels such as Full Name, Email Address, Phone Number, and Interested In. If the actual V4Career email format differs, update `_extract_enquiry()` to match it before enabling scheduled imports.

## Automated inbox processing
The admin can click **Sync enquiry inbox now**. For unattended processing, schedule:
`python scripts/sync_enquiry_inbox.py`
every 5-10 minutes using a Render Cron Job or another scheduler. Do not run multiple concurrent importer instances.

## Deploy
1. Back up Neon before deployment.
2. Merge these files into the existing project; retain your existing `.env` locally and existing Render secrets.
3. Set SMTP, IMAP and PUBLIC_BASE_URL values in Render.
4. Deploy. SQLAlchemy `create_all()` creates new onboarding tables; startup migration adds `profile_completed` and `email_verified` columns to existing users.
5. Verify admin access and test with a dedicated test mailbox and sample enquiry notification before enabling production inbox polling.

## Important operational limitation
The actual V4Career notification email was not supplied. The importer uses a configurable sender/subject filter and conservative plain-text field parser. It will ignore messages it cannot parse; it will not invent missing student data. Review the real notification email and adapt the parser before unattended production use.

## Security notes
- Keep all SMTP/IMAP credentials and Flask secret in Render environment variables.
- Use TLS and provider app passwords.
- CV download is admin-only.
- CV uploads are size-limited and extension-checked. For production, add malware scanning and validate file signatures before opening/downloading files.
