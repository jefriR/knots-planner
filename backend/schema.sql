-- ============================================================
-- Knots Wedding CRM - MySQL Database Schema
-- Run this script to create all required tables
-- ============================================================

CREATE DATABASE IF NOT EXISTS knots_wedding_crm CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE knots_wedding_crm;

-- ==================== USERS ====================
CREATE TABLE users (
    id VARCHAR(36) PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    full_name VARCHAR(255) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('leader', 'client') NOT NULL DEFAULT 'client',
    created_at VARCHAR(50) NOT NULL,
    INDEX idx_users_email (email),
    INDEX idx_users_role (role)
) ENGINE=InnoDB;

-- ==================== CATEGORIES ====================
CREATE TABLE categories (
    id VARCHAR(36) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT DEFAULT '',
    created_at VARCHAR(50) NOT NULL
) ENGINE=InnoDB;

-- ==================== SUBCATEGORIES ====================
CREATE TABLE subcategories (
    id VARCHAR(36) PRIMARY KEY,
    category_id VARCHAR(36) NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT DEFAULT '',
    created_at VARCHAR(50) NOT NULL,
    INDEX idx_subcategories_category (category_id),
    FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ==================== PROJECTS ====================
CREATE TABLE projects (
    id VARCHAR(36) PRIMARY KEY,
    bride_name VARCHAR(255) NOT NULL,
    groom_name VARCHAR(255) NOT NULL,
    bride_email VARCHAR(255) NOT NULL,
    groom_email VARCHAR(255) NOT NULL,
    wedding_date VARCHAR(50) NOT NULL,
    location VARCHAR(500) NOT NULL,
    target_budget DOUBLE NOT NULL DEFAULT 0,
    event_category VARCHAR(100) NOT NULL DEFAULT 'Wedding Planner',
    notes TEXT DEFAULT '',
    status INT NOT NULL DEFAULT 0 COMMENT '0=Active, 1=Finish, 2=Pending',
    created_at VARCHAR(50) NOT NULL,
    INDEX idx_projects_bride_email (bride_email),
    INDEX idx_projects_groom_email (groom_email),
    INDEX idx_projects_status (status)
) ENGINE=InnoDB;

-- ==================== BUDGET ITEMS ====================
CREATE TABLE budget_items (
    id VARCHAR(36) PRIMARY KEY,
    project_id VARCHAR(36) NOT NULL,
    category_id VARCHAR(36) NOT NULL,
    subcategory_id VARCHAR(36) DEFAULT '',
    item_name VARCHAR(255) NOT NULL,
    vendor_name VARCHAR(255) DEFAULT '',
    estimated_budget DOUBLE NOT NULL DEFAULT 0,
    realization DOUBLE NOT NULL DEFAULT 0,
    status VARCHAR(50) NOT NULL DEFAULT 'Screening',
    timeline_start VARCHAR(50) DEFAULT '',
    timeline_end VARCHAR(50) DEFAULT '',
    notes TEXT DEFAULT '',
    created_at VARCHAR(50) NOT NULL,
    INDEX idx_budget_items_project (project_id),
    INDEX idx_budget_items_category (category_id),
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ==================== INSTALLMENTS ====================
CREATE TABLE installments (
    id VARCHAR(36) PRIMARY KEY,
    budget_item_id VARCHAR(36) NOT NULL,
    amount DOUBLE NOT NULL DEFAULT 0,
    due_date VARCHAR(50) NOT NULL,
    status ENUM('Unpaid', 'Paid') NOT NULL DEFAULT 'Unpaid',
    description TEXT DEFAULT '',
    payment_proof VARCHAR(500) DEFAULT '',
    paid_at VARCHAR(50) DEFAULT '',
    created_at VARCHAR(50) NOT NULL,
    INDEX idx_installments_budget_item (budget_item_id),
    INDEX idx_installments_status (status),
    FOREIGN KEY (budget_item_id) REFERENCES budget_items(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ==================== INVITATION PROJECTS ====================
CREATE TABLE invitation_projects (
    id VARCHAR(36) PRIMARY KEY,
    bride_groom_name VARCHAR(255) NOT NULL,
    client_email VARCHAR(255) NOT NULL,
    sangjit_date VARCHAR(50) NOT NULL,
    sangjit_place VARCHAR(500) NOT NULL,
    target_pax INT NOT NULL DEFAULT 0,
    status INT NOT NULL DEFAULT 0 COMMENT '0=Active, 1=Finish, 2=Pending',
    created_at VARCHAR(50) NOT NULL,
    INDEX idx_invitation_client_email (client_email)
) ENGINE=InnoDB;

-- ==================== SANGJIT RSVPS ====================
CREATE TABLE sangjit_rsvps (
    id VARCHAR(36) PRIMARY KEY,
    invitation_id VARCHAR(36) NOT NULL,
    guest_name VARCHAR(255) NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'No Attendance',
    no_table INT NOT NULL DEFAULT 0,
    description TEXT DEFAULT '',
    submitted_at VARCHAR(50) NOT NULL,
    modify_by VARCHAR(255) DEFAULT '',
    modify_date VARCHAR(50) DEFAULT '',
    INDEX idx_rsvps_invitation (invitation_id),
    FOREIGN KEY (invitation_id) REFERENCES invitation_projects(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ==================== LOGIN LOGS ====================
CREATE TABLE login_logs (
    id VARCHAR(36) PRIMARY KEY,
    user_email VARCHAR(255) NOT NULL,
    timestamp VARCHAR(50) NOT NULL,
    ip_address VARCHAR(100) DEFAULT 'unknown',
    device_type VARCHAR(500) DEFAULT 'unknown',
    INDEX idx_login_logs_timestamp (timestamp)
) ENGINE=InnoDB;

-- ==================== SYSTEM LOGS ====================
CREATE TABLE system_logs (
    id VARCHAR(36) PRIMARY KEY,
    log_type VARCHAR(100) NOT NULL,
    message TEXT NOT NULL,
    details TEXT DEFAULT '',
    timestamp VARCHAR(50) NOT NULL,
    INDEX idx_system_logs_timestamp (timestamp),
    INDEX idx_system_logs_type (log_type)
) ENGINE=InnoDB;

-- ==================== SEED DATA ====================
-- Default leader account (password: admin123)
-- Password hash generated with bcrypt - you may need to regenerate on first run
-- The Flask app will auto-create these on startup if they don't exist
