# Optimos Backend API

A robust FastAPI backend for a SaaS application with authentication, user management, and scalable architecture.

## 🚀 Features

- **FastAPI Framework** - High-performance async API
- **JWT Authentication** - Secure token-based auth
- **User Management** - Registration, login, and profile management
- **Modular Architecture** - Organized by feature domains
- **Type Safety** - Pydantic models for request/response validation
- **CORS Enabled** - Ready for frontend integration
- **Environment Configuration** - Easy configuration via .env files

## 📁 Project Structure

```
Optimos-BE/
├── app/
│   ├── api/routes/          # API endpoints
│   ├── auth/                # Authentication logic
│   ├── core/                # Configuration & security
│   ├── services/            # Business logic layer
│   ├── schemas/             # Pydantic models
│   ├── models/              # Database models
│   └── db/                  # Database configuration
├── main.py                  # Application entry point
├── requirements.txt         # Python dependencies
└── .env.example            # Environment variables template
```

## 🛠️ Tech Stack

- **FastAPI** - Modern web framework
- **Pydantic** - Data validation
- **Python-Jose** - JWT token handling
- **Passlib** - Password hashing
- **Uvicorn** - ASGI server

## ⚡ Quick Start

### Prerequisites

- Python 3.12+
- pip

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/ScouseExplorer/Optimos-BE.git
   cd Optimos-BE
   ```

2. **Create virtual environment**
   ```bash
   python -m venv .venv
   .venv\Scripts\Activate.ps1  # Windows
   source .venv/bin/activate    # Linux/Mac
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env and update SECRET_KEY and other settings
   ```

5. **Run the server**
   ```bash
   alembic upgrade head
   python main.py
   ```
   Or with uvicorn directly:
   ```bash
   alembic upgrade head
   uvicorn app.main:app --reload
   ```

The API will be available at `http://localhost:8000`

## 🐳 Docker Compose (API + PostgreSQL + Redis)

Run the full local stack with Docker Compose:

```bash
docker compose up --build -d
```

View logs:

```bash
docker compose logs -f api
```

Stop the stack:

```bash
docker compose down
```

For Compose, the API is configured to use internal PostgreSQL and Redis services via:

- `DATABASE_URL=postgresql://postgres:postgres@postgres:5432/optimos`
- `POSTGRES_DB=optimos`
- `POSTGRES_USER=postgres`
- `POSTGRES_PASSWORD=postgres`

- `REDIS_ENABLED=true`
- `REDIS_URL=redis://redis:6379/0`

Redis is **required** when `ENVIRONMENT` is `production`/`prod`/`staging`: startup fails if `REDIS_ENABLED=false` or Redis is unreachable, so rate limits and token revocation are always shared across instances. In other environments the app logs a warning and falls back to per-process in-memory storage. `/health/ready` reports `redis: false` in prod-like environments if Redis isn't in use.
You can still run without Docker using the existing Python workflow.

## 📚 API Documentation

Once the server is running, visit:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 🔐 API Endpoints

### Authentication
- `POST /api/auth/register` - Register new user
- `POST /api/auth/login` - Login and get JWT token
- `POST /api/auth/email-verification/request` - Request an email verification link
- `POST /api/auth/email-verification/confirm` - Verify an email using `{ "token": "..." }`
- `POST /api/auth/password-reset/request` - Request a password reset link
- `POST /api/auth/password-reset/confirm` - Set a new password using `{ "token": "...", "password": "..." }`

New accounts remain inactive until the email address is verified. Password reset and verification links are single-use, expire after the configured lifetime, and are sent through Resend. Configure `RESEND_API_KEY`, `EMAIL_FROM` (a sender verified with Resend), and `FRONTEND_URL` (the frontend origin that handles `/verify-email` and `/reset-password`) before launch. Production/staging startup fails if email delivery is not configured or `FRONTEND_URL` is not a public HTTPS origin. Password reset invalidates existing login and refresh tokens.

### Users
- `GET /api/users/me` - Get current user profile (protected)
- `GET /api/users/{user_id}` - Get user by ID (protected)

### Health
- `GET /` - Welcome message
- `GET /health` - Health check endpoint

## 🔑 Environment Variables

Create a `.env` file based on `.env.example`:

```env
PROJECT_NAME=Optimos API
ENVIRONMENT=development
SECRET_KEY=your-super-secret-key-change-this
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
RESEND_API_KEY=re_...
EMAIL_FROM=Optimos <noreply@your-domain.example>
FRONTEND_URL=https://app.your-domain.example
DATABASE_URL=postgresql://postgres:postgres@localhost:5433/optimos
REDIS_ENABLED=true
REDIS_URL=redis://localhost:6379/0
ALLOWED_ORIGINS=http://localhost:3000,http://localhost:5173
```

For local PostgreSQL development, start the database with `docker compose up -d postgres redis` (published on host port `5433`) and use these values:

```env
DATABASE_URL=postgresql://postgres:postgres@localhost:5433/optimos
POSTGRES_DB=optimos
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
```

Registration and the email-action endpoints require a working Resend API key and a sender address verified with Resend, including in development. Without those settings they return `503` instead of creating an account that cannot receive its verification link.

### Startup Safety Checks

On startup, the API validates runtime configuration and fails fast for unsafe production/staging settings.
Examples of rejected production config include:

- default/short `SECRET_KEY`
- `AUTO_CREATE_TABLES=true`
- SQLite `DATABASE_URL`
- `LOG_LEVEL=DEBUG`

**⚠️ Important**: Change the `SECRET_KEY` in production!

## Stripe Billing

The backend creates Stripe Checkout Sessions directly; paid plan access is granted or updated only from verified Stripe subscription events.

- `POST /api/billing/purchase-intent` starts a one-time credit purchase. Configure `STRIPE_CREDIT_PRICE_ID` as the Stripe unit price for one credit. The supplied success and cancel URLs must use the configured `FRONTEND_URL` origin.
- `POST /api/billing/subscription-intent` accepts `{ "tier": "pro" | "agency" }` and returns `{ "checkout_url", "provider_intent_id" }`.
- `POST /api/billing/customer-portal` returns a Stripe Customer Portal URL for a user with an associated Stripe customer.
- Configure Stripe to send `checkout.session.completed`, `checkout.session.async_payment_succeeded`, `customer.subscription.created`, `customer.subscription.updated`, `customer.subscription.deleted`, `invoice.paid`, and `invoice.payment_failed` events to `POST /api/billing/webhooks`; set `STRIPE_WEBHOOK_SECRET`. The endpoint verifies the `Stripe-Signature` and rejects stale signatures.

Configure these values in `.env`:

```env
STRIPE_SECRET_KEY=sk_live_or_test_...
STRIPE_WEBHOOK_SECRET=whsec_...
STRIPE_CREDIT_PRICE_ID=price_...
STRIPE_PRO_PRICE_ID=price_...
STRIPE_AGENCY_PRICE_ID=price_...
STRIPE_SUCCESS_URL=https://your-frontend/billing/success?session_id={CHECKOUT_SESSION_ID}
STRIPE_CANCEL_URL=https://your-frontend/billing/cancel
```

Use monthly recurring Stripe Prices for Pro and Agency: paid message quotas reset after Stripe confirms a successful subscription-cycle invoice. Free quotas reset lazily when the user next accesses their subscription after each 30-day period. Webhook event IDs are persisted to prevent a replay from repeating subscription changes or quota resets. The legacy `STRIPE_ENTERPRISE_PRICE_ID` remains supported for existing deployments and subscriptions.

Apply the database migration before deploying:

```bash
alembic upgrade head
```

## Agency Client Workspaces

An active Agency account can manage up to five client workspaces. An account may grant access to two other existing users across its workspaces; the owner is the third user. The owner manages workspaces and their membership:

- `GET /api/workspaces` lists accessible workspaces.
- `POST /api/workspaces` creates one with `{ "name": "Client name" }`.
- `PATCH /api/workspaces/{workspace_id}` renames it with `{ "name": "New name" }`.
- `DELETE /api/workspaces/{workspace_id}` hides it without deleting its records.
- `GET /api/workspaces/{workspace_id}/users` lists assigned users.
- `POST /api/workspaces/{workspace_id}/users` grants access with `{ "user_id": 123 }`.
- `DELETE /api/workspaces/{workspace_id}/users/{user_id}` revokes access.

Send `X-Workspace-ID: <workspace_id>` with requests to posts, experiences, opinions, chats, usage, subscription usage, and entitlements to select a workspace. Without that header, these endpoints continue to use the signed-in user's personal data. Existing records remain personal after migration and are not moved into a client workspace. Workspace access is suspended when the owner's Agency subscription is inactive and restored when it becomes active again.

Agency accounts share 750 successful post generations per billing period, including generations made by members in their workspaces. Generations use the owner's credits and subscription; the counter resets on a verified successful Stripe subscription-cycle invoice. A failed generation releases its quota reservation.

## 🧪 Development

### Project follows these principles:

- **Separation of Concerns** - Routes, services, and models are separated
- **Dependency Injection** - Services injected where needed
- **Type Hints** - Full type annotations for better IDE support
- **Async/Await** - Async endpoints for better performance

### Adding New Features

1. Create schemas in `app/schemas/`
2. Create service in `app/services/`
3. Create routes in `app/api/routes/`
4. Register router in `app/main.py`

### Database Migrations

Use Alembic for schema changes:

```bash
alembic upgrade head
alembic revision --autogenerate -m "describe change"
```

### Running Tests

Tests run against PostgreSQL. Start the database (`docker compose up -d postgres`) and run `pytest`. The suite uses a separate `optimos_test` database on `localhost:5433` and creates it if missing. Set `TEST_DATABASE_URL` to use another PostgreSQL server; its database name must end in `_test` because the schema is dropped between tests.

### Migrate from SQLite to PostgreSQL (local)

1. Start infra:
   ```bash
   docker compose up -d postgres redis
   ```
2. Update `.env` `DATABASE_URL` to PostgreSQL:
   ```env
   DATABASE_URL=postgresql://postgres:postgres@   localhost:5433/optimos
   AUTO_CREATE_TABLES=false
   ```
3. Apply schema:
   ```bash
   alembic upgrade head
   ```
4. Run the API:
   ```bash
   uvicorn app.main:app --reload
   ```

If you need to migrate existing SQLite data, export/import rows with a one-time script per table (schema migrations create structure, not data copy).

This repo now includes a one-time helper script:

```bash
python scripts/migrate_sqlite_to_postgres.py --postgres-url "postgresql://postgres:postgres@localhost:5433/optimos"
```

Optional flags:

- `--sqlite-url "sqlite:///./optimos.db"` to choose a different source file
- `--keep-target-data` to skip target truncation before copy

## Product scope notes

The backend includes SQLAlchemy/Alembic persistence, admin API endpoints, rate limiting, automated tests, Docker support, CI workflows, email verification/password recovery, and Stripe Checkout/webhook handling. Product-specific notifications beyond account emails remain a separate feature.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📄 License

This project is licensed under the MIT License.

## 👤 Author

**ScouseExplorer**

- GitHub: [@ScouseExplorer](https://github.com/ScouseExplorer)

---

Built with ❤️ using FastAPI
