# Knots Wedding CRM & Finance System - PRD

## Original Problem Statement
Build a "Wedding Finance Management System" for Knots Wedding Organizer with two access levels: Leader (Super Admin) and Client (Read-only for their specific project). Focus on a luxury UI, automated notifications, and professional reporting.

## Architecture
- **Backend (Cloud/Preview)**: FastAPI (Python) + MongoDB — `server.py`
- **Backend (Local/Production)**: Flask + SQLAlchemy + MySQL — `server_flask.py`
- **Frontend**: React with Tailwind CSS, Shadcn/UI components
- **Authentication**: JWT-based
- **Email**: SMTP (configurable via .env)
- **PDF Generation**: ReportLab
- **Timezone**: Asia/Jakarta

## User Personas
1. **Leader (Super Admin)**: Full CRUD access to all features
2. **Client (Bride/Groom)**: Read-only access to their specific project

## Core Requirements (Static)
1. Luxury Minimalist UI with brand colors (#FDFBF6, #8B0000, #D4AF37)
2. KNOTS logo integration (login, sidebar, PDF reports)
3. User & Project Management with auto-email onboarding
4. Categories/Subcategories master data
5. Finance Dashboard with card-based budget grid
6. Installment tracking with payment proof uploads
7. Cron job for payment reminders (H-3, H, H+3)
8. PDF Export for project summaries
9. Login logs and audit trails
10. Role-based access control

## What's Been Implemented
- [x] Complete backend API with all CRUD operations
- [x] JWT authentication with login logging
- [x] User management (create, reset password, delete)
- [x] Project management (wedding projects)
- [x] Budget items with categories/subcategories
- [x] Installment management with payment proofs
- [x] PDF export for project summaries
- [x] Cron endpoint for payment reminders
- [x] System logs
- [x] Luxury minimalist UI with brand identity
- [x] Invitation Projects module (sangjit invitations)
- [x] RSVP Management with guest tracking and audit
- [x] Event Category permission logic (Wedding Planner = view-only for clients)
- [x] Agreed Cost % column in budget table view
- [x] Smart Client POV (Dashboard hidden, menu visibility, direct redirect)
- [x] **Flask + SQLAlchemy (MySQL) backend** — `server_flask.py` with identical API endpoints
- [x] **MySQL schema** — `schema.sql` with all table definitions
- [x] **Local setup guide** — `README_LOCAL_SETUP.md`

## Default Credentials
- **Leader**: admin@knots.com / admin123
- **Client**: client@knots.com / client123

## Prioritized Backlog
### P1 (High Priority)
- Complete PDF Export with Over Budget/Under Budget/Suitable logic
- Implement Cron Job scheduler (APScheduler) for daily reminders
- Configure SMTP credentials for email functionality

### P2 (Medium)
- System Logs UI for Leaders to monitor cron execution
- Add more default subcategories
- Enhance PDF report with logo image
- Add bulk RSVP import (CSV)
