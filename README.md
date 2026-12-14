# Feature Flag & Rollout Service

A FastAPI and PostgreSQL service for toggling application features in real time and managing gradual percentage-based rollouts (`0–100%`) without redeploying code. Built with async SQLAlchemy, JWT authentication, and a Jinja2 admin dashboard.

## Why This Exists

Deploying new features directly to 100% of users creates unnecessary release risk. This service decouples feature release from code deployment by exposing a JWT-protected REST API and server-rendered control panel to enable, disable, or gradually roll out flags per account.

## Quick Start

1. **Clone and enter the project:**
   ```bash
   git clone [https://github.com/](https://github.com/)<your-username>/<your-repo-name>.git
   cd <your-repo-name>
   ```

2. **Create a virtual environment and install dependencies:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Set environment variables in `.env`:**
   ```env
   DATABASE_URL=postgresql+asyncpg://postgres:password@localhost:5432/feature_flags_db
   SECRET_KEY=replace-with-a-long-random-secret
   ALGORITHM=HS256
   ACCESS_TOKEN_EXPIRE_MINUTES=30
   ```

4. **Start the server:**
   ```bash
   uvicorn main:app --reload
   ```

Open `http://127.0.0.1:8000` for the admin dashboard or `http://127.0.0.1:8000/docs` for the interactive OpenAPI specification.

## Usage Example

### 1. Authenticate to obtain a JWT token
```bash
curl -X POST [http://127.0.0.1:8000/api/users/login](http://127.0.0.1:8000/api/users/login) \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=engineer@example.com&password=yourpassword"
```

### 2. Create a feature flag
```bash
curl -X POST [http://127.0.0.1:8000/api/flags](http://127.0.0.1:8000/api/flags) \
  -H "Authorization: Bearer <YOUR_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "flag_key": "enable_new_checkout",
    "description": "Gradual rollout for redesigned checkout flow",
    "is_enabled": true,
    "rollout_percentage": 25
  }'
```

### 3. Flip a flag in one request
```bash
curl -X PATCH [http://127.0.0.1:8000/api/flags/1/toggle](http://127.0.0.1:8000/api/flags/1/toggle) \
  -H "Authorization: Bearer <YOUR_TOKEN>"
```

Example response:
```json
{
  "id": 1,
  "flag_key": "enable_new_checkout",
  "description": "Gradual rollout for redesigned checkout flow",
  "is_enabled": false,
  "rollout_percentage": 25,
  "user_id": 1
}
```

## Architecture & Scope

* **Database (`PostgreSQL` + `SQLAlchemy 2.0 Async`):** Two relational tables (`users` and `feature_flags`) where each flag is strictly scoped to its owning `user_id`.
* **Validation (`Pydantic v2`):** Enforces flag key length constraints and bounds `rollout_percentage` between `0` and `100`.
* **Authorization (`JWT`):** Only the flag owner can read, update, toggle, or delete their flags; unauthorized requests return `403 Forbidden`.
* **Full API Reference:** Auto-generated at `/docs` (Swagger UI) and `/redoc` when the server is running.

### Planned V2 Roadmap
* [ ] **Multi-Tenant Workspaces:** Introduce a `workspaces` table so multiple engineers in the same organization share flag visibility.
* [ ] **Two-Layer RBAC:** Allow workspace `admin` users to override flags while restricting `member` users to flags they created.
* [ ] **SDK Evaluation Endpoint:** Add `GET /api/evaluate/{flag_key}` for deterministic rollout bucket checks.

## License

MIT