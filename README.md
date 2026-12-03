# BrandName Learning — Flask + Neon PostgreSQL

BrandName has been transformed from a general-product storefront into an Udemy-inspired online course marketplace. It uses Flask, Jinja templates, HTML/CSS/JavaScript and Neon PostgreSQL. The old product catalogue and cart routes are no longer part of the learning experience.

## Features
- Public course catalogue with 30 sample courses across 14 learning categories
- Course search, category, level, free/paid and sort filters
- Detailed course pages, instructor details, learning outcomes and curriculum
- Student registration and login
- Demo course enrollment without collecting payment
- My Learning dashboard with lesson completion progress
- Instructor/Admin dashboard to create, edit, publish, unpublish and delete courses
- Course builder with thumbnail and promotional-video uploads, plus a separate MP4/WEBM/MOV/M4V upload field for every video lesson; URL-based lessons are also supported
- Admin user management to promote registered students to instructor
- Neon PostgreSQL support and automatic table creation
- Existing user table is migrated by adding a `role` column when needed

## Requirements
- Python 3.10+
- Neon PostgreSQL database
- Internet connection for Google Fonts and the initial remote sample course thumbnails

## 1. Configure Neon
In Neon, open your project and choose **Connect**. Copy the PostgreSQL connection string for your database. Do not paste database passwords into chat or commit them to Git.

## 2. Configure environment variables (Windows PowerShell)
```powershell
cd BrandName_Ecommerce_Neon
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
copy .env.example .env
```

Open `.env` and replace the placeholders:
```env
SECRET_KEY=use-a-long-random-secret-value
DATABASE_URL=postgresql+psycopg2://YOUR_USER:YOUR_PASSWORD@YOUR_NEON_HOST/brandname_store?sslmode=require
ADMIN_EMAIL=admin@yourdomain.com
ADMIN_PASSWORD=use-a-strong-unique-admin-password
```
If the Neon password contains URL-reserved characters such as `@`, `#`, `/`, `:` or `%`, URL-encode the password before putting it in the connection URL. Keep `.env` private.

## 3. Run the website
```powershell
python app.py
```
Open `http://127.0.0.1:5000`.

On startup the app creates the learning tables and inserts the sample course catalogue if no courses exist. It also adds a `role` column to the existing legacy `user` table if it is missing. Existing old product/order tables are left untouched but are not used by the new learning platform.

## 4. Admin account
The first time the app starts, it creates an admin account using `ADMIN_EMAIL` and `ADMIN_PASSWORD`. If those variables are omitted on a brand-new database, the local development defaults are `admin@brandname.local` / `BrandNameAdmin!2026`. Change these immediately and configure your own values in `.env` before deployment. Log in at `/login`. Do not use a weak or shared password. If the configured email already exists as a student account, change its role using the Neon SQL Editor:
```sql
UPDATE "user" SET role = 'admin' WHERE email = 'your-admin-email@example.com';
```
Then sign out and log in again.

## 5. Promote instructors
Log in as an admin and open **Manage users** from the dashboard. Change a registered learner's role from Student to Instructor. Instructors can then create and manage their own courses. Admins can manage all courses.

## 6. Main pages
- `/` — learning homepage
- `/courses` — course catalogue and filters
- `/course/<id>` — course details
- `/register` and `/login` — student authentication
- `/my-learning` — enrolled courses and progress
- `/dashboard` — instructor/admin course management
- `/course/create` — create a course (instructor/admin)
- `/admin/users` — role management (admin only)

## 7. Course creation
In the instructor dashboard choose **Create new course**. Add the course information, image or video, price, learning outcomes, sections and lessons. Choose **Save as draft** or **Publish course**. Published courses appear automatically in the public catalogue.

Image uploads accept PNG/JPG/JPEG/WEBP. Promotional videos and individual lesson videos accept MP4/WEBM/MOV/M4V. In the Curriculum section, choose a lesson of type Video and use its **Upload lesson video** file picker. You can upload a different file for every lesson, or paste a hosted video URL instead. The maximum total request size is 600 MB; configure a suitable reverse-proxy limit if you deploy the app. Uploaded lesson videos are stored under `static/uploads/` and played in the student Learning Room.

## 8. Enrollment and payments
The Enroll button currently creates a demo enrollment and does not charge the learner. Payment gateway integration, checkout, invoices and paid-course access controls are intentionally not implemented yet. Treat demo enrollment as a development flow only.

## 9. Notes before production
- Configure a strong `SECRET_KEY` and admin password.
- Turn off Flask debug mode in production.
- Add CSRF protection, rate limiting, email verification and password reset before public launch.
- Use object storage (S3-compatible storage or Cloudinary) for large video files instead of local disk when deploying to multiple instances. Local uploaded lesson videos are not automatically shared between separate deployment instances.
- Add payment verification before granting access to paid courses in production.
- Back up Neon before making schema changes.


## Admin quick-create course card

On `/courses`, administrators see a compact **Add a course** action. Clicking it opens a small modal form. The admin enters the course title, short description, category, level, price and optionally a cover image. The application sets the instructor to the logged-in admin and publishes the course immediately. Published courses appear in the same course listing for students.

The course overview card displays the supplied title, description, category, level, price and uploaded cover image. Instructor is taken from the logged-in admin account. The default rating is 4.7 until reviews exist; lesson count and duration remain zero until lessons are added through the full course editor.


## Upload lesson videos from the quick-create popup

Administrators can now select multiple lesson video files in the **Create a course** popup. Supported formats are MP4, WEBM, MOV and M4V. Each uploaded file is stored in `static/uploads/` and added to a new **Course videos** curriculum section. The uploaded filename (without extension) becomes the lesson title. The first uploaded video is marked as a preview. Students can access the lessons through the existing Learning Room after enrolling.

The application currently allows requests up to 600 MB total. Large video files should be compressed appropriately before upload. For production hosting, use persistent object storage for uploads because local application filesystems may not persist across deployments.

## Multi-course cart and Razorpay checkout

Students can add multiple published courses to the cart, review the combined total, and complete one Razorpay checkout. Enrollments are created only after the Razorpay payment signature is verified by the Flask backend. Free-only carts are enrolled without a payment transaction.

Configure these environment variables before enabling paid checkout:

- `RAZORPAY_KEY_ID`
- `RAZORPAY_KEY_SECRET`

Create API keys in the Razorpay Dashboard (start with Test Mode), add them to your local `.env` and your hosting provider's environment variables, then install dependencies with `pip install -r requirements.txt`. Never expose the secret key in frontend code or commit `.env` to Git. Existing database deployments will create the new `purchase_order` and `purchase_order_item` tables automatically when the application starts.


## Student onboarding extension
See `README_ONBOARDING.md` for SMTP/IMAP setup, registration invitations, OTP verification, CV storage and deployment steps.
