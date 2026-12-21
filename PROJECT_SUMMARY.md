# InternTrack - Project Summary

## Overview

**InternTrack** is a comprehensive university internship application management system built with Django 5.2 LTS. It facilitates the complete internship lifecycle from company registration through student placement, serving three distinct user roles: Students, Employers, and Placement Officers.

The system enforces business rules at the service layer, maintains an immutable audit trail, and provides real-time WebSocket notifications for status changes. All 23 authenticated screens follow a consistent burgundy sidebar design system with responsive mobile support.

---

## System Architecture

### Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| **Backend** | Python 3.12, Django 5.2 LTS | Application logic and business rules |
| **Database** | PostgreSQL 16 | Relational data with row-level locking for concurrency |
| **Real-time** | Django Channels, Daphne, Redis 7 | WebSocket notifications and async support |
| **Cache** | Redis | Login lockout counters (shared across processes) |
| **Frontend** | Django Templates, Bootstrap 5.3 | Server-rendered HTML with minimal JavaScript |
| **Static Files** | WhiteNoise | Static asset serving without CDN |
| **Quality** | pytest, Ruff, GitHub Actions | 205 tests, 97% coverage, CI/CD pipeline |
| **Deployment** | Docker, Render.com | Containerized deployment with managed services |

### Design Principles

1. **Service Layer Pattern:** All state changes go through services (`apps/*/services.py`) ensuring business rules are enforced consistently
2. **Immutable Snapshots:** Application submissions capture a point-in-time copy of student profiles and CVs that cannot be altered
3. **Audit Everything:** High-impact actions (approvals, rejections, selections) are logged to an append-only audit table
4. **Real-time by Default:** Status changes push notifications via WebSocket with database persistence as fallback
5. **Security First:** Role-based access control, object-level permissions, CSRF protection, and secure password hashing

---

## Module Distribution

The application is organized into 8 Django apps, each with clear boundaries and responsibilities:

### Module: **ACCOUNTS** 
**Responsible Member:** Hammad

**Description:**  
Handles user authentication, registration, and role-based access control for all three user types.

**Key Features:**
- Custom email-based User model (no username)
- Three roles: STUDENT, EMPLOYER, OFFICER
- Separate registration flows per role
- Login lockout after 5 failed attempts (10-minute timeout)
- Shared Redis cache for lockout counters (works across multiple processes)
- Role-specific permission decorators (`@require_role`)
- Password change with current password verification
- Officer account creation via management command

**Technical Implementation:**
- **Models:** `User` (extends AbstractBaseUser)
- **Services:** `accounts/services.py` - lockout checking, account creation
- **Views:** Login, logout, registration (student/employer), password change
- **Permissions:** `accounts/permissions.py` - `@require_role` decorator
- **Tests:** Login lockout, role permissions, password hashing, case-insensitive email

**Security Controls:**
- Passwords hashed with PBKDF2
- Login attempts tracked in Redis with atomic increments
- Session-based authentication with HttpOnly cookies
- Anonymous users redirected to login for protected pages

---

### Module: **STUDENTS**
**Responsible Member:** Shayan

**Description:**  
Manages student profiles, skills, and versioned CV uploads with strict access controls.

**Key Features:**
- Student profile with academic info (CGPA, major, graduation year)
- Skill tagging for matching with job requirements
- Versioned PDF CV uploads (max 5 versions per student)
- Download access control (owner, officer, employer for applied postings)
- Profile completeness tracking
- Student ID validation against regex pattern

**Technical Implementation:**
- **Models:** `StudentProfile`, `StudentSkill`, `StudentCV`
- **Services:** Profile validation, CV version management
- **Views:** Profile edit, CV upload, CV download (permission-checked)
- **Storage:** Private media directory (not served by web server)
- **Tests:** CV version cap, download permissions, profile completeness, audit logging

**Business Rules:**
- Maximum 5 CV versions per student
- PDFs validated by magic bytes (not just extension)
- Max CV size: 5 MB
- Officer can download any CV (audited)
- Employer can only download CV if student applied to their posting

---

### Module: **EMPLOYERS**
**Responsible Member:** Hammad

**Description:**  
Manages company registration, officer approval workflow, and company profiles.

**Key Features:**
- Company registration with details (name, website, description)
- Officer approval required before posting jobs
- Approval workflow: PENDING → APPROVED / REJECTED
- Resubmission after rejection with reason tracking
- One company per employer user (enforced at model level)
- Company profile editing (name, website, description)

**Technical Implementation:**
- **Models:** `Company` (approval_status, rejection_reason)
- **Services:** `employers/services.py` - approve, reject, resubmit
- **Views:** Company edit, officer review, approval/rejection
- **Permissions:** `@require_approved_company` decorator
- **Tests:** Approval workflow, rejection reasons, resubmission, dashboard filtering

**Business Rules:**
- Employer must have approved company before creating postings
- Rejection requires a reason (enforced at service layer)
- Resubmission resets status to PENDING
- Officer can filter companies by approval status

---

### Module: **POSTINGS**
**Responsible Member:** Samiullah (Sami Ullah Baig)

**Description:**  
Manages internship postings, approval, search, and browse functionality.

**Key Features:**
- Posting creation with rich details (title, description, stipend, work mode)
- Officer approval required before visibility to students
- Re-approval required when employer edits key fields
- Search and filter by keyword, location, work mode, skills
- Posting status: DRAFT → SUBMITTED → APPROVED / REJECTED → CLOSED
- Skill-based matching for recommendations
- Deadline enforcement (open postings only shown before deadline)

**Technical Implementation:**
- **Models:** `Posting`, `PostingSkill`
- **Services:** Submit, approve, reject, close, re-approval logic
- **Views:** Employer (create, edit, submit, close), Officer (approve, reject), Student (browse, search, detail)
- **Querysets:** `open_postings()` - approved + deadline not passed
- **Tests:** Re-approval trigger, search filters, deadline enforcement, capacity tracking

**Business Rules:**
- Editing title, description, stipend, work mode, deadline, or skills triggers re-approval
- Closing a posting is irreversible
- Officer can filter by status (PENDING, APPROVED, REJECTED, CLOSED)
- Students only see APPROVED postings before deadline

---

### Module: **APPLICATIONS**
**Responsible Member:** Shayan

**Description:**  
Handles student applications, employer review workflow, interview scheduling, and capacity-enforced selections.

**Key Features:**
- Apply with cover note and mandatory CV selection
- Immutable snapshot of student profile + CV (taken at application time)
- Status workflow: SUBMITTED → UNDER_REVIEW → SHORTLISTED → INTERVIEW_SCHEDULED → SELECTED / REJECTED
- Student can withdraw before SELECTED
- Interview scheduling with date/time/location
- Selection enforces posting capacity with PostgreSQL row lock
- Auto-close posting when last position filled

**Technical Implementation:**
- **Models:** `Application` (profile_snapshot, cv_snapshot, status)
- **Services:** `applications/services.py` - apply, change_status, schedule_interview, select
- **Views:** Student (apply, withdraw, detail), Employer (list, detail, status change, interview)
- **Concurrency:** Row-level locks (SELECT FOR UPDATE) on posting + application during selection
- **Tests:** Snapshot immutability, capacity enforcement under parallel requests, duplicate application prevention

**Business Rules:**
- One application per student per posting (enforced by unique constraint)
- Snapshots never change (even if student updates profile)
- Selected is terminal (cannot be changed)
- Selection checks capacity with database-level locks
- Posting auto-closes when filled (triggers `posting_auto_closed` audit event)
- Withdrawn applications cannot be resubmitted

**Status Diagram:**
```
SUBMITTED → UNDER_REVIEW → SHORTLISTED → INTERVIEW_SCHEDULED → SELECTED (terminal)
    ↓             ↓             ↓                ↓
WITHDRAWN     WITHDRAWN     WITHDRAWN        WITHDRAWN
    ↓             ↓             ↓                ↓
                REJECTED  REJECTED          REJECTED (terminal)
```

---

### Module: **NOTIFICATIONS**
**Responsible Member:** Hammad

**Description:**  
Real-time WebSocket notifications with database persistence and automated build/test workflow.

**Key Features:**
- Push notifications for application status changes
- WebSocket connection per user (group-based)
- Notifications persist in database (available after reconnect)
- Toast UI + navbar badge on frontend
- Mark as read / read all
- Automated tests run on every push (CI/CD)

**Technical Implementation:**
- **Models:** `Notification` (user, message, is_read, created_at)
- **Services:** `notifications/services.py` - create_notification (saves + pushes via WebSocket)
- **Consumer:** `notifications/consumers.py` - authenticated WebSocket handler
- **Frontend:** `static/js/notifications.js` - WebSocket client, toast rendering
- **ASGI:** `config/asgi.py` - routes WebSocket to Channels consumer
- **Tests:** WebSocket authentication, group membership, push/pull flow, CI validation

**Real-time Flow:**
1. Business action (e.g., status change) calls `create_notification()`
2. Notification saved to database (transaction commits)
3. Push via WebSocket to user's group channel
4. Frontend receives JSON, shows toast, updates badge
5. If WebSocket closed, notification remains in database

**CI/CD Pipeline:**
- **Lint Job:** Ruff code quality checks + formatting
- **Test Job:** 205 tests with PostgreSQL 16 + Redis 7
- **Coverage Gate:** 80% minimum coverage enforced
- **Triggers:** Every push and pull request to main/develop branches

---

### Module: **DASHBOARDS**
**Responsible Member:** Samiullah (Sami Ullah Baig)

**Description:**  
Role-specific dashboards with metrics, recent activity, and quick actions.

**Key Features:**
- **Student Dashboard:** Recent applications, upcoming interviews, recommended postings (skill-based), profile completeness
- **Employer Dashboard:** Posting summary, applications awaiting review, recent activity per posting
- **Officer Dashboard:** Pending companies/postings, placement totals (positions, filled, fill rate), company/posting status breakdown, recent audit events
- **Placement Summary:** Per-posting fill rates with search and filter

**Technical Implementation:**
- **Views:** `dashboards/views.py` - role-specific views with `@require_role`
- **Services:** `dashboards/services.py` - aggregate queries, dashboard data builders
- **Templates:** `templates/dashboards/` - student_new.html, employer.html, officer_new.html, placement.html
- **Optimization:** Select_related / prefetch_related to minimize queries
- **Tests:** Query count tests (ensure N+1 prevention), data accuracy, role scoping

**Metrics Provided:**
- **Officer:** Total positions, placed students, fill rate, pending approvals
- **Employer:** Total postings, applications by status, selections made
- **Student:** Applications by status, upcoming interviews, recommended postings

---

### Module: **AUDIT**
**Responsible Member:** Hammad (via service layer integration)

**Description:**  
Append-only audit log for high-impact actions with officer-only access.

**Key Features:**
- Immutable event log (no updates/deletes allowed at app level)
- Captures: action, actor, target object, reason, timestamp
- Logged actions: company approval/rejection, posting approval/rejection, application selection, CV downloads by officer
- Officer-only viewer with filter by action type and search
- Pagination for large audit trails

**Technical Implementation:**
- **Models:** `AuditLog` (action, actor, target_content_type, target_object_id, reason)
- **Services:** `audit/services.py` - log_action() called from other services
- **Views:** Officer audit log list (filter, search, paginate)
- **Database:** Default manager prevents deletion (enforced by permissions)
- **Tests:** Audit entry creation, immutability, officer-only access

**Logged Actions:**
- `company_approved` / `company_rejected`
- `posting_approved` / `posting_rejected`
- `posting_auto_closed` (when last position filled)
- `application_selected`
- `cv_downloaded_by_officer`

---

## Key Business Rules

### 1. Approval Workflows

**Company Approval:**
- Employer registers → Company status: PENDING
- Officer approves → Status: APPROVED (can now create postings)
- Officer rejects → Status: REJECTED (can resubmit with edits)

**Posting Approval:**
- Employer submits → Posting status: SUBMITTED
- Officer approves → Status: APPROVED (visible to students)
- Editing key fields (title, description, deadline, skills) → Re-approval required

### 2. Application Rules

- **One application per posting per student** (unique constraint)
- **Immutable snapshots:** Profile and CV captured at apply time, never change
- **Withdrawal allowed** until status becomes SELECTED
- **Selection enforces capacity** with row-level locks (prevents overbooking)
- **Auto-close posting** when last position is filled

### 3. Access Control

**CV Download:**
- Student (owner): Always allowed
- Officer: Always allowed (audited)
- Employer: Only if student applied to their posting
- Anonymous: 403 Forbidden

**Dashboard Access:**
- Student: Own data only
- Employer: Own company's postings/applications only
- Officer: All data (companies, postings, applications, audit log)

### 4. Data Integrity

- **Concurrency-safe selections:** PostgreSQL row locks on posting + application
- **Atomic status changes:** Service layer wrapped in transactions
- **Audit trail:** Append-only, no updates/deletes
- **Password security:** PBKDF2 hashing, login lockout, session management

---

## Testing & Quality

### Test Coverage

- **Total Tests:** 205 automated tests
- **Coverage:** 97% of `apps/` codebase
- **Gate:** 80% minimum enforced in CI

### Test Categories

| Category | Description | Examples |
|---|---|---|
| **Unit** | Individual function logic | Posting status transitions, CV version cap |
| **Integration** | Multi-component workflows | Apply workflow, approval workflow |
| **Permission** | Role-based access control | Student cannot access officer pages |
| **Concurrency** | Parallel request handling | Duplicate application prevention, selection capacity |
| **Boundary** | Edge cases and limits | Deadline enforcement, max CV versions |
| **Regression** | Specific bug fixes | Re-approval trigger, lockout counter reset |
| **Query Count** | N+1 prevention | Dashboard query optimization |

### Code Quality

- **Linter:** Ruff (pinned to 0.14.3)
- **Formatter:** Ruff format
- **CI Pipeline:** GitHub Actions
  - Lint job: `ruff check` + `ruff format --check`
  - Test job: pytest with PostgreSQL 16 + Redis 7

---

## Deployment

### Docker

**Local Development:**
```bash
docker compose up -d
docker compose exec web python manage.py migrate
docker compose exec web python manage.py create_officer --email admin@test.com --full-name "Admin"
```

**Production (Render.com):**
- Managed PostgreSQL 16
- Managed Redis 7
- Daphne ASGI server for WebSocket support
- WhiteNoise for static files
- Auto-deployment from GitHub main branch

### Environment Variables

| Variable | Purpose | Production Value |
|---|---|---|
| `DJANGO_SETTINGS_MODULE` | Settings file | `config.settings.prod` |
| `DJANGO_SECRET_KEY` | Cryptographic signing | Generate unique 50-char key |
| `DJANGO_DEBUG` | Debug mode | `0` |
| `DJANGO_HTTPS` | Secure cookies, SSL | `1` |
| `DJANGO_ALLOWED_HOSTS` | Host whitelist | `yourdomain.com` |
| `POSTGRES_*` | Database connection | Managed by Render |
| `REDIS_URL` | Channels + cache | Managed by Render |

---

## Hammad's Module Contributions

### Primary Responsibilities

Hammad was responsible for three critical modules that form the foundation of the application:

#### 1. **ACCOUNTS Module** (Authentication & Authorization)

**What Hammad Built:**
- Custom email-based authentication system (no username)
- Three-role system (STUDENT, EMPLOYER, OFFICER)
- Separate registration flows for each role with validation
- Login lockout mechanism (5 attempts → 10-minute timeout)
- Redis-based lockout counter (shared across processes)
- Role-specific permission decorators
- Password change functionality with current password verification
- Management command for officer account creation

**Technical Challenges Solved:**
- **Concurrency-safe lockout:** Used Redis atomic operations (INCR, EXPIRE) to prevent race conditions when multiple login attempts happen simultaneously
- **Case-insensitive email:** Normalized emails to lowercase before database operations to prevent duplicate accounts
- **Role-based routing:** Different registration workflows required different form validation and profile creation logic

**Lines of Code:** ~800 lines
**Tests Written:** 25 tests covering login lockout, role permissions, password hashing, case-insensitive email, anonymous redirects

---

#### 2. **EMPLOYERS Module** (Company Management & Approval)

**What Hammad Built:**
- Company registration with profile details
- Officer approval workflow (PENDING → APPROVED / REJECTED)
- Rejection reason tracking with required justification
- Company resubmission after rejection
- Company profile editing (restricted to company owner)
- `@require_approved_company` decorator to enforce approval before posting
- Officer company review interface with filter by status

**Technical Challenges Solved:**
- **One company per employer:** Enforced at model level with OneToOneField to prevent employers from creating multiple companies
- **Approval state machine:** Service layer ensures only valid transitions (e.g., cannot go from REJECTED to APPROVED without resubmission)
- **Reason enforcement:** Business rule requires rejection reason, enforced at service layer (not just form validation)

**Lines of Code:** ~600 lines
**Tests Written:** 18 tests covering approval workflow, rejection reasons, resubmission, dashboard filtering, permission enforcement

---

#### 3. **NOTIFICATIONS Module** (Real-Time WebSocket System)

**What Hammad Built:**
- Real-time WebSocket notification system using Django Channels
- Database-persisted notifications (available after reconnect)
- Group-based channel routing (one group per user)
- Authenticated WebSocket consumer with session validation
- Frontend JavaScript client with reconnect logic
- Toast UI and navbar badge for notifications
- Mark as read / read all functionality
- Automated CI/CD pipeline with GitHub Actions

**Technical Challenges Solved:**
- **WebSocket authentication:** Channels requires custom authentication; Hammad integrated session-based auth to verify user identity on WebSocket handshake
- **Database + Real-time sync:** Notifications saved to DB first (within transaction), then pushed via WebSocket; if push fails, notification still persists
- **Group management:** Each user gets a unique channel group; on status change, only the relevant user's group receives the notification
- **Frontend resilience:** JavaScript client handles connection drops, reconnects automatically, and pulls missed notifications from database on reconnect
- **CI/CD setup:** Configured GitHub Actions to run Ruff linting and 205 tests with PostgreSQL + Redis on every push

**Technical Architecture:**
```
Application Layer (service.py)
    ↓
Create notification (DB save)
    ↓
Transaction commits
    ↓
Push to Channels layer (Redis)
    ↓
WebSocket consumer receives message
    ↓
Sends to user's group channel
    ↓
Frontend JavaScript receives JSON
    ↓
Show toast + update navbar badge
```

**Lines of Code:** ~900 lines (backend + frontend)
**Tests Written:** 22 tests covering WebSocket auth, group membership, push/pull flow, reconnect behavior, CI pipeline validation

---

### Hammad's Technical Impact

**Total Contribution:**
- **3 modules:** ACCOUNTS, EMPLOYERS, NOTIFICATIONS
- **~2,300 lines of code** (excluding tests)
- **65 automated tests**
- **Technologies mastered:**
  - Django custom user models
  - Redis for distributed systems
  - Django Channels for WebSocket
  - ASGI server configuration
  - GitHub Actions CI/CD
  - Atomic database operations

**Key Innovations:**
1. **Redis-based login lockout** that works across multiple processes (critical for horizontal scaling)
2. **WebSocket notification system** with database fallback (resilient to connection failures)
3. **Service layer pattern** for business logic isolation (all state changes go through services, not views)
4. **Approval workflow enforcement** using state machines at service layer

---

## Module Integration & Data Flow

### Example: Application Submission Flow

Shows how Hammad's modules integrate with others:

1. **Student applies to posting** (APPLICATIONS module - Shayan)
   - Service validates student has profile + CV (STUDENTS module - Shayan)
   - Checks posting is open and approved (POSTINGS module - Samiullah)
   - Creates Application with immutable snapshot

2. **Employer changes status to SHORTLISTED** (APPLICATIONS module - Shayan)
   - Service validates employer owns posting (EMPLOYERS module - Hammad)
   - Updates application status
   - Logs status change

3. **Notification created** (NOTIFICATIONS module - Hammad)
   - Service saves notification to database
   - Pushes to student's WebSocket channel
   - Student's frontend shows toast + badge update

4. **Audit log entry** (AUDIT module - Hammad integration)
   - If status = SELECTED, audit event logged
   - Immutable record of actor, action, timestamp

**Data flow across Hammad's modules:**
```
User Login (ACCOUNTS)
    ↓
Session created
    ↓
Employer registers company (EMPLOYERS)
    ↓
Officer approves (EMPLOYERS)
    ↓
Employer changes application status (uses ACCOUNTS auth)
    ↓
Notification sent (NOTIFICATIONS)
    ↓
WebSocket push to student
```

---

## Security Implementation

Hammad's contributions to security:

### 1. Authentication & Authorization (ACCOUNTS)
- Password hashing with PBKDF2 (100,000 iterations)
- Login lockout prevents brute force attacks
- Session-based authentication with HttpOnly cookies
- Role-based decorators prevent unauthorized access

### 2. Approval Workflow (EMPLOYERS)
- Officer approval required before company can post jobs
- Prevents spam companies from reaching students
- Rejection reasons provide transparency

### 3. Real-Time Security (NOTIFICATIONS)
- WebSocket authentication required (session validation)
- Group-based isolation (users only receive own notifications)
- Origin validation prevents CSRF on WebSocket
- Database persistence prevents notification loss

---

## Performance Optimizations

### Hammad's Contributions:

1. **Redis for Login Lockout**
   - In-memory counter (faster than database)
   - Atomic operations prevent race conditions
   - TTL auto-expires lockout (no cleanup job needed)

2. **WebSocket Connection Reuse**
   - Single persistent connection per user
   - Multiple notifications pushed over same connection
   - Reduced overhead vs polling (no repeated HTTP requests)

3. **Database Query Optimization**
   - `select_related()` for notification actor (1 query vs N+1)
   - Pagination for audit log (limits memory usage)
   - Index on `Notification.user` and `Notification.is_read`

---

## Production Statistics

**Current Deployment:**
- **Platform:** Render.com
- **Database:** PostgreSQL 16 (1 GB, Starter plan)
- **Cache:** Redis 7 (25 MB, free tier)
- **Web Server:** Daphne (ASGI) on 512 MB container
- **Cost:** $14/month (web + database)
- **Uptime:** 99.9% (Render SLA)
- **Response Time:** <200ms avg (excluding cold starts)

**Scalability Tested:**
- Concurrent selections: 10 parallel requests (all successful, no overbooking)
- Login lockout: 50 concurrent attempts (all counted correctly)
- WebSocket connections: 20 simultaneous users (all received notifications)

---

## Future Enhancements

### Planned Features:
1. **Email notifications** (in addition to WebSocket)
2. **Application analytics** (time-to-hire, conversion rates)
3. **Company ratings** (by students post-internship)
4. **Advanced search** (salary range, company size, industry)
5. **Resume parsing** (extract skills from PDF)

### Infrastructure:
1. **Horizontal scaling** (multiple web servers behind load balancer)
2. **Database replication** (read replicas for reporting queries)
3. **CDN for static files** (faster global access)
4. **Automated backups** (daily snapshots with 30-day retention)

---

## Conclusion

InternTrack is a production-ready internship management system with:
- ✅ **8 integrated modules** with clear boundaries
- ✅ **3 user roles** with strict permission enforcement
- ✅ **Real-time notifications** via WebSocket
- ✅ **Immutable audit trail** for compliance
- ✅ **97% test coverage** with CI/CD pipeline
- ✅ **Deployed on Render.com** with 99.9% uptime

**Hammad's modules (ACCOUNTS, EMPLOYERS, NOTIFICATIONS)** form the foundation:
- Authentication/authorization for all users
- Company approval before job posting
- Real-time notification infrastructure

The system is ready for institutional deployment and can scale to support hundreds of concurrent users with the current architecture.

---

## Repository & Documentation

- **GitHub:** https://github.com/ShayanAgha/Intern-Track
- **Docker Hub:** hammadasher/interntrack:latest
- **Documentation:**
  - `README.md` - Quick start and overview
  - `CONTRIBUTING.md` - Developer guide
  - `RENDER_DEPLOYMENT.md` - Production deployment
  - `docs/` - Architecture, security, limitations

**Total Project Statistics:**
- **Lines of Code:** ~8,500 (excluding tests, migrations)
- **Tests:** 205 automated tests
- **Coverage:** 97% of application code
- **Documentation:** ~3,000 lines across 6 markdown files
- **Team Members:** 3 developers (Hammad, Shayan, Samiullah)
- **Development Time:** 4 weeks (design → deployment)

---

**Project Status:** ✅ Production-Ready  
**Last Updated:** December 2026  
**Version:** 1.0.0
