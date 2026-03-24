# Knots Wedding CRM - Local Setup Guide (Flask + MySQL)

## Prerequisites
- Python 3.10+
- MySQL 8.0+
- Node.js 18+

---

## 1. Database Setup

### Create the MySQL database and tables:
```bash
mysql -u root -p < backend/schema.sql
```

This creates the `knots_wedding_crm` database and all required tables.

---

## 2. Backend Setup (Flask + SQLAlchemy)

### Install dependencies:
```bash
cd backend
pip install -r requirements_flask.txt
```

### Configure environment variables:
Edit `backend/.env` and add/update the `DATABASE_URL`:
```env
DATABASE_URL=mysql+pymysql://root:yourpassword@localhost/knots_wedding_crm
JWT_SECRET_KEY=knots_super_secret_key_change_in_production_2024
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=1440
SMTP_HOST=
SMTP_PORT=587
SMTP_USER=
SMTP_PASSWORD=
SMTP_FROM_EMAIL=
SMTP_FROM_NAME=Knots Wedding Organizer
CRON_KEY=knots_cron_secret_key_2024
UPLOAD_DIR=./uploads
CORS_ORIGINS=http://localhost:3000
```

### Run the Flask backend:
```bash
python server_flask.py
```
The server will start on `http://localhost:8001`.

On first run, it will auto-create:
- Default leader account: `admin@knots.com` / `admin123`
- Default test client: `client@knots.com` / `client123`
- Default budget categories (Bride, Groom, Family, Venue, etc.)

---

## 3. Frontend Setup

### Install dependencies:
```bash
cd frontend
npm install
```

### Configure the backend URL:
Edit `frontend/.env`:
```env
REACT_APP_BACKEND_URL=http://localhost:8001
```

### Start the frontend:
```bash
npm start
```
The app will be available at `http://localhost:3000`.

---

## File Structure

```
backend/
├── server.py              # Original FastAPI + MongoDB version (preview/cloud)
├── server_flask.py        # Flask + SQLAlchemy version (local/MySQL)
├── schema.sql             # MySQL table creation queries
├── requirements.txt       # FastAPI dependencies
├── requirements_flask.txt # Flask dependencies
├── .env                   # Environment variables
└── uploads/               # Payment proof uploads

frontend/
├── src/
│   ├── App.js             # Routes & guards
│   ├── components/        # Layout, Sidebar, UI components
│   ├── contexts/          # AuthContext
│   ├── lib/               # API client (api.js)
│   └── pages/             # All page components
└── .env                   # Frontend env (REACT_APP_BACKEND_URL)
```

---

## Default Credentials
| Role   | Email             | Password  |
|--------|-------------------|-----------|
| Leader | admin@knots.com   | admin123  |
| Client | client@knots.com  | client123 |

---

## API Endpoints (same for both FastAPI and Flask versions)

### Auth
- `POST /api/auth/login` - Login
- `GET /api/auth/me` - Get current user
- `GET /api/auth/client-access` - Get client menu visibility
- `POST /api/auth/change-password` - Change password

### Users (Leader only)
- `GET /api/users`
- `POST /api/users`
- `POST /api/users/:id/reset-password`
- `DELETE /api/users/:id`

### Categories
- `GET /api/categories`
- `POST /api/categories` (Leader only)
- `PUT /api/categories/:id` (Leader only)
- `DELETE /api/categories/:id` (Leader only)

### Subcategories
- `GET /api/subcategories?category_id=...`
- `POST /api/subcategories` (Leader only)
- `PUT /api/subcategories/:id` (Leader only)
- `DELETE /api/subcategories/:id` (Leader only)

### Projects
- `GET /api/projects`
- `GET /api/projects/:id`
- `POST /api/projects` (Leader only)
- `PUT /api/projects/:id` (Leader only)
- `DELETE /api/projects/:id` (Leader only)
- `GET /api/projects/:id/export-pdf`

### Budget Items
- `GET /api/budget-items?project_id=...`
- `POST /api/budget-items`
- `PUT /api/budget-items/:id`
- `DELETE /api/budget-items/:id` (Leader only)

### Installments
- `GET /api/installments?budget_item_id=...`
- `POST /api/installments`
- `PUT /api/installments/:id`
- `POST /api/installments/:id/pay`
- `POST /api/installments/:id/upload-proof`
- `DELETE /api/installments/:id` (Leader only)
- `GET /api/payment-proof/:filename`

### Invitations
- `GET /api/invitations`
- `GET /api/invitations/:id`
- `POST /api/invitations` (Leader only)
- `PUT /api/invitations/:id` (Leader only)
- `DELETE /api/invitations/:id` (Leader only)

### RSVPs
- `GET /api/invitations/:id/rsvps`
- `POST /api/invitations/:id/rsvps`
- `PUT /api/rsvps/:id`
- `DELETE /api/rsvps/:id`
- `GET /api/rsvps/all` (Leader only)

### Logs (Leader only)
- `GET /api/logs/login`
- `GET /api/logs/system`

### Cron
- `GET /api/cron/reminders` (requires `X-Cron-Key` header)
