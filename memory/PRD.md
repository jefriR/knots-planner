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
- [x] Flask + SQLAlchemy (MySQL) backend — `server_flask.py`
- [x] MySQL schema — `schema.sql`
- [x] **Project/Invitation Status** (0=Active, 1=Finish, 2=Pending) with filter dropdowns
- [x] **Client login restriction** — only active (status=0) projects allow login
- [x] **Removed item_name** — budget items display subcategory name as title
- [x] **Auto-generate budget items** on project creation (50 items from all category+subcategory combos)
- [x] **Comprehensive categories seeded**: BRIDE, GROOM, HOLY MATRIMONY, RECEPTION, MOM OF GROOM, SISTER OF GROOM, FATHER OF GROOM, BROTHER OF GROOM, OTHERS (9 categories, 50 subcategories)

## Categories & Subcategories
1. BRIDE: Wedding Gown, MUA + Hairstylist, Hairpiece, Heels, Robe, Hand Bouquet
2. GROOM: Suit + Shirt + Trousers + Tie, Shoe, Belt, Parfum, Hairstylist, Corsage
3. HOLY MATRIMONY: Place, Holy Matrimony Decoration, Persembahan, Choir, Stipendium
4. RECEPTION: Venue, Catering, Venue + Catering, Reception Decoration, Lighting, Entertainment, MC, Wedding Cake, Invitation, E-Invitation, E-Guest Book, Usher, Guest Star, LED Screen, Souvenir
5. MOM OF GROOM: Morning Dress, Night Dress, Shoe
6. SISTER OF GROOM: Morning Dress, Night Dress, Shoe
7. FATHER OF GROOM: Suit + Shirt + Trousers + Tie, Shoe, Belt, Hairstylist
8. BROTHER OF GROOM: Suit + Shirt + Trousers + Tie, Shoe, Belt, Hairstylist
9. OTHERS: Wedding Car, Photographer + Videographer, Candid Photographer, Wedding Content Creator (WCC)

## Default Credentials
- **Leader**: admin@knots.com / admin123
- **Client**: client@knots.com / client123

## Prioritized Backlog
### P1 (High Priority)
- Finalize PDF Export with Over Budget/Under Budget/Suitable logic
- Implement Cron Job scheduler (APScheduler) for daily reminders
- Configure SMTP credentials for email functionality

### P2 (Medium)
- System Logs UI for Leaders to monitor cron execution
- Enhance PDF report with logo image
- Add bulk RSVP import (CSV)
