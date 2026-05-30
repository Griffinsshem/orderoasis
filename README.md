# 🍽 OrderOasis

> Premium food delivery web application built with security-first principles.

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 14, TypeScript, Tailwind CSS |
| Backend | Flask, SQLAlchemy, Marshmallow |
| Database | PostgreSQL + Alembic migrations |
| Auth | JWT + Refresh Tokens + 2FA (TOTP) |
| Deployment | Vercel (frontend) + Render (backend) |
| Payments | Stripe (PCI-DSS compliant) |

## Project Structure

## Getting Started

### Prerequisites
- Node.js 20+
- Python 3.12+
- PostgreSQL 15+

### Backend Setup
```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Fill in your .env values
flask db upgrade
python run.py
```

### Frontend Setup
```bash
cd frontend
npm install
cp .env.example .env.local
# Fill in your .env.local values
npm run dev
```

## Security
- OWASP best practices enforced
- All secrets via environment variables
- JWT + refresh token rotation
- Rate limiting on all auth endpoints
- CSP headers, CSRF protection, httpOnly cookies
- Automated security scans (Bandit + ESLint security plugin)

## Branch Strategy
- `main` → production only, protected
- `develop` → integration branch
- `feature/*` → individual features
- `hotfix/*` → urgent production fixes

## Contributing
All PRs require code review. See `.github/PULL_REQUEST_TEMPLATE.md`.
