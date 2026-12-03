import os
import json
import hmac
import hashlib
import base64
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
from functools import wraps
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort, jsonify, send_file
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import or_, inspect, text
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

load_dotenv()
ROOT = Path(__file__).resolve().parent
UPLOAD_FOLDER = ROOT / "static" / "uploads"
UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
PRIVATE_MEDIA_FOLDER = ROOT / "private_media"
PRIVATE_MEDIA_FOLDER.mkdir(parents=True, exist_ok=True)
INTRO_VIDEO_FILES = {
    "intro-1": "20261201045115536891_Recording_2025-03-28_110747.mp4",
    "intro-2": "20261202105309137463_Recording_2025-03-28_111349.mp4",
}
ALLOWED_IMAGES = {"png", "jpg", "jpeg", "webp"}
ALLOWED_VIDEOS = {"mp4", "webm", "mov", "m4v"}

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "development-only-change-me")
db_url = os.getenv("DATABASE_URL", "").strip()
if not db_url:
    raise RuntimeError("DATABASE_URL is missing. Add your Neon PostgreSQL connection string to .env.")
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql+psycopg2://", 1)
elif db_url.startswith("postgresql://"):
    db_url = db_url.replace("postgresql://", "postgresql+psycopg2://", 1)
app.config.update(
    SQLALCHEMY_DATABASE_URI=db_url,
    SQLALCHEMY_TRACK_MODIFICATIONS=False,
    MAX_CONTENT_LENGTH=600 * 1024 * 1024,
    UPLOAD_FOLDER=str(UPLOAD_FOLDER),
)
db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(180), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="student", server_default="student")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    profile_completed = db.Column(db.Boolean, nullable=False, default=False, server_default="false")
    email_verified = db.Column(db.Boolean, nullable=False, default=False, server_default="false")

class Course(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(220), nullable=False, index=True)
    subtitle = db.Column(db.String(300), default="")
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(100), nullable=False, index=True)
    subcategory = db.Column(db.String(100), default="")
    level = db.Column(db.String(30), default="Beginner")
    language = db.Column(db.String(50), default="English")
    price = db.Column(db.Numeric(10,2), default=0)
    discount_price = db.Column(db.Numeric(10,2), nullable=True)
    # JSON mapping of duration in months to INR price, e.g. {"1":999,"2":1799,"3":2499,"6":4499}
    duration_prices = db.Column(db.Text, nullable=False, default="{}")
    thumbnail = db.Column(db.String(500), default="")
    promo_video = db.Column(db.String(500), default="")
    instructor_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    instructor_bio = db.Column(db.Text, default="")
    requirements = db.Column(db.Text, default="")
    target_audience = db.Column(db.Text, default="")
    learning_outcomes = db.Column(db.Text, default="[]")
    status = db.Column(db.String(20), default="draft", index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    instructor = db.relationship("User", backref="courses")
    sections = db.relationship("CourseSection", backref="course", cascade="all, delete-orphan", order_by="CourseSection.position")
    enrollments = db.relationship("Enrollment", backref="course", cascade="all, delete-orphan")
    reviews = db.relationship("CourseReview", backref="course", cascade="all, delete-orphan")

    @property
    def lessons_count(self):
        return sum(len(section.lessons) for section in self.sections)

    @property
    def duration_minutes(self):
        return sum(lesson.duration_minutes or 0 for section in self.sections for lesson in section.lessons)

    @property
    def rating(self):
        ratings = [r.rating for r in self.reviews]
        return round(sum(ratings) / len(ratings), 1) if ratings else 4.7

    @property
    def current_price(self):
        return self.discount_price if self.discount_price is not None else self.price

    @property
    def duration_price_map(self):
        try:
            raw = json.loads(self.duration_prices or "{}")
            return {str(k): Decimal(str(v)) for k, v in raw.items()
                    if str(k) in {"1", "2", "3", "6"} and v is not None and Decimal(str(v)) >= 0}
        except (ValueError, TypeError, json.JSONDecodeError):
            return {}

    def price_for_duration(self, months):
        prices = self.duration_price_map
        return prices.get(str(months), self.current_price or Decimal("0"))

    @property
    def student_count(self):
        return len(self.enrollments)

    @property
    def outcomes(self):
        try:
            return json.loads(self.learning_outcomes or "[]")
        except (TypeError, ValueError):
            return []

class CourseSection(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey("course.id"), nullable=False)
    title = db.Column(db.String(220), nullable=False)
    position = db.Column(db.Integer, default=0)
    lessons = db.relationship("CourseLesson", backref="section", cascade="all, delete-orphan", order_by="CourseLesson.position")

class CourseLesson(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    section_id = db.Column(db.Integer, db.ForeignKey("course_section.id"), nullable=False)
    title = db.Column(db.String(220), nullable=False)
    lesson_type = db.Column(db.String(20), default="video")
    content = db.Column(db.Text, default="")
    video_url = db.Column(db.String(500), default="")
    resource_url = db.Column(db.String(500), default="")
    duration_minutes = db.Column(db.Integer, default=0)
    is_preview = db.Column(db.Boolean, default=False)
    position = db.Column(db.Integer, default=0)
    progress_rows = db.relationship("LessonProgress", backref="lesson", cascade="all, delete-orphan")

class Enrollment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey("course.id"), nullable=False)
    enrolled_at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = (db.UniqueConstraint("user_id", "course_id", name="uq_enrollment_user_course"),)
    student = db.relationship("User", backref="enrollments")

class PurchaseOrder(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    razorpay_order_id = db.Column(db.String(100), unique=True, nullable=True, index=True)
    razorpay_payment_id = db.Column(db.String(100), unique=True, nullable=True)
    amount_paise = db.Column(db.Integer, nullable=False)
    currency = db.Column(db.String(8), default="INR", nullable=False)
    status = db.Column(db.String(20), default="created", nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    paid_at = db.Column(db.DateTime, nullable=True)
    items = db.relationship("PurchaseOrderItem", backref="order", cascade="all, delete-orphan")

class PurchaseOrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("purchase_order.id"), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey("course.id"), nullable=False)
    course_title = db.Column(db.String(220), nullable=False)
    unit_price = db.Column(db.Numeric(10, 2), nullable=False)
    duration_months = db.Column(db.Integer, nullable=False, default=1, server_default="1")

class UserActivity(db.Model):
    __tablename__ = "user_activity"
    id = db.Column(db.BigInteger, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    event_type = db.Column(db.String(50), nullable=False, index=True)
    entity_type = db.Column(db.String(40), nullable=True)
    entity_id = db.Column(db.String(80), nullable=True)
    description = db.Column(db.String(500), nullable=False)
    details = db.Column(db.Text, nullable=False, default="{}")
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, index=True)
    user = db.relationship("User", backref=db.backref("activity_events", lazy="dynamic"))


class VideoViewLimit(db.Model):
    __tablename__ = "video_view_limit"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    video_key = db.Column(db.String(100), nullable=False)
    video_title = db.Column(db.String(220), nullable=False)
    play_count = db.Column(db.Integer, nullable=False, default=0)
    last_played_at = db.Column(db.DateTime, nullable=True)
    user = db.relationship("User")
    __table_args__ = (db.UniqueConstraint("user_id", "video_key", name="uq_video_view_user_video"),)


class LessonProgress(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    lesson_id = db.Column(db.Integer, db.ForeignKey("course_lesson.id"), nullable=False)
    completed_at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = (db.UniqueConstraint("user_id", "lesson_id", name="uq_progress_user_lesson"),)

class CourseReview(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey("course.id"), nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    review = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    student = db.relationship("User")


# --- Student onboarding module ---
import secrets, string, smtplib, imaplib, email as email_lib, re, time
from email.message import EmailMessage
from email.header import decode_header, make_header
from datetime import timedelta
from sqlalchemy import LargeBinary

# Added with db.create_all(); legacy user columns are added by migrate_onboarding_schema().
class StudentEnquiry(db.Model):
    __tablename__ = "student_enquiry"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(160), nullable=False)
    email = db.Column(db.String(180), nullable=False, index=True)
    phone = db.Column(db.String(40), default="")
    interested_course = db.Column(db.String(220), default="")
    source_email_uid = db.Column(db.String(180), unique=True, nullable=True)
    status = db.Column(db.String(30), default="new", nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class StudentInvitation(db.Model):
    __tablename__ = "student_invitation"
    id = db.Column(db.Integer, primary_key=True)
    enquiry_id = db.Column(db.Integer, db.ForeignKey("student_enquiry.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    token_hash = db.Column(db.String(64), unique=True, nullable=False, index=True)
    expires_at = db.Column(db.DateTime, nullable=False)
    used_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    enquiry = db.relationship("StudentEnquiry")
    user = db.relationship("User")

class StudentProfile(db.Model):
    __tablename__ = "student_profile"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), unique=True, nullable=False)
    enquiry_source = db.Column(db.String(60), nullable=False)
    qualification = db.Column(db.String(80), nullable=False)
    experience = db.Column(db.String(40), nullable=False)
    cv_filename = db.Column(db.String(255), nullable=False)
    cv_content_type = db.Column(db.String(120), nullable=False)
    cv_data = db.Column(db.LargeBinary, nullable=False)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)
    user = db.relationship("User")

class StudentOtp(db.Model):
    __tablename__ = "student_otp"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    otp_hash = db.Column(db.String(64), nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)
    attempts = db.Column(db.Integer, default=0)
    consumed_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

def send_company_email(to_email, subject, body):
    host = os.getenv("SMTP_HOST", "").strip()
    port = int(os.getenv("SMTP_PORT", "587"))
    username = os.getenv("SMTP_USERNAME", "").strip()
    password = os.getenv("SMTP_PASSWORD", "")
    sender = os.getenv("SMTP_FROM", username).strip()
    if not all([host, username, password, sender]):
        raise RuntimeError("SMTP is not configured. Set SMTP_HOST, SMTP_USERNAME, SMTP_PASSWORD and SMTP_FROM.")
    msg = EmailMessage()
    msg["Subject"], msg["From"], msg["To"] = subject, sender, to_email
    msg.set_content(body)
    with smtplib.SMTP(host, port, timeout=25) as server:
        server.ehlo()
        if os.getenv("SMTP_STARTTLS", "true").lower() == "true":
            server.starttls()
            server.ehlo()
        server.login(username, password)
        server.send_message(msg)

def make_token():
    raw = secrets.token_urlsafe(40)
    return raw, hashlib.sha256(raw.encode()).hexdigest()

def migrate_onboarding_schema():
    inspector = inspect(db.engine)
    if "user" in inspector.get_table_names():
        cols = {c["name"] for c in inspector.get_columns("user")}
        if "profile_completed" not in cols:
            db.session.execute(text('ALTER TABLE "user" ADD COLUMN profile_completed BOOLEAN NOT NULL DEFAULT FALSE'))
        if "email_verified" not in cols:
            db.session.execute(text('ALTER TABLE "user" ADD COLUMN email_verified BOOLEAN NOT NULL DEFAULT FALSE'))

        # Reconcile every student account against an actual completed profile.
        # A student is complete only when a StudentProfile row (including CV data) exists.
        # This also repairs accounts incorrectly marked complete by an earlier migration.
        if "student_profile" in inspect(db.engine).get_table_names():
            db.session.execute(text("""
                UPDATE "user" AS u
                SET profile_completed = EXISTS (
                    SELECT 1 FROM student_profile AS sp WHERE sp.user_id = u.id
                )
                WHERE u.role = 'student'
            """))
        db.session.commit()

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not current_user():
            return redirect(url_for("login", next=request.path))
        return fn(*args, **kwargs)
    return wrapper

def roles_required(*roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = current_user()
            if not user:
                return redirect(url_for("login", next=request.path))
            if user.role not in roles:
                abort(403)
            return fn(*args, **kwargs)
        return wrapper
    return decorator


def profile_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = current_user()
        if not user:
            return redirect(url_for("login", next=request.path))
        if user.role == "student" and not getattr(user, "profile_completed", False):
            return redirect(url_for("profile_incomplete"))
        return fn(*args, **kwargs)
    return wrapper

@app.route("/admin/user-activity")
@roles_required("admin")
def user_activity():
    event_filter = request.args.get("event", "").strip()
    student_filter = request.args.get("student", "").strip()
    query = UserActivity.query.join(User, User.id == UserActivity.user_id)
    if event_filter:
        query = query.filter(UserActivity.event_type == event_filter)
    if student_filter:
        query = query.filter(or_(User.name.ilike(f"%{student_filter}%"), User.email.ilike(f"%{student_filter}%")))
    events = query.order_by(UserActivity.created_at.desc()).limit(500).all()
    now_ist = datetime.utcnow() + timedelta(hours=5, minutes=30)
    today_start = (now_ist.replace(hour=0, minute=0, second=0, microsecond=0)
                   - timedelta(hours=5, minutes=30))
    active_today = db.session.query(UserActivity.user_id).filter(UserActivity.created_at >= today_start).distinct().count()
    total_events = UserActivity.query.count()
    video_plays = UserActivity.query.filter(UserActivity.event_type == "video_play").count()
    successful_payments = UserActivity.query.filter(UserActivity.event_type == "payment_verified").count()
    students = User.query.filter_by(role="student").order_by(User.name.asc()).all()
    return render_template("user_activity.html", events=events, event_filter=event_filter,
                           student_filter=student_filter, active_today=active_today,
                           total_events=total_events, video_plays=video_plays,
                           successful_payments=successful_payments, students=students,
                           video_limits=VideoViewLimit.query.order_by(VideoViewLimit.last_played_at.desc()).limit(300).all(),
                           timedelta=timedelta)


@app.route("/admin/student-enquiries", methods=["GET", "POST"])
@roles_required("admin")
def student_enquiries():
    # Legacy endpoint remains available for historical enquiry management,
    # but is no longer linked in the admin navigation.
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email_addr = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        course = request.form.get("interested_course", "").strip()
        if not name or not email_addr or "@" not in email_addr:
            flash("Enter a valid student name and email.", "error")
            return redirect(url_for("student_enquiries"))
        enquiry = StudentEnquiry(name=name, email=email_addr, phone=phone,
                                 interested_course=course, status="new")
        db.session.add(enquiry)
        db.session.commit()
        try:
            issue_invitation(enquiry)
            flash("Invitation sent to " + email_addr, "success")
        except Exception:
            app.logger.exception("Invitation email failed")
            flash("Enquiry saved, but invitation email failed. Check SMTP settings and resend.", "error")
        return redirect(url_for("student_enquiries"))
    rows = StudentEnquiry.query.order_by(StudentEnquiry.created_at.desc()).limit(300).all()
    return render_template("student_enquiries.html", enquiries=rows)

def issue_invitation(enquiry):
    user = User.query.filter_by(email=enquiry.email).first()
    if not user:
        user = User(name=enquiry.name, email=enquiry.email,
                    password_hash=generate_password_hash(secrets.token_urlsafe(32)),
                    role="student", profile_completed=False, email_verified=False)
        db.session.add(user)
        db.session.flush()
    if user.profile_completed:
        enquiry.status = "registered"
        db.session.commit()
        return
    raw, digest = make_token()
    invitation = StudentInvitation(enquiry_id=enquiry.id, user_id=user.id,
                                   token_hash=digest, expires_at=datetime.utcnow()+timedelta(hours=48))
    db.session.add(invitation)
    db.session.flush()
    link = os.getenv("PUBLIC_BASE_URL", request.url_root.rstrip("/")).rstrip("/") + url_for("student_invite", token=raw)
    send_company_email(enquiry.email, "Complete your BrandName student registration",
        f"Hello {enquiry.name},\n\nPlease complete your student registration using this secure link:\n{link}\n\nThis link expires in 48 hours. Sign in using the username and password provided by the administrator. You can then complete your profile and upload your CV.\n\nRegards,\nBrandName")
    enquiry.status = "invited"
    db.session.commit()

@app.post("/admin/student-enquiries/<int:enquiry_id>/resend")
@roles_required("admin")
def resend_student_invitation(enquiry_id):
    enquiry = db.session.get(StudentEnquiry, enquiry_id) or abort(404)
    try:
        issue_invitation(enquiry)
        flash("Invitation sent.", "success")
    except Exception:
        db.session.rollback()
        app.logger.exception("Invitation resend failed")
        flash("Could not send invitation. Check SMTP configuration.", "error")
    return redirect(url_for("student_enquiries"))

@app.route("/student/invite/<token>", methods=["GET", "POST"])
def student_invite(token):
    # Legacy invitation links no longer perform email OTP verification.
    # Students sign in with their issued username/password, then complete their profile.
    digest = hashlib.sha256(token.encode()).hexdigest()
    invite = StudentInvitation.query.filter_by(token_hash=digest, used_at=None).first()
    if not invite or invite.expires_at < datetime.utcnow():
        return render_template("error.html", code=400, message="This registration link is invalid or expired. Contact the administrator."), 400
    flash("Please sign in using the username and password provided to you to complete your profile.", "info")
    return redirect(url_for("login"))

@app.route("/student/profile/complete", methods=["GET", "POST"])
@login_required
def complete_student_profile():
    user = current_user()
    if user.role != "student":
        return redirect(url_for("courses"))
    if user.profile_completed:
        return redirect(url_for("student_onboarding_intro"))
    enquiry = StudentEnquiry.query.filter_by(email=user.email).order_by(StudentEnquiry.created_at.desc()).first()
    if request.method == "POST":
        source = request.form.get("enquiry_source", "").strip()
        qualification = request.form.get("qualification", "").strip()
        experience = request.form.get("experience", "").strip()
        cv = request.files.get("cv")
        allowed_sources = {"WhatsApp", "Website", "Call", "Walk-in", "Email", "Other"}
        allowed_qualifications = {"Undergraduate", "Graduate", "Post Graduate", "Diploma", "Other"}
        allowed_experience = {"Fresher", "1-3 Years", "3-5 Years", "5+ Years"}
        if source not in allowed_sources or qualification not in allowed_qualifications or experience not in allowed_experience:
            flash("Please select valid profile details.", "error")
        elif not cv or not cv.filename:
            flash("CV upload is mandatory.", "error")
        else:
            filename = secure_filename(cv.filename)
            ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
            if ext not in {"pdf", "doc", "docx"}:
                flash("Upload your CV as PDF, DOC or DOCX.", "error")
            else:
                data = cv.read()
                if not data or len(data) > 8 * 1024 * 1024:
                    flash("CV must be a non-empty file up to 8 MB.", "error")
                else:
                    profile = StudentProfile.query.filter_by(user_id=user.id).first()
                    if not profile:
                        profile = StudentProfile(user_id=user.id, enquiry_source=source, qualification=qualification,
                            experience=experience, cv_filename=filename,
                            cv_content_type=cv.mimetype or "application/octet-stream", cv_data=data)
                        db.session.add(profile)
                    else:
                        profile.enquiry_source, profile.qualification, profile.experience = source, qualification, experience
                        profile.cv_filename, profile.cv_content_type, profile.cv_data = filename, cv.mimetype or "application/octet-stream", data
                    user.profile_completed = True
                    if enquiry:
                        enquiry.status = "registered"
                    db.session.commit()
                    session["onboarding_intro_pending"] = True
                    flash("Your profile is complete. Please view the introduction before exploring courses.", "success")
                    return redirect(url_for("student_onboarding_intro"))
    return render_template("student_profile_complete.html", student=user, enquiry=enquiry)

@app.route("/student/profile-required")
def profile_incomplete():
    if not current_user():
        return redirect(url_for("login"))
    if current_user().role != "student" or current_user().profile_completed:
        return redirect(url_for("courses"))
    return redirect(url_for("complete_student_profile"))

@app.get("/admin/student-enquiries/<int:enquiry_id>/cv")
@roles_required("admin")
def download_student_cv(enquiry_id):
    from flask import Response
    enquiry = db.session.get(StudentEnquiry, enquiry_id) or abort(404)
    user = User.query.filter_by(email=enquiry.email).first()
    profile = StudentProfile.query.filter_by(user_id=user.id).first() if user else None
    if not profile:
        abort(404)
    response = Response(profile.cv_data, mimetype=profile.cv_content_type)
    response.headers["Content-Disposition"] = f'attachment; filename="{secure_filename(profile.cv_filename)}"'
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response

@app.post("/admin/student-enquiries/sync")
@roles_required("admin")
def sync_enquiry_inbox():
    # Admin-triggered IMAP sync. For unattended ingestion, schedule scripts/sync_enquiry_inbox.py.
    try:
        count = sync_imap_enquiries()
        flash(f"Inbox sync complete. Imported {count} new enquiry email(s).", "success")
    except Exception:
        app.logger.exception("IMAP enquiry sync failed")
        flash("Inbox sync failed. Check IMAP settings and email format.", "error")
    return redirect(url_for("student_enquiries"))

def _decode_part(part):
    payload = part.get_payload(decode=True)
    if payload is None:
        return ""
    charset = part.get_content_charset() or "utf-8"
    try: return payload.decode(charset, errors="replace")
    except LookupError: return payload.decode("utf-8", errors="replace")

def _extract_enquiry(message):
    body = ""
    if message.is_multipart():
        for part in message.walk():
            if part.get_content_type() == "text/plain" and "attachment" not in str(part.get("Content-Disposition", "")):
                body += "\n" + _decode_part(part)
    else:
        body = _decode_part(message)
    body = re.sub(r"\r", "", body)
    def field(*labels):
        for label in labels:
            match = re.search(rf"(?im)^\s*(?:{label})\s*[:\-]\s*(.+?)\s*$", body)
            if match: return match.group(1).strip()
        return ""
    name = field("Full Name", "Name", "Student Name")
    email_addr = field("Email Address", "Email", "E-mail")
    phone = field("Phone Number", "Phone", "Mobile")
    course = field("Interested In", "Interested Course", "Course")
    if not email_addr:
        found = re.search(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", body)
        email_addr = found.group(0) if found else ""
    if not name or not email_addr:
        return None
    return {"name": name[:160], "email": email_addr.lower()[:180], "phone": phone[:40], "course": course[:220]}

def sync_imap_enquiries():
    host = os.getenv("IMAP_HOST", "").strip()
    username = os.getenv("IMAP_USERNAME", "").strip()
    password = os.getenv("IMAP_PASSWORD", "")
    folder = os.getenv("IMAP_FOLDER", "INBOX")
    sender_filter = os.getenv("ENQUIRY_SENDER_FILTER", "").strip().lower()
    subject_filter = os.getenv("ENQUIRY_SUBJECT_FILTER", "").strip().lower()
    if not all([host, username, password]):
        raise RuntimeError("Set IMAP_HOST, IMAP_USERNAME and IMAP_PASSWORD.")
    mail = imaplib.IMAP4_SSL(host, int(os.getenv("IMAP_PORT", "993")))
    mail.login(username, password)
    mail.select(folder)
    typ, data = mail.search(None, "UNSEEN")
    imported = 0
    try:
        for uid in data[0].split():
            typ, fetched = mail.fetch(uid, "(RFC822)")
            if typ != "OK" or not fetched or not isinstance(fetched[0], tuple): continue
            msg = email_lib.message_from_bytes(fetched[0][1])
            sender = str(msg.get("From", "")).lower()
            subject = str(make_header(decode_header(msg.get("Subject", "")))).lower()
            if sender_filter and sender_filter not in sender: continue
            if subject_filter and subject_filter not in subject: continue
            parsed = _extract_enquiry(msg)
            if not parsed: continue
            uid_key = f"{folder}:{uid.decode()}"
            if StudentEnquiry.query.filter_by(source_email_uid=uid_key).first():
                mail.store(uid, "+FLAGS", "\\Seen"); continue
            enquiry = StudentEnquiry(name=parsed["name"], email=parsed["email"], phone=parsed["phone"],
                interested_course=parsed["course"], source_email_uid=uid_key, status="new")
            db.session.add(enquiry); db.session.commit()
            try:
                issue_invitation(enquiry)
            except Exception:
                db.session.rollback()
                app.logger.exception("Unable to send invitation for imported enquiry %s", uid_key)
                # Leave message unread so the operator can retry after SMTP is fixed.
                continue
            mail.store(uid, "+FLAGS", "\\Seen")
            imported += 1
    finally:
        try: mail.logout()
        except Exception: pass
    return imported


CATEGORIES = [
    "Web Development", "App Development", "Python Programming", "Java Programming",
    "Artificial Intelligence", "Machine Learning", "Data Science", "Cloud Computing",
    "Cybersecurity", "UI/UX Design", "Digital Marketing", "Business & Entrepreneurship",
    "Database Management", "Software Testing"
]
COURSE_SEEDS = [
("Complete Web Development Bootcamp","Build modern, responsive websites from the ground up.","Web Development","Beginner",0,"HTML, CSS, JavaScript, responsive design and hands-on projects.","photo-1498050108023-c5249f4df085"),
("Full-Stack Development with React and Node.js","Create production-style applications with a modern JavaScript stack.","Web Development","Intermediate",799,"Build APIs, React interfaces, authentication and deployment workflows.","photo-1516321318423-f06f85e504b3"),
("Python for Everybody: From Zero to Hero","Learn Python fundamentals through practical coding exercises.","Python Programming","Beginner",0,"Variables, loops, functions, files, APIs and small automation projects.","photo-1526379879527-8559ecfcaec0"),
("Python Automation for Everyday Work","Automate repetitive tasks with scripts and useful libraries.","Python Programming","Intermediate",599,"File handling, spreadsheets, web requests and scheduled automation.","photo-1515879218367-8466d910aaa4"),
("Java Programming Masterclass","Understand object-oriented programming and core Java concepts.","Java Programming","Beginner",699,"Java syntax, OOP, collections, exceptions and practical applications.","photo-1516321318423-f06f85e504b3"),
("Spring Boot REST API Development","Design maintainable REST APIs with Spring Boot.","Java Programming","Intermediate",899,"Build CRUD APIs, validation, persistence and secure endpoints.","photo-155594##"),
("React Frontend Developer Path","Create reusable user interfaces with React and modern tooling.","Web Development","Intermediate",749,"Components, hooks, routing, forms and API integration.","photo-1633356122544-f134324a6cee"),
("HTML & CSS: Responsive Web Design","Turn design ideas into accessible responsive web pages.","Web Development","Beginner",0,"Semantic HTML, CSS layouts, Flexbox, Grid and responsive patterns.","photo-1507238691740-187a5b1d37b8"),
("JavaScript: The Complete Guide","Master the language behind interactive web experiences.","Web Development","Beginner",649,"Modern JavaScript, DOM, async programming and browser APIs.","photo-1516321318423-f06f85e504b3"),
("Introduction to Artificial Intelligence","Explore AI concepts, use cases and responsible development.","Artificial Intelligence","Beginner",0,"AI foundations, search, machine learning concepts and responsible AI.","photo-1677442136019-21780ecad995"),
("Generative AI and Prompt Engineering","Use generative AI tools effectively for research and productivity.","Artificial Intelligence","Beginner",499,"Prompt patterns, workflows, evaluation and practical AI applications.","photo-1675557009875-436f4e3d5f4"),
("Machine Learning with Python","Train and evaluate machine learning models using Python.","Machine Learning","Intermediate",999,"Data preparation, regression, classification and model evaluation.","photo-1555949963-ff9fe0c870eb"),
("Data Science and Analytics Bootcamp","Turn raw data into insights using analysis and visualization.","Data Science","Beginner",899,"Python, data cleaning, exploratory analysis and visualization.","photo-1551288049-bebda4e38f71"),
("SQL and Database Design","Query relational databases and design reliable data models.","Database Management","Beginner",549,"SQL queries, joins, indexes, normalization and schema design.","photo-1544383835-bda2bc66a55d"),
("PostgreSQL and Neon in Practice","Build and deploy cloud-hosted PostgreSQL applications.","Database Management","Intermediate",599,"PostgreSQL, Neon branches, connection strings and application integration.","photo-1544383835-bda2bc66a55d"),
("AWS Cloud Practitioner Essentials","Understand cloud services and core AWS concepts.","Cloud Computing","Beginner",699,"Cloud fundamentals, compute, storage, networking and security.","photo-1451187580459-43490279c0fa"),
("Docker and Kubernetes Fundamentals","Package applications and understand container orchestration.","Cloud Computing","Intermediate",899,"Images, containers, Docker Compose and Kubernetes basics.","photo-1667372393119-3d4c48d07fc9"),
("Cybersecurity Foundations","Learn the principles used to protect systems and information.","Cybersecurity","Beginner",0,"Threats, access control, network security and safe practices.","photo-1550751827-4bd374c3f58b"),
("Ethical Hacking: Practical Foundations","Understand authorized security testing and common vulnerabilities.","Cybersecurity","Intermediate",999,"Reconnaissance, web security concepts and responsible testing labs.","photo-1510511459019-5dda7724fd87"),
("UI/UX Design with Figma","Design intuitive digital experiences from wireframes to prototypes.","UI/UX Design","Beginner",649,"Research, wireframes, components, prototyping and handoff.","photo-1586717791821-3f44a563fa4c"),
("Product Design: UX Research to Prototype","Use research and iteration to solve real user problems.","UI/UX Design","Intermediate",799,"Interviews, personas, journeys, usability testing and prototypes.","photo-1558655146-d09347e92766"),
("Digital Marketing Fundamentals","Plan campaigns and understand the digital marketing landscape.","Digital Marketing","Beginner",0,"SEO, content, social media, email and campaign measurement.","photo- digital"),
("SEO and Content Strategy","Improve discoverability with practical SEO workflows.","Digital Marketing","Intermediate",599,"Keyword research, on-page SEO, technical checks and content plans.","photo-1499951360447-b19be8fe80f5"),
("Business Analytics for Beginners","Use data and metrics to make better business decisions.","Business & Entrepreneurship","Beginner",549,"KPIs, spreadsheets, dashboards and decision frameworks.","photo-1460925895917-afdab827c52f"),
("Entrepreneurship: From Idea to Launch","Validate an idea and plan a practical early-stage business.","Business & Entrepreneurship","Beginner",699,"Customer discovery, value propositions, business models and launch plans.","photo-1521737711867-e3b97375f902"),
("Software Testing and QA Fundamentals","Learn to test software systematically and report defects.","Software Testing","Beginner",599,"Test cases, test plans, bug reports and testing techniques.","photo-1516321318423-f06f85e504b3"),
("API Testing with Postman","Validate APIs and create repeatable API test collections.","Software Testing","Intermediate",499,"Requests, assertions, environments and automated collections.","photo-1558494949-ef010cbdcc31"),
("Android App Development with Kotlin","Build Android applications using Kotlin and modern patterns.","App Development","Intermediate",899,"Kotlin, layouts, navigation, data and app architecture.","photo-1512941937669-90a1b58e7e9"),
("Flutter: Build Cross-Platform Apps","Create mobile experiences for Android and iOS from one codebase.","App Development","Beginner",799,"Dart, widgets, navigation, state and API integration.","photo-1512499617640-c74ae3a79d37"),
("Excel and Power BI for Business","Analyze information and build interactive business dashboards.","Data Science","Beginner",649,"Excel analysis, Power Query, data models and Power BI reports.","photo-1551288049-bebda4e38f71"),
]
# normalize deliberately generic photo IDs with safe fallbacks in case a seed URL was mistyped
COURSE_SEEDS = [tuple(list(row[:6])+[row[6] if row[6].startswith("photo-") and "##" not in row[6] and " " not in row[6] else "photo-1498050108023-c5249f4df085"]) for row in COURSE_SEEDS]

def record_activity(user_id, event_type, description, entity_type=None, entity_id=None, details=None):
    """Persist a student activity event without changing existing business records."""
    try:
        db.session.add(UserActivity(
            user_id=user_id, event_type=event_type, description=description,
            entity_type=entity_type, entity_id=str(entity_id) if entity_id is not None else None,
            details=json.dumps(details or {}, default=str)
        ))
        db.session.commit()
    except Exception:
        db.session.rollback()
        app.logger.exception("Could not record user activity: %s", event_type)


def protected_video_path(video_key):
    if video_key in INTRO_VIDEO_FILES:
        return PRIVATE_MEDIA_FOLDER / INTRO_VIDEO_FILES[video_key], f"V4Career {video_key.replace('-', ' ').title()}"
    if video_key.startswith("service-") and video_key[8:].isdigit():
        course = db.session.get(Course, int(video_key[8:]))
        if not course or not course.promo_video:
            return None, None
        stored = course.promo_video
        if stored.startswith("private:"):
            filename = Path(stored.split(":", 1)[1]).name
            return PRIVATE_MEDIA_FOLDER / filename, course.title + " preview"
        return None, None
    return None, None


def migrate_private_video_storage():
    """Move existing intro and uploaded service preview videos out of public static URLs."""
    for filename in INTRO_VIDEO_FILES.values():
        public_file = UPLOAD_FOLDER / filename
        private_file = PRIVATE_MEDIA_FOLDER / filename
        if public_file.exists():
            if not private_file.exists():
                private_file.write_bytes(public_file.read_bytes())
            public_file.unlink()
    for course in Course.query.filter(Course.promo_video.isnot(None)).all():
        value = course.promo_video or ""
        if value.startswith("uploads/"):
            filename = Path(value).name
            public_file = UPLOAD_FOLDER / filename
            private_file = PRIVATE_MEDIA_FOLDER / filename
            if public_file.exists():
                if not private_file.exists():
                    private_file.write_bytes(public_file.read_bytes())
                public_file.unlink()
            if private_file.exists():
                course.promo_video = "private:" + filename
    db.session.commit()


def save_private_video(file):
    if not file or not file.filename:
        return ""
    filename = secure_filename(file.filename)
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_VIDEOS:
        raise ValueError("Unsupported video type.")
    stamp = datetime.utcnow().strftime("%Y%m%d%H%M%S%f")
    safe_name = f"{stamp}_{filename}"
    file.save(PRIVATE_MEDIA_FOLDER / safe_name)
    return "private:" + safe_name


def current_user():
    uid = session.get("user_id")
    return db.session.get(User, uid) if uid else None

def save_upload(file, allowed):
    if not file or not file.filename:
        return ""
    filename = secure_filename(file.filename)
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in allowed:
        raise ValueError("Unsupported file type.")
    stamp = datetime.utcnow().strftime("%Y%m%d%H%M%S%f")
    safe_name = f"{stamp}_{filename}"
    file.save(UPLOAD_FOLDER / safe_name)
    return f"uploads/{safe_name}"

def parse_price(value, field_name):
    try:
        price = Decimal(value or "0")
        if price < 0:
            raise InvalidOperation
        return price
    except (InvalidOperation, ValueError):
        raise ValueError(f"Enter a valid {field_name}.")

def migrate_legacy_user_role():
    inspector = inspect(db.engine)
    if "user" in inspector.get_table_names():
        cols = {col["name"] for col in inspector.get_columns("user")}
        if "role" not in cols:
            db.session.execute(text('ALTER TABLE "user" ADD COLUMN role VARCHAR(20) NOT NULL DEFAULT \'student\''))
        if "created_at" not in cols:
            db.session.execute(text('ALTER TABLE "user" ADD COLUMN created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP'))
        db.session.commit()

def seed_courses():
    if Course.query.count() == 0:
        admin = User.query.filter_by(role="admin").first()
        instructor = admin or User.query.first()
        if not instructor:
            email = os.getenv("ADMIN_EMAIL", "admin@brandname.local").strip().lower()
            password = os.getenv("ADMIN_PASSWORD", "")
            if not password:
                password = "BrandNameAdmin!2026"
            instructor = User(name="BrandName Instructor", email=email,
                              password_hash=generate_password_hash(password), role="admin")
            db.session.add(instructor)
            db.session.commit()
        for idx, row in enumerate(COURSE_SEEDS):
            title, subtitle, category, level, price, desc, image_id = row
            c = Course(title=title, subtitle=subtitle, description=desc, category=category,
                       level=level, language="English", price=Decimal(price),
                       thumbnail=f"https://images.unsplash.com/{image_id}?auto=format&fit=crop&w=1000&q=85",
                       instructor_id=instructor.id, instructor_bio="BrandName instructors combine practical experience with clear, project-based teaching.",
                       requirements="A computer and a willingness to learn. No prior experience required unless noted.",
                       target_audience="Students, beginners and professionals who want practical skills.",
                       learning_outcomes=json.dumps([f"Understand the core concepts of {title.lower()}.",
                                                     "Apply the skills through guided practical exercises.",
                                                     "Build confidence with a portfolio-ready learning outcome."]),
                       status="published")
            db.session.add(c)
        db.session.commit()

@app.context_processor
def inject_globals():
    user = current_user()
    return {"current_user": user, "course_categories": CATEGORIES, "cart_count": len(session.get("cart", []))}

@app.route("/")
def home():
    # The course catalogue is the sole entry page for this project.
    # Keep the landing-page template available internally, but never show it on startup.
    return redirect(url_for("courses"))

@app.post("/video/play/<path:video_key>")
@login_required
@profile_required
def video_play(video_key):
    user = current_user()
    path, title = protected_video_path(video_key)
    if not path or not path.is_file():
        return jsonify(ok=False, message="This video is currently unavailable."), 404
    row = VideoViewLimit.query.filter_by(user_id=user.id, video_key=video_key).first()
    if row and row.play_count >= 3:
        return jsonify(ok=False, limit_reached=True,
                       message="You have reached the maximum of 3 plays for this video."), 403
    if not row:
        row = VideoViewLimit(user_id=user.id, video_key=video_key, video_title=title,
                             play_count=0)
        db.session.add(row)
    row.play_count += 1
    row.last_played_at = datetime.utcnow()
    db.session.commit()
    record_activity(user.id, "video_play", f"Played {title} ({row.play_count}/3)",
                    entity_type="video", entity_id=video_key,
                    details={"video_title": title, "play_count": row.play_count, "limit": 3})
    issued = int(datetime.utcnow().timestamp())
    payload = f"{video_key}|{user.id}|{issued}"
    signature = hmac.new(app.config["SECRET_KEY"].encode(), payload.encode(), hashlib.sha256).hexdigest()
    token = base64.urlsafe_b64encode(video_key.encode()).decode().rstrip("=")
    stream_url = url_for("protected_video", token=token, user_id=user.id, issued=issued, signature=signature)
    return jsonify(ok=True, remaining=3-row.play_count, stream_url=stream_url)


@app.get("/protected-video/<token>/<int:user_id>/<int:issued>/<signature>")
@login_required
@profile_required
def protected_video(token, user_id, issued, signature):
    user = current_user()
    if user.id != user_id or int(datetime.utcnow().timestamp()) - issued > 900 or issued > int(datetime.utcnow().timestamp()) + 30:
        abort(403)
    try:
        video_key = base64.urlsafe_b64decode(token + "=" * (-len(token) % 4)).decode()
    except Exception:
        abort(404)
    payload = f"{video_key}|{user_id}|{issued}"
    expected = hmac.new(app.config["SECRET_KEY"].encode(), payload.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, signature):
        abort(403)
    path, _ = protected_video_path(video_key)
    if not path or not path.is_file():
        abort(404)
    return send_file(path, conditional=True, etag=True, max_age=0)


@app.route("/student/onboarding-intro", methods=["GET", "POST"])
@login_required
@profile_required
def student_onboarding_intro():
    if not session.get("onboarding_intro_pending"):
        return redirect(url_for("courses"))
    if request.method == "POST":
        session.pop("onboarding_intro_pending", None)
        return redirect(url_for("courses"))
    return render_template("student_onboarding_intro.html")


@app.route("/courses")
@login_required
@profile_required
def courses():
    if session.get("onboarding_intro_pending"):
        return redirect(url_for("student_onboarding_intro"))
    q = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    level = request.args.get("level", "").strip()
    price = request.args.get("price", "").strip()
    sort = request.args.get("sort", "popular")
    query = Course.query.filter_by(status="published")
    if q:
        like = f"%{q}%"
        query = query.filter(or_(Course.title.ilike(like), Course.subtitle.ilike(like),
                                 Course.description.ilike(like), Course.category.ilike(like)))
    if category in CATEGORIES:
        query = query.filter_by(category=category)
    if level in {"Beginner", "Intermediate", "Advanced"}:
        query = query.filter_by(level=level)
    if price == "free":
        query = query.filter(Course.price == 0)
    elif price == "paid":
        query = query.filter(Course.price > 0)
    if sort == "newest":
        query = query.order_by(Course.created_at.desc())
    elif sort == "rating":
        query = query.order_by(Course.id.desc())
    elif sort == "price-low":
        query = query.order_by(Course.price.asc())
    else:
        query = query.order_by(Course.id.asc())
    return render_template("courses.html", courses=query.all(), q=q, selected_category=category,
                           selected_level=level, selected_price=price, selected_sort=sort,
                           course_categories=CATEGORIES)



def migrate_duration_pricing_schema():
    """Add duration pricing columns safely to existing Neon/PostgreSQL databases."""
    inspector = inspect(db.engine)
    tables = set(inspector.get_table_names())
    if "course" in tables:
        cols = {c["name"] for c in inspector.get_columns("course")}
        if "duration_prices" not in cols:
            db.session.execute(text("ALTER TABLE course ADD COLUMN duration_prices TEXT NOT NULL DEFAULT '{}'"))
    if "purchase_order_item" in tables:
        cols = {c["name"] for c in inspector.get_columns("purchase_order_item")}
        if "duration_months" not in cols:
            db.session.execute(text("ALTER TABLE purchase_order_item ADD COLUMN duration_months INTEGER NOT NULL DEFAULT 1"))
    db.session.commit()


def read_duration_prices(form, fallback_price=None, existing=None):
    prices = {}
    for months in (1, 2, 3, 6):
        raw = (form.get(f"duration_price_{months}") or "").strip()
        if raw:
            prices[str(months)] = str(parse_price(raw, f"{months}-month price"))
        elif existing and str(months) in existing:
            prices[str(months)] = str(existing[str(months)])
    if not prices and fallback_price is not None:
        prices["1"] = str(fallback_price)
    return json.dumps(prices)


def cart_duration_selections(courses):
    saved = session.get("cart_durations", {})
    if not isinstance(saved, dict):
        saved = {}
    selections = {}
    for course in courses:
        available = course.duration_price_map
        if not available:
            available = {"1": course.current_price or Decimal("0")}
        selected = str(saved.get(str(course.id), ""))
        if selected not in available:
            selected = next(iter(available.keys()))
        selections[course.id] = {"months": int(selected), "price": available[selected]}
    session["cart_durations"] = {str(cid): str(row["months"]) for cid, row in selections.items()}
    session.modified = True
    return selections

def get_cart_courses():
    ids = session.get("cart", [])
    if not isinstance(ids, list):
        ids = []
    courses = Course.query.filter(Course.id.in_(ids), Course.status == "published").all() if ids else []
    # Keep cart ordering stable and silently discard unavailable courses.
    by_id = {course.id: course for course in courses}
    valid_ids = [int(cid) for cid in ids if str(cid).isdigit() and int(cid) in by_id]
    session["cart"] = valid_ids
    return [by_id[cid] for cid in valid_ids]

@app.post("/cart/add/<int:course_id>")
@login_required
@profile_required
def cart_add(course_id):
    course = Course.query.filter_by(id=course_id, status="published").first_or_404()
    ids = session.get("cart", [])
    if not isinstance(ids, list):
        ids = []
    # Normalize IDs to integers so duplicate checks are consistent.
    ids = [int(cid) for cid in ids if str(cid).isdigit()]

    if Enrollment.query.filter_by(user_id=current_user().id, course_id=course.id).first():
        message, status = "You already have access to this course.", "already_enrolled"
    elif course.id in ids:
        message, status = "This course is already in your cart.", "already_in_cart"
    else:
        ids.append(course.id)
        message, status = f"{course.title} added to your cart.", "added"
        record_activity(current_user().id, "cart_add", f"Added {course.title} to cart",
                        entity_type="service", entity_id=course.id)

    session["cart"] = ids
    session.modified = True
    cart_count = len(ids)

    # AJAX callers receive JSON, while regular form submissions retain fallback behaviour.
    if request.headers.get("X-Requested-With") == "XMLHttpRequest" or "application/json" in request.headers.get("Accept", ""):
        return jsonify(ok=True, status=status, message=message, cart_count=cart_count,
                       course_id=course.id), 200
    flash(message, "success" if status == "added" else "info")
    return redirect(request.referrer or url_for("courses"))

@app.post("/cart/remove/<int:course_id>")
@login_required
@profile_required
def cart_remove(course_id):
    session["cart"] = [cid for cid in session.get("cart", []) if str(cid) != str(course_id)]
    flash("Course removed from your cart.", "info")
    return redirect(url_for("cart"))

@app.route("/cart", methods=["GET", "POST"])
@login_required
@profile_required
def cart():
    courses = get_cart_courses()
    selections = cart_duration_selections(courses)
    if request.method == "POST":
        for course in courses:
            chosen = str(request.form.get(f"duration_{course.id}", selections[course.id]["months"]))
            allowed = course.duration_price_map or {"1": course.current_price or Decimal("0")}
            if chosen in allowed:
                previous = str(session["cart_durations"].get(str(course.id), selections[course.id]["months"]))
                session["cart_durations"][str(course.id)] = chosen
                if previous != chosen:
                    record_activity(current_user().id, "duration_selected",
                                    f"Selected {chosen} month duration for {course.title}",
                                    entity_type="service", entity_id=course.id,
                                    details={"duration_months": int(chosen), "price": str(allowed[chosen])})
        session.modified = True
        return redirect(url_for("cart"))
    cart_rows = [{"course": c, "months": selections[c.id]["months"],
                  "price": selections[c.id]["price"],
                  "available_durations": sorted((c.duration_price_map or {"1": c.current_price or Decimal("0")}).items(),
                                                key=lambda item: int(item[0]))}
                 for c in courses]
    total = sum((row["price"] for row in cart_rows), Decimal("0"))
    return render_template("cart.html", cart_courses=courses, cart_rows=cart_rows, cart_total=total)

@app.route("/checkout", methods=["GET", "POST"])
@login_required
@profile_required
def checkout():
    courses = get_cart_courses()
    if not courses:
        flash("Your cart is empty. Add a service before checkout.", "info")
        return redirect(url_for("courses"))
    selections = cart_duration_selections(courses)
    if request.method == "GET":
        record_activity(current_user().id, "checkout_started", "Student opened checkout",
                        entity_type="cart", details={"service_count": len(courses)})
    existing_ids = {e.course_id for e in Enrollment.query.filter_by(user_id=current_user().id).all()}
    courses = [c for c in courses if c.id not in existing_ids]
    if not courses:
        session["cart"] = []
        session["cart_durations"] = {}
        flash("All selected items are already enrolled.", "info")
        return redirect(url_for("my_learning"))

    selections = cart_duration_selections(courses)
    rows = [{"course": c, "months": selections[c.id]["months"], "price": selections[c.id]["price"]}
            for c in courses]
    total = sum((row["price"] for row in rows), Decimal("0"))
    if request.method == "POST":
        # Server-side prices and durations are read from the database, never from browser-submitted totals.
        key_id = os.getenv("RAZORPAY_KEY_ID", "").strip()
        key_secret = os.getenv("RAZORPAY_KEY_SECRET", "").strip()
        if not key_id or not key_secret:
            flash("Online payment is not configured yet. Add Razorpay keys to your .env file.", "error")
            return redirect(url_for("cart"))
        try:
            import razorpay
            amount_paise = int(total * 100)
            client = razorpay.Client(auth=(key_id, key_secret))
            rp_order = client.order.create({"amount": amount_paise, "currency": "INR", "payment_capture": 1,
                                            "receipt": f"v4c-{current_user().id}-{int(datetime.utcnow().timestamp())}"})
            order = PurchaseOrder(user_id=current_user().id, razorpay_order_id=rp_order["id"], amount_paise=amount_paise)
            db.session.add(order)
            db.session.flush()
            for row in rows:
                db.session.add(PurchaseOrderItem(order_id=order.id, course_id=row["course"].id,
                    course_title=row["course"].title, unit_price=row["price"], duration_months=row["months"]))
            db.session.commit()
            record_activity(current_user().id, "payment_initiated", "Razorpay payment order created",
                            entity_type="order", entity_id=order.id,
                            details={"amount_paise": amount_paise, "razorpay_order_id": rp_order["id"]})
            return render_template("checkout.html", order=order, cart_courses=courses, cart_rows=rows,
                                   total=total, razorpay_key_id=key_id, student=current_user())
        except Exception:
            db.session.rollback()
            app.logger.exception("Unable to create Razorpay order")
            flash("Could not start payment. Please try again or contact the administrator.", "error")
            return redirect(url_for("cart"))
    return render_template("checkout.html", order=None, cart_courses=courses, cart_rows=rows, total=total,
                           razorpay_key_id=os.getenv("RAZORPAY_KEY_ID", ""), student=current_user())

@app.post("/payment/verify")
@login_required
@profile_required
def payment_verify():
    payload = request.get_json(silent=True) or {}
    order_id = str(payload.get("razorpay_order_id", ""))
    payment_id = str(payload.get("razorpay_payment_id", ""))
    signature = str(payload.get("razorpay_signature", ""))
    order = PurchaseOrder.query.filter_by(razorpay_order_id=order_id, user_id=current_user().id).first()
    secret = os.getenv("RAZORPAY_KEY_SECRET", "").strip()
    if not order or not payment_id or not signature or not secret:
        return jsonify(ok=False, message="Payment verification details are incomplete."), 400
    expected = hmac.new(secret.encode(), f"{order_id}|{payment_id}".encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, signature):
        return jsonify(ok=False, message="Payment signature could not be verified."), 400
    if order.status != "paid":
        order.razorpay_payment_id = payment_id
        order.status = "paid"
        order.paid_at = datetime.utcnow()
        for item in order.items:
            if not Enrollment.query.filter_by(user_id=current_user().id, course_id=item.course_id).first():
                db.session.add(Enrollment(user_id=current_user().id, course_id=item.course_id))
        db.session.commit()
        record_activity(current_user().id, "payment_verified", "Razorpay payment successfully verified",
                        entity_type="order", entity_id=order.id,
                        details={"amount_paise": order.amount_paise, "payment_id": payment_id})
        for item in order.items:
            record_activity(current_user().id, "enrolment", f"Enrolled in {item.course_title}",
                            entity_type="service", entity_id=item.course_id,
                            details={"duration_months": item.duration_months, "price": str(item.unit_price),
                                     "order_id": order.id})
    purchased_ids = [i.course_id for i in order.items]
    session["cart"] = [cid for cid in session.get("cart", []) if cid not in purchased_ids]
    session["cart_durations"] = {k: v for k, v in session.get("cart_durations", {}).items() if int(k) not in purchased_ids}
    return jsonify(ok=True, redirect=url_for("my_learning"))

@app.post("/admin/course/quick-create")
@roles_required("admin")
def quick_create_course():
    try:
        title = request.form.get("title", "").strip()
        subtitle = request.form.get("subtitle", "").strip()
        category = request.form.get("category", "").strip()
        level = request.form.get("level", "Beginner").strip()
        if not title:
            raise ValueError("Service title is required.")
        if not subtitle:
            raise ValueError("Short description is required.")
        if category not in CATEGORIES:
            raise ValueError("Please choose a valid service category.")
        if level not in {"Beginner", "Intermediate", "Advanced"}:
            raise ValueError("Please choose a valid level.")
        duration_prices_json = read_duration_prices(request.form, fallback_price=None)
        duration_prices = json.loads(duration_prices_json)
        if not duration_prices:
            raise ValueError("Enter a price for at least one duration.")
        image = save_upload(request.files.get("thumbnail"), ALLOWED_IMAGES)
        thumbnail = f"uploads/{Path(image).name}" if image else request.form.get("thumbnail_url", "").strip()
        preview_url = save_private_video(request.files.get("promo_video")) or request.form.get("promo_video_url", "").strip()
        first_price = Decimal(str(next(iter(duration_prices.values()))))
        course = Course(
            title=title, subtitle=subtitle, description=subtitle, category=category,
            level=level, price=first_price, duration_prices=duration_prices_json,
            thumbnail=thumbnail, promo_video=preview_url,
            instructor_id=current_user().id, status="published"
        )
        db.session.add(course)
        db.session.commit()
        flash("Service published successfully with duration-based pricing.", "success")
    except ValueError as exc:
        db.session.rollback()
        flash(str(exc), "error")
    return redirect(url_for("courses"))

@app.route("/course/<int:course_id>")
@profile_required
def course_detail(course_id):
    course = Course.query.filter_by(id=course_id, status="published").first_or_404()
    user = current_user()
    enrolled = bool(user and Enrollment.query.filter_by(user_id=user.id, course_id=course.id).first())
    if user and user.role == "student":
        record_activity(user.id, "service_view", f"Viewed service: {course.title}",
                        entity_type="service", entity_id=course.id)
    return render_template("course_detail.html", course=course, enrolled=enrolled)

@app.route("/enroll/<int:course_id>", methods=["POST"])
@login_required
def enroll(course_id):
    course = Course.query.filter_by(id=course_id, status="published").first_or_404()
    existing = Enrollment.query.filter_by(user_id=current_user().id, course_id=course.id).first()
    if not existing and (course.current_price or Decimal("0")) > 0:
        flash("Please add this course to your cart and complete payment before enrollment.", "info")
        return redirect(url_for("course_detail", course_id=course.id))
    if not existing:
        db.session.add(Enrollment(user_id=current_user().id, course_id=course.id))
        db.session.commit()
        flash("You are enrolled in this free course!", "success")
    else:
        flash("You are already enrolled in this course.", "info")
    return redirect(url_for("my_learning"))

@app.route("/my-learning")
@login_required
@profile_required
def my_learning():
    enrollments = Enrollment.query.filter_by(user_id=current_user().id).order_by(Enrollment.enrolled_at.desc()).all()
    rows = []
    for enrollment in enrollments:
        total = CourseLesson.query.join(CourseSection).filter(CourseSection.course_id == enrollment.course_id).count()
        done = LessonProgress.query.join(CourseLesson).join(CourseSection).filter(
            LessonProgress.user_id == current_user().id, CourseSection.course_id == enrollment.course_id).count()
        rows.append({"course": enrollment.course, "done": done, "total": total,
                     "percent": int(done / total * 100) if total else 0})
    return render_template("my_learning.html", rows=rows)

@app.route("/learn/<int:course_id>/<int:lesson_id>")
@login_required
def learn_lesson(course_id, lesson_id):
    enrollment = Enrollment.query.filter_by(user_id=current_user().id, course_id=course_id).first()
    if not enrollment:
        flash("Enroll in this course to access its lessons.", "error")
        return redirect(url_for("course_detail", course_id=course_id))
    course = Course.query.get_or_404(course_id)
    lesson = CourseLesson.query.join(CourseSection).filter(
        CourseLesson.id == lesson_id, CourseSection.course_id == course_id).first_or_404()
    completed = LessonProgress.query.filter_by(user_id=current_user().id, lesson_id=lesson.id).first() is not None
    return render_template("learn.html", course=course, lesson=lesson, completed=completed)

@app.post("/lesson/<int:lesson_id>/complete")
@login_required
def complete_lesson(lesson_id):
    lesson = CourseLesson.query.get_or_404(lesson_id)
    course_id = lesson.section.course_id
    if not Enrollment.query.filter_by(user_id=current_user().id, course_id=course_id).first():
        abort(403)
    if not LessonProgress.query.filter_by(user_id=current_user().id, lesson_id=lesson.id).first():
        db.session.add(LessonProgress(user_id=current_user().id, lesson_id=lesson.id))
        db.session.commit()
    flash("Lesson marked as complete.", "success")
    return redirect(url_for("learn_lesson", course_id=course_id, lesson_id=lesson.id))

@app.route("/dashboard")
@login_required
def dashboard():
    user = current_user()
    if user.role in {"admin", "instructor"}:
        owned = Course.query.filter_by(instructor_id=user.id).order_by(Course.updated_at.desc()).all()
        if user.role == "admin":
            owned = Course.query.order_by(Course.updated_at.desc()).all()
        return render_template("instructor_dashboard.html", courses=owned,
                               total_students=sum(c.student_count for c in owned))
    return redirect(url_for("my_learning"))

@app.route("/course/create", methods=["GET", "POST"])
@roles_required("admin", "instructor")
def create_course():
    if request.method == "POST":
        try:
            title = request.form.get("title", "").strip()
            if not title:
                raise ValueError("Course title is required.")
            price = parse_price(request.form.get("price"), "course price")
            discount_raw = request.form.get("discount_price", "").strip()
            discount = parse_price(discount_raw, "discounted price") if discount_raw else None
            if discount is not None and discount > price:
                raise ValueError("Discounted price cannot be higher than the course price.")
            image = save_upload(request.files.get("thumbnail"), ALLOWED_IMAGES)
            video = save_private_video(request.files.get("promo_video"))
            thumbnail = f"uploads/{Path(image).name}" if image else request.form.get("thumbnail_url", "").strip()
            outcomes = [x.strip() for x in request.form.getlist("outcomes[]") if x.strip()]
            course = Course(
                title=title, subtitle=request.form.get("subtitle", "").strip(),
                description=request.form.get("description", "").strip(),
                category=request.form.get("category", CATEGORIES[0]),
                subcategory=request.form.get("subcategory", "").strip(),
                level=request.form.get("level", "Beginner"), language=request.form.get("language", "English"),
                price=price, discount_price=discount,
                duration_prices=read_duration_prices(request.form, fallback_price=(discount if discount is not None else price)),
                thumbnail=thumbnail,
                promo_video=video if video else request.form.get("promo_video_url", "").strip(),
                instructor_id=current_user().id,
                instructor_bio=request.form.get("instructor_bio", "").strip(),
                requirements=request.form.get("requirements", "").strip(),
                target_audience=request.form.get("target_audience", "").strip(),
                learning_outcomes=json.dumps(outcomes),
                status="published" if request.form.get("action") == "publish" else "draft")
            db.session.add(course)
            db.session.flush()
            save_curriculum(course, request.form)
            db.session.commit()
            flash("Course published successfully." if course.status == "published" else "Course saved as draft.", "success")
            return redirect(url_for("dashboard"))
        except ValueError as exc:
            db.session.rollback()
            flash(str(exc), "error")
    return render_template("course_form.html", course=None, categories=CATEGORIES)

def save_curriculum(course, form):
    titles = form.getlist("section_title[]")
    lesson_titles = form.getlist("lesson_title[]")
    lesson_types = form.getlist("lesson_type[]")
    lesson_contents = form.getlist("lesson_content[]")
    lesson_videos = form.getlist("lesson_video_url[]")
    existing_videos = form.getlist("lesson_existing_video[]")
    lesson_video_files = request.files.getlist("lesson_video_file[]")
    lesson_durations = form.getlist("lesson_duration[]")
    section_map = {}
    for i, title in enumerate(titles):
        title = title.strip()
        if title:
            section = CourseSection(course=course, title=title, position=i)
            db.session.add(section)
            section_map[i] = section

    for j, lesson_title in enumerate(lesson_titles):
        lesson_title = lesson_title.strip()
        if not lesson_title:
            continue
        try:
            section_idx = int(form.getlist("lesson_section[]")[j])
        except (ValueError, IndexError):
            section_idx = 0
        section = section_map.get(section_idx) or next(iter(section_map.values()), None)
        if not section:
            section = CourseSection(course=course, title="Course content", position=0)
            db.session.add(section)
            db.session.flush()
            section_map[0] = section

        lesson_type = lesson_types[j] if j < len(lesson_types) else "video"
        video_url = lesson_videos[j].strip() if j < len(lesson_videos) else ""
        if not video_url and j < len(existing_videos):
            video_url = existing_videos[j].strip()
        uploaded_video = lesson_video_files[j] if j < len(lesson_video_files) else None
        if lesson_type == "video" and uploaded_video and uploaded_video.filename:
            video_url = save_upload(uploaded_video, ALLOWED_VIDEOS)

        duration = int(lesson_durations[j] or 0) if j < len(lesson_durations) else 0
        db.session.add(CourseLesson(
            section=section,
            title=lesson_title,
            position=j,
            lesson_type=lesson_type,
            content=lesson_contents[j] if j < len(lesson_contents) else "",
            video_url=video_url if lesson_type == "video" else "",
            resource_url=video_url if lesson_type == "resource" else "",
            duration_minutes=max(0, duration),
            is_preview=(form.get(f"preview_{j}") == "yes")
        ))

@app.route("/course/<int:course_id>/edit", methods=["GET", "POST"])
@roles_required("admin", "instructor")
def edit_course(course_id):
    course = Course.query.get_or_404(course_id)
    if current_user().role != "admin" and course.instructor_id != current_user().id:
        abort(403)
    if request.method == "POST":
        try:
            course.title = request.form.get("title", "").strip()
            course.subtitle = request.form.get("subtitle", "").strip()
            course.description = request.form.get("description", "").strip()
            course.category = request.form.get("category", CATEGORIES[0])
            course.subcategory = request.form.get("subcategory", "").strip()
            course.level = request.form.get("level", "Beginner")
            course.language = request.form.get("language", "English")
            course.price = parse_price(request.form.get("price"), "course price")
            discount_raw = request.form.get("discount_price", "").strip()
            course.discount_price = parse_price(discount_raw, "discounted price") if discount_raw else None
            course.duration_prices = read_duration_prices(request.form, fallback_price=(course.discount_price if course.discount_price is not None else course.price),
                                                          existing=course.duration_price_map)
            course.requirements = request.form.get("requirements", "").strip()
            course.target_audience = request.form.get("target_audience", "").strip()
            course.instructor_bio = request.form.get("instructor_bio", "").strip()
            outcomes = [x.strip() for x in request.form.getlist("outcomes[]") if x.strip()]
            course.learning_outcomes = json.dumps(outcomes)
            image = save_upload(request.files.get("thumbnail"), ALLOWED_IMAGES)
            video = save_private_video(request.files.get("promo_video"))
            if image: course.thumbnail = f"uploads/{Path(image).name}"
            elif request.form.get("thumbnail_url", "").strip(): course.thumbnail = request.form["thumbnail_url"].strip()
            if video: course.promo_video = video
            elif request.form.get("promo_video_url", "").strip(): course.promo_video = request.form["promo_video_url"].strip()
            course.status = "published" if request.form.get("action") == "publish" else "draft"
            CourseSection.query.filter_by(course_id=course.id).delete()
            db.session.flush()
            save_curriculum(course, request.form)
            db.session.commit()
            flash("Course changes saved.", "success")
            return redirect(url_for("dashboard"))
        except (ValueError, TypeError) as exc:
            db.session.rollback()
            flash(str(exc), "error")
    return render_template("course_form.html", course=course, categories=CATEGORIES)

@app.post("/course/<int:course_id>/delete")
@roles_required("admin", "instructor")
def delete_course(course_id):
    course = Course.query.get_or_404(course_id)
    if current_user().role != "admin" and course.instructor_id != current_user().id:
        abort(403)
    db.session.delete(course)
    db.session.commit()
    flash("Course deleted.", "success")
    return redirect(url_for("dashboard"))

@app.post("/course/<int:course_id>/unpublish")
@roles_required("admin", "instructor")
def unpublish_course(course_id):
    course = Course.query.get_or_404(course_id)
    if current_user().role != "admin" and course.instructor_id != current_user().id:
        abort(403)
    course.status = "draft"
    db.session.commit()
    flash("Course moved to drafts.", "success")
    return redirect(url_for("dashboard"))

@app.route("/admin/users", methods=["GET", "POST"])
@roles_required("admin")
def manage_users():
    if request.method == "POST":
        user = User.query.get_or_404(int(request.form.get("user_id", 0)))
        if user.id == current_user().id:
            flash("You cannot change your own role here.", "error")
        else:
            role = request.form.get("role")
            if role in {"student", "instructor", "admin"}:
                user.role = role
                db.session.commit()
                flash(f"{user.name}'s role updated.", "success")
        return redirect(url_for("manage_users"))
    users = User.query.order_by(User.created_at.desc()).all()
    return render_template("manage_users.html", users=users)

@app.route("/register", methods=["GET", "POST"])
def register():
    # Public self-registration creates student accounts only.
    # Role is deliberately fixed to "student"; users cannot register as admins.
    if current_user():
        return redirect(url_for("home"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not name:
            flash("Enter your full name.", "error")
            return render_template("auth.html", mode="register")
        if len(name) > 120:
            flash("Name must be 120 characters or fewer.", "error")
            return render_template("auth.html", mode="register")
        if not email or len(email) > 180 or "@" not in email:
            flash("Enter a valid email address.", "error")
            return render_template("auth.html", mode="register")
        if User.query.filter_by(email=email).first():
            flash("An account with this email already exists. Please log in.", "error")
            return render_template("auth.html", mode="register")
        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "error")
            return render_template("auth.html", mode="register")
        if password != confirm_password:
            flash("The passwords do not match.", "error")
            return render_template("auth.html", mode="register")

        user = User(
            name=name,
            email=email,
            password_hash=generate_password_hash(password),
            role="student",
            profile_completed=False,
            email_verified=False,
        )
        db.session.add(user)
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            app.logger.exception("Student self-registration failed")
            flash("We couldn't create your account right now. Please try again.", "error")
            return render_template("auth.html", mode="register")

        session.clear()
        session["user_id"] = user.id
        flash("Your V4Career account has been created. Complete your student profile to continue.", "success")
        return redirect(url_for("complete_student_profile"))

    return render_template("auth.html", mode="register")


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user():
        return redirect(url_for("home"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash, password):
            session.clear()
            session["user_id"] = user.id
            if user.role == "student":
                record_activity(user.id, "login", "Student logged in")
            flash(f"Welcome back, {user.name.split()[0]}!", "success")
            if user.role == "student" and not user.profile_completed:
                return redirect(url_for("complete_student_profile"))
            target = request.args.get("next", "")
            if target.startswith("/") and not target.startswith("//"):
                return redirect(target)
            return redirect(url_for("courses"))
        flash("Invalid email or password.", "error")
    return render_template("auth.html", mode="login")

@app.post("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))

@app.errorhandler(403)
def forbidden(_):
    return render_template("error.html", code=403, message="You do not have permission to access this page."), 403

@app.errorhandler(404)
def not_found(_):
    return render_template("error.html", code=404, message="The page you are looking for could not be found."), 404

@app.errorhandler(413)
def too_large(_):
    return render_template("error.html", code=413, message="The uploaded file is too large. Maximum request size is 600 MB."), 413

with app.app_context():
    db.create_all()
    migrate_legacy_user_role()
    migrate_onboarding_schema()
    migrate_duration_pricing_schema()
    migrate_private_video_storage()
    # Create an admin only when explicit credentials are configured or on a new empty install.
    admin_email = os.getenv("ADMIN_EMAIL", "admin@brandname.local").strip().lower()
    admin_password = os.getenv("ADMIN_PASSWORD", "BrandNameAdmin!2026")
    if not User.query.filter_by(role="admin").first():
        existing_admin_email = User.query.filter_by(email=admin_email).first()
        if existing_admin_email:
            # Do not silently elevate an existing learner account.
            admin_email = "brandname-admin@brandname.local"
        if not User.query.filter_by(email=admin_email).first():
            db.session.add(User(name="BrandName Admin", email=admin_email,
                                password_hash=generate_password_hash(admin_password), role="admin"))
            db.session.commit()
    seed_courses()

if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "false").lower() == "true")
