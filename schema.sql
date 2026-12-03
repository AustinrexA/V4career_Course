-- BrandName Learning Platform schema (PostgreSQL / Neon)
-- The Flask application creates these tables automatically with SQLAlchemy.
-- This file is provided as a reference for administrators and migration review.

CREATE TABLE IF NOT EXISTS "user" (
  id SERIAL PRIMARY KEY,
  name VARCHAR(120) NOT NULL,
  email VARCHAR(180) UNIQUE NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  role VARCHAR(20) NOT NULL DEFAULT 'student',
  created_at TIMESTAMP
);
CREATE TABLE IF NOT EXISTS course (
  id SERIAL PRIMARY KEY,
  title VARCHAR(220) NOT NULL,
  subtitle VARCHAR(300),
  description TEXT NOT NULL,
  category VARCHAR(100) NOT NULL,
  subcategory VARCHAR(100),
  level VARCHAR(30),
  language VARCHAR(50),
  price NUMERIC(10,2) DEFAULT 0,
  discount_price NUMERIC(10,2),
  thumbnail VARCHAR(500),
  promo_video VARCHAR(500),
  instructor_id INTEGER NOT NULL REFERENCES "user"(id),
  instructor_bio TEXT,
  requirements TEXT,
  target_audience TEXT,
  learning_outcomes TEXT,
  status VARCHAR(20) DEFAULT 'draft',
  created_at TIMESTAMP,
  updated_at TIMESTAMP
);
CREATE TABLE IF NOT EXISTS course_section (
  id SERIAL PRIMARY KEY,
  course_id INTEGER NOT NULL REFERENCES course(id) ON DELETE CASCADE,
  title VARCHAR(220) NOT NULL,
  position INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS course_lesson (
  id SERIAL PRIMARY KEY,
  section_id INTEGER NOT NULL REFERENCES course_section(id) ON DELETE CASCADE,
  title VARCHAR(220) NOT NULL,
  lesson_type VARCHAR(20) DEFAULT 'video',
  content TEXT,
  video_url VARCHAR(500),
  resource_url VARCHAR(500),
  duration_minutes INTEGER DEFAULT 0,
  is_preview BOOLEAN DEFAULT FALSE,
  position INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS enrollment (
  id SERIAL PRIMARY KEY,
  user_id INTEGER NOT NULL REFERENCES "user"(id),
  course_id INTEGER NOT NULL REFERENCES course(id),
  enrolled_at TIMESTAMP,
  CONSTRAINT uq_enrollment_user_course UNIQUE(user_id, course_id)
);
CREATE TABLE IF NOT EXISTS lesson_progress (
  id SERIAL PRIMARY KEY,
  user_id INTEGER NOT NULL REFERENCES "user"(id),
  lesson_id INTEGER NOT NULL REFERENCES course_lesson(id),
  completed_at TIMESTAMP,
  CONSTRAINT uq_progress_user_lesson UNIQUE(user_id, lesson_id)
);
CREATE TABLE IF NOT EXISTS course_review (
  id SERIAL PRIMARY KEY,
  user_id INTEGER NOT NULL REFERENCES "user"(id),
  course_id INTEGER NOT NULL REFERENCES course(id),
  rating INTEGER NOT NULL,
  review TEXT,
  created_at TIMESTAMP
);

-- Cart checkout and payment records (created automatically by SQLAlchemy).
CREATE TABLE IF NOT EXISTS purchase_order (
  id SERIAL PRIMARY KEY,
  user_id INTEGER NOT NULL REFERENCES "user"(id),
  razorpay_order_id VARCHAR(100) UNIQUE,
  razorpay_payment_id VARCHAR(100) UNIQUE,
  amount_paise INTEGER NOT NULL,
  currency VARCHAR(8) NOT NULL DEFAULT 'INR',
  status VARCHAR(20) NOT NULL DEFAULT 'created',
  created_at TIMESTAMP,
  paid_at TIMESTAMP
);
CREATE TABLE IF NOT EXISTS purchase_order_item (
  id SERIAL PRIMARY KEY,
  order_id INTEGER NOT NULL REFERENCES purchase_order(id) ON DELETE CASCADE,
  course_id INTEGER NOT NULL REFERENCES course(id),
  course_title VARCHAR(220) NOT NULL,
  unit_price NUMERIC(10,2) NOT NULL
);

-- Duration-based pricing (INR) for each course/service
ALTER TABLE course ADD COLUMN IF NOT EXISTS duration_prices TEXT NOT NULL DEFAULT '{}';

-- Duration selected for each purchased course/service
ALTER TABLE purchase_order_item ADD COLUMN IF NOT EXISTS duration_months INTEGER NOT NULL DEFAULT 1;


-- User activity and per-student video play limits.
-- The Flask startup db.create_all() creates these new tables without deleting
-- or rewriting existing users, purchase orders, enrolments or student enquiries.
