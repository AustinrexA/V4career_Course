"""Run periodically (e.g. every 5-10 minutes) to import V4Career enquiry emails."""
from app import app, sync_imap_enquiries
with app.app_context():
    print(f"Imported {sync_imap_enquiries()} new enquiry email(s)")
