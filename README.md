# Feature Flag & Rollout Management Service

A multi-tenant feature flag and progressive delivery service built with **FastAPI**, **Async SQLAlchemy 2.0**, **PostgreSQL**, and **Alembic**.

Engineering teams use this platform to decouple **code deployment** from **feature release**—enabling gradual canary rollouts (`0%` to `100%`) using deterministic consistent hashing and instant production kill switches without redeploying application code.

---

## Screenshots

### Feature Flag Dashboard & Live SDK Simulator
![Feature Flag Dashboard](docs/dashboard.png)

### Workspace Admin & Invite Management
![Workspace Admin](docs/admin.png)

### Landing & Onboarding
![Landing Page](docs/front.png)
![Onboarding](docs/front2.png)

## Core Architecture & Engineering Highlights

### 1. Multi-Tenant Workspace Isolation
Every user belongs to an isolated **Workspace** (`Workspace` $\rightarrow$ `User` $\rightarrow$ `FeatureFlag`):
* **Onboarding:** Users either create a new workspace (automatically generating a unique 10-character `invite_code` and promoting the creator to `admin`) or join an existing team workspace via its invite code as a `member`.
* **Strict Tenant Scoping:** All database queries for listing, reading, modifying, and evaluating flags are filtered by `current_user.workspace_id` at the query layer, preventing cross-tenant data leakage.

### 2. Two-Layer Role-Based Access Control (RBAC)
Permissions are enforced across both workspace management and feature flag mutations:
* **Workspace Level:** Only workspace `admin` users can inspect workspace invite codes or delete the workspace; `member` users can view flags, create flags, evaluate flags, or leave the workspace.
* **Resource Level:** Updating toggles/rollout sliders (`PATCH`) or deleting flags (`DELETE`) is restricted to **either the flag's original creator (`owner`) or a workspace `admin`**.

### 3. Deterministic SHA-256 Rollout Engine
Gradual rollouts (`0%`–`100%`) use deterministic hashing rather than random number generation so a user never experiences a feature flickering on and off across page reloads or devices:

$$\text{bucket} = \text{int}\big(\text{SHA-256}(\texttt{"\{flag\_key\}:\{user\_id\}"}),\; 16\big) \bmod 100$$

1. **Master Kill Switch First:** If `is_enabled` is `False`, evaluation immediately short-circuits and returns `False` regardless of rollout percentage.
2. **Uniform Bucketing (`0–99`):** Combining `flag_key` and `user_id` ensures uniform distribution across the `0–99` bucket space while preventing correlation between different flags (being in the first 10% for `ai-chatbot` does not put a user in the first 10% for `dark-mode`).
3. **Monotonic Expansion:** Increasing a flag from `20%` to `50%` retains every user in buckets `0–19` and cleanly adds buckets `20–49`.

### 4. Decoupled REST API + Interactive Dashboard
* **Backend:** Pure JSON REST API secured with OAuth2 password flow and JWT bearer tokens (`PyJWT` + `pwdlib` Argon2 password hashing).
* **Frontend:** Lightweight Jinja2 + vanilla JavaScript UI featuring instant master toggle switches, live rollout sliders, workspace onboarding/management, and a built-in **SDK Evaluate Simulator** to test `user_id` bucket assignments in real time.

---

## Tech Stack

* **Framework:** FastAPI (Python 3.12+)
* **Database & ORM:** PostgreSQL, SQLAlchemy 2.0 (`AsyncSession`, `asyncpg`), Alembic migrations
* **Validation & Auth:** Pydantic v2, `PyJWT`, `pwdlib` (Argon2)
* **Frontend:** Jinja2 templates, HTML5, CSS3, Fetch API
* **Tooling:** `uv` package manager

---

## API Reference

| Method | Endpoint | Auth / Role | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/users` | Public | Register a new user account |
| `POST` | `/api/users/token` | Public | Authenticate and receive a JWT access token |
| `POST` | `/api/workspace/create` | Authenticated | Create a workspace and promote caller to `admin` |
| `POST` | `/api/workspace/join` | Authenticated | Join an existing workspace via 10-char `invite_code` |
| `GET` | `/api/workspace/{id}` | Workspace `admin` | Retrieve workspace metadata and invite code |
| `POST` | `/api/workspace/quit` | Workspace `member` | Leave current workspace |
| `DELETE` | `/api/workspace/{id}` | Workspace `admin` | Delete workspace |
| `GET` | `/api/posts` | Workspace Member | List all feature flags in the caller's workspace |
| `POST` | `/api/posts` | Workspace Member | Create a new feature flag (`key`, `is_enabled`, `rollout_percentage`) |
| `PATCH` | `/api/posts/{id}` | Flag Owner or `admin` | Toggle master kill switch or adjust rollout percentage |
| `DELETE` | `/api/posts/{id}` | Flag Owner or `admin` | Delete a feature flag |
| `GET` | `/api/posts/evaluate/{flag_key}` | Workspace Member | Evaluate whether `?user_id=<id>` receives the feature |

Interactive Swagger documentation is available at `/docs` when the server is running.

---

## Local Setup

### 1. Clone the Repository

git clone [https://github.com/](https://github.com/)<your-username>/<your-repo-name>.git
cd <your-repo-name>`

### 2. Install Dependencies

uv sync

### 3. Configure Environment Variables

DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/feat
SECRET_KEY=replace-with-a-secure-random-hex-string
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60

### 4. Run Database Migrations

uv run alembic upgrade head

### 5. Start the Development Server

uv run fastapi dev src/project/__init__.py
