# Kinbo | AI-Powered E-Commerce Sales Agent

An AI-powered e-commerce backend built with FastAPI, Google Gemini AI, PostgreSQL, and Redis.

Kinbo provides intelligent shopping assistance, product discovery, order management, payment processing, inventory management, and business analytics.

## Features

### AI & Intelligent Shopping
- Gemini-powered conversational shopping assistant
- AI tool calling
- Knowledge base management and ingestion
- Semantic, keyword, and hybrid search
- Vector embeddings with Hugging Face TEI
- Product recommendations
- Recently viewed products

### Authentication & Security
- JWT access and refresh tokens
- Refresh token rotation and reuse detection
- Role-based access control (Customer/Admin)
- Email verification
- Forgot and reset password
- Change password and profile management
- Account deactivation
- Redis-backed rate limiting
- Security headers and configurable CORS
- Argon2 password hashing

### E-Commerce Management
- Product catalog and categories
- Brands and product variants
- Product bundles
- Product media management
- Shopping cart and wishlist
- Product reviews and ratings
- Product questions and answers
- Customer address management

### Orders & Payments
- Order creation and lifecycle management
- Inventory deduction and restoration
- Coupon and discount management
- SSLCommerz payment integration
- Payment verification and webhook security
- Refund and return management
- Shipping and delivery management
- Delivery tracking history
- Order notifications and email updates

### Admin & Analytics
- Admin user management
- Analytics dashboard
- Sales reports
- CSV and XLSX exports
- Audit logging
- Inventory and shipping management

## Technology Stack

| Category | Technology |
|---|---|
| Backend Framework | FastAPI |
| Language | Python 3.12+ |
| Database | PostgreSQL 17 |
| Vector Database | pgvector |
| ORM | SQLAlchemy 2.0 |
| Migrations | Alembic |
| AI Model | Google Gemini |
| Embeddings | Hugging Face Text Embeddings Inference |
| Embedding Model | EmbeddingGemma 300M |
| Cache & Rate Limiting | Redis |
| Authentication | JWT |
| Password Hashing | Argon2 |
| Email | aiosmtplib |
| Payment Gateway | SSLCommerz |
| Containerization | Docker & Docker Compose |
| Package Management | uv |

## Architecture

The backend follows a modular architecture with separation of concerns:

- **Controllers:** API endpoints and HTTP request handling
- **Services:** Business logic
- **Repositories:** Database operations
- **Models:** SQLAlchemy database models
- **Schemas:** Pydantic request and response validation
- **Dependencies:** Dependency injection

Each business domain is organized into an independent module under `app/modules/`.

## Project Structure

```text
sales-agent/
├── app/
│   ├── api/
│   │   └── v1/
│   ├── core/
│   │   ├── config.py
│   │   ├── email.py
│   │   ├── rate_limit.py
│   │   ├── redis.py
│   │   ├── security.py
│   │   └── security_headers.py
│   ├── db/
│   ├── integrations/
│   │   ├── embeddings/
│   │   └── llm/
│   ├── modules/
│   │   ├── addresses/
│   │   ├── analytics/
│   │   ├── audit_logs/
│   │   ├── brands/
│   │   ├── bundles/
│   │   ├── cart/
│   │   ├── catalog/
│   │   ├── categories/
│   │   ├── chat/
│   │   ├── coupons/
│   │   ├── deliveries/
│   │   ├── inventory/
│   │   ├── knowledge/
│   │   ├── media/
│   │   ├── notifications/
│   │   ├── orders/
│   │   ├── payments/
│   │   ├── questions/
│   │   ├── recently_viewed/
│   │   ├── recommendations/
│   │   ├── refunds/
│   │   ├── returns/
│   │   ├── reviews/
│   │   ├── shipping/
│   │   ├── users/
│   │   ├── variants/
│   │   └── wishlist/
│   └── main.py
├── alembic/
├── scripts/
├── media/
├── Dockerfile
├── docker-compose.yml
├── alembic.ini
├── pyproject.toml
├── uv.lock
├── .env.example
└── README.md
```

## Requirements

- Python 3.12+
- Docker Desktop with Docker Compose
- Git
- Google Gemini API key
- SSLCommerz sandbox credentials for payment testing
- SMTP credentials for email functionality

## Getting Started

### 1. Clone the Repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd sales-agent
```

### 2. Configure Environment Variables

Copy the example environment file:

```bash
cp .env.example .env
```

Update `.env` with your own configuration.

Important configuration includes:

- Database credentials
- Redis URL
- Gemini API key
- JWT secret
- SMTP configuration
- SSLCommerz credentials
- Backend public URL for payment callbacks

Never commit your actual `.env` file or expose API keys and credentials.

### 3. Start Docker Services

```bash
docker compose up -d --build
```

This starts the following services:

| Service | Host Port |
|---|---:|
| FastAPI Backend | 8002 |
| PostgreSQL | 5433 |
| Redis | 6379 |
| Embedding Service | 8090 |

### 4. Run Database Migrations

```bash
docker compose exec backend python -m alembic upgrade head
```

### 5. Check Migration Status

```bash
docker compose exec backend python -m alembic current
```

### 6. Access API Documentation

Swagger UI:

http://localhost:8002/docs

ReDoc:

http://localhost:8002/redoc

Health Check:

http://localhost:8002/health

## Environment Variables

See `.env.example` for the complete configuration template.

| Variable | Description |
|---|---|
| DB_HOST | PostgreSQL hostname |
| DB_PORT | PostgreSQL port |
| DB_NAME | Database name |
| DB_SCHEMA | Application database schema |
| REDIS_URL | Redis connection URL |
| GEMINI_API_KEY | Google Gemini API key |
| GEMINI_MODEL | Gemini model name |
| EMBEDDINGS_URL | Embedding service URL |
| JWT_SECRET | JWT signing secret |
| ACCESS_TOKEN_MINUTES | Access token lifetime |
| REFRESH_TOKEN_DAYS | Refresh token lifetime |
| SMTP_ENABLED | Enable or disable email |
| SSLCOMMERZ_IS_SANDBOX | Payment sandbox mode |
| BACKEND_PUBLIC_URL | Public backend URL for callbacks |
| CORS_ORIGINS | Allowed frontend origins |

## Development Commands

Start services:

```bash
docker compose up -d
```

Rebuild backend:

```bash
docker compose up -d --build backend
```

View backend logs:

```bash
docker compose logs -f backend
```

Run migrations:

```bash
docker compose exec backend python -m alembic upgrade head
```

Check Python compilation:

```bash
docker compose exec backend python -m compileall -q app
```

Stop services:

```bash
docker compose down
```

Stop services and remove database/cache volumes:

```bash
docker compose down -v
```

**Warning:** The last command permanently removes the Docker database and Redis data volumes.

## API Documentation

Interactive API documentation is automatically generated by FastAPI.

- Swagger UI: `/docs`
- ReDoc: `/redoc`

All API routes are organized under `/api/v1/`.

## Security Notes

- Keep secrets in `.env`.
- Use a strong, randomly generated JWT secret.
- Configure production CORS origins explicitly.
- Use HTTPS in production.
- Keep PostgreSQL and Redis inaccessible from public networks.
- Configure trusted proxy headers carefully when deploying behind a reverse proxy.
- Use SSLCommerz live credentials only in a properly configured production environment.
- Configure production email credentials securely.

## Project Status

The project includes the core e-commerce modules, AI integrations, authentication, payment integration, administrative analytics, and security hardening.

Production deployment and complete end-to-end verification of external integrations remain separate deployment tasks.

## License

No license has been specified yet.
