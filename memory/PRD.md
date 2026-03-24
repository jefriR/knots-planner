# Knots Wedding CRM & Finance System - PRD

## Original Problem Statement
Build a "Wedding Finance Management System" for Knots Wedding Organizer with two access levels: Leader (Super Admin) and Client (Read-only for their specific project). Focus on a luxury UI, automated notifications, and professional reporting.

## Architecture
- **Backend**: FastAPI (Python) on port 8001
- **Frontend**: React with Tailwind CSS, Shadcn/UI components
- **Database**: MongoDB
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
- [x] **Smart Client POV** (2026-02-XX):
  - Dashboard hidden from clients
  - Sidebar menus conditionally visible based on client email registry
  - Direct redirect to specific project/invitation on login
  - Route guards for leader-only pages (Categories, Users, Logs, Dashboard)
  - Client auto-redirected from /projects list to /projects/{id}

## Invitation Module
### Database Schema:
- **invitation_projects**: id, bride_groom_name, client_email, sangjit_date, sangjit_place, target_pax, created_at
- **sangjit_rsvps**: id, invitation_id, guest_name, status, no_table, description, submitted_at, modify_by, modify_date

### Features:
- Leader: Full CRUD on projects and RSVPs
- Client: View own projects, Update/Delete RSVPs, Read-only project details
- Audit logging: modify_by and modify_date on every RSVP change
- Stats: Total RSVPs, Attending count, Progress percentage

## Prioritized Backlog
### P0 (Critical)
- None currently

### P1 (High Priority)
- Complete PDF Export with Over Budget/Under Budget/Suitable logic
- Implement Cron Job scheduler (APScheduler or external) to trigger /api/cron/reminders daily
- Configure SMTP credentials for email functionality

### P2 (Medium)
- System Logs UI menu for Leaders to monitor cron execution
- Add more default subcategories
- Enhance PDF report with logo image
- Add bulk RSVP import (CSV)

## Default Credentials
- **Leader**: admin@knots.com / admin123
- **Client**: client@knots.com / client123
