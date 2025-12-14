# FaciReserve — AI Agent Instructions

This repo is a Django app for facility & equipment reservations (Holy Child). These instructions help AI coding agents be productive and consistent.

- **Big Picture**
  - Application built with Django + Channels (real-time notifications). Key app: `mysite/reservation`.
  - Frontend: server-rendered Django templates, some client JS under `mysite/static/js`.
  - WebSocket notifications live in `mysite/asgi.py` & `notifications.js`; `utils.create_notification` broadcasts messages.
  - Admin flow: custom admin dashboard (`/admin-dashboard`) is implemented in `reservations/admin_dashboard.html` — not Django builtin admin (URL `/admin/` is default Django admin).

- **Key Files & Components**
  - `mysite/reservation/views.py` — all view logic including admin approvals, reservation creation, and equipment endpoints:
    - `create_reservation` (POST) returns JSON `{ "reservation_id": <id> }`.
    - `equipment_reserve` (POST): link equipment to reservation; returns `{'ok': True, 'equipment_reservation_id': er.id}`.
    - `equipment_availability_api` (GET): `?start=&end=&equipment_id=` returns `availability` dictionary.
    - `admin_*` methods (approve/reject/clear/cancel/soft-delete) accept POST and return JSON on Ajax requests.
  - `mysite/reservation/models.py` — existing models (Facility, Equipment, Reservation, EquipmentReservation, Notification, ActivityLog). Do NOT alter fields or migrations.
  - `mysite/reservation/utils.py` — shared utilities (role checks, notifications, logging). Role detection uses Django Groups only.
  - Templates: `mysite/reservation/templates/reservation/*.html` — server views (admin and user); note how `data-*` attributes are used now for centralized JS event handling.
  - `mysite/static/js`: `common-actions.js`, `admin-actions.js`, `reservation.js`, `reservation-detail.js` — centralized client logic (modals, admin actions, reservation stepper). Use data-action delegation in templates, do not add inline `onclick`.

- **Role & Permission Conventions**
  - Strict role enforcement uses **Django Groups** only plus `is_superuser` bypass.
    - `GSO Admin` group → manages equipment with `equipment_type == 'gso'`.
    - `Computer Center Admin` group → manages `equipment_type == 'computer_center'`.
    - `Facility Admin` group → manages facilities and facility approvals.
  - Use `utils.is_gso_admin`, `is_computer_center_admin`, `is_facility_admin` to check permissions server-side. Do not add profile-based role checks.
  - All admin routes are guarded with `@user_passes_test(lambda u: u.is_staff)` and additional role checks inside views.

- **Frontend Patterns & Conventions**
  - No inline `onclick` or confirm() dialogs in templates. Use `data-action` attributes and the centralized `common-actions.js` + `admin-actions.js`/`reservation.js` files.
  - Modal flow uses `openActionModal`, `openDetailModal` (exposed via `CommonActions`). If a modal is needed, call `CommonActions.openActionModal(title, message, onConfirm)`, which returns JSON-friendly behavior.
  - Buttons in templates follow pattern: `<button data-action="approve-reservation" data-res-id="{{ res.id }}">Approve</button>`.
  - Delegated attachment: event listeners are on `data-action` attributes using `document.addEventListener('click', ...)` to avoid inline JS.
  - Equipment availability: front-end polls `/api/equipment/availability/` for real-time updates and shows suggested max if user input exceeds availability.

- **Admin Actions & Modal UX**
  - Centralize all admin approval actions in the Admin Dashboard (no use of Django’s builtin admin for approvals).
  - Admin modals (approve/reject/cancel/clear/soft-delete) use data-action attributes and confirm modals from `common-actions.js`.
  - Ajax endpoints return JSON; admin JS expects `{'ok': True}` for success or `{ 'error': 'blocked' , 'message': '...'} ` for blocked actions.

- **Reservation Flow**
  - Step 1: Facility + schedule — `create_reservation` POST, returns reservation ID.
  - Step 2: Equipment selection — uses `/api/equipment/availability/` for availability; `equipment_reserve` POST to attach equipment to the reservation.
  - Step 3: Review & submit — submit via modal confirm or redirect to `user_dashboard`.
  - Real-time: `reservation.js` polls availability every 15s while in step 2; front-end suggests max quantity when a user exceeds availability and uses `openActionModal` to notify users.

- **Dev & Debugging**
  - Run local server: `python -m venv .venv` (optional), `pip install -r requirements.txt`, then `python manage.py runserver`.
  - Channels/notifications: to test WebSockets, run an ASGI server if needed (e.g., `daphne mysite.asgi:application` or `python manage.py runserver` with channels set up).
  - Activity logging and notifications: `utils.log_activity` and `utils.create_notification` are used widely — use them to record actions or send real-time updates.
  - Test fixtures: use `python manage.py test_notification` (management command) to send a test notification; read README docs for details.

- **Developer Conventions**
  - DO NOT add or modify model fields or migrations — unit tests and DB state rely on these models.
  - Prefer server-rendered HTML + small JS for interactions — keep patterns consistent with current templates.
  - For role-based behaviors, check `utils.is_*` helpers rather than inspecting profiles or creating new assertions.
  - Keep REST-ish API semantics: JSON responses, `application/json` content for Ajax, status codes for errors.

- **Examples**
  - Approve reservation: In template: `<button data-action="approve-reservation" data-res-id="{{ res.id }}">Approve</button>`
    - `admin-actions.js` handles the action and calls `/reservation/<id>/approve-facility/`.
  - Add equipment to reservation: Template uses `<button data-action="add-equipment" data-eq-id="{id}" data-eq-name="{name}" data-available="{available}">Add</button>` and `reservation.js` reads the input value and calls `/equipment/<id>/reserve/`.

- **When Editing Code**
  - Preserve semantic behavior of API endpoints and JSON responses.
  - Move inline JS into `static/js/*` files; keep templates data-driven (`data-action` attributes only).
  - If adding UI state or scripts, follow the existing object `CommonActions` and `ReservationUI` exposure patterns.
  - Any new async control should update activity logs and send `create_notification` where users expect feedback.

- **If Unclear**
  - Ask the human reviewer to clarify role ownership boundaries (e.g., per-object Ownership vs. group-based for facility/equipment); current setup uses group-based scoping only.

- **Files to Inspect for Reference**
  - `mysite/reservation/views.py` — main view and API handlers
  - `mysite/reservation/utils.py` — role checks, notification helpers, log_activity
  - `mysite/reservation/templates/reservation/admin_dashboard.html` — admin UI & data-action patterns
  - `mysite/static/js/*` — `common-actions.js`, `admin-actions.js`, `reservation.js`, `reservation-detail.js`
  - `mysite/reservation/urls.py` — route names and endpoints

If you need to make changes, follow conventions above and ask for clarity when policies (e.g., group membership or additional permissions) are ambiguous.
