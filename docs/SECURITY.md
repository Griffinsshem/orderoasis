# OrderOasis Security Policy

## Authentication
- JWT tokens stored in httpOnly, secure, SameSite=Strict cookies
- Access tokens expire in 15 minutes
- Refresh tokens expire in 7 days
- Account locked for 30 minutes after 5 failed login attempts
- Timing-safe password comparison (bcrypt)
- Vague error messages on auth failures (prevent enumeration)

## Passwords
- bcrypt with cost factor 12
- Minimum 8 chars, uppercase, lowercase, number, special char
- Never stored in plain text, never logged

## Two-Factor Authentication
- TOTP (RFC 6238) compatible with Google Authenticator, Authy
- 30-second window with ±1 tolerance for clock drift
- Must verify first code before 2FA is activated

## API Security
- CORS restricted to frontend domain only
- Rate limiting: 10/min on login, 5/hour on register
- All inputs validated with Marshmallow before DB touch
- Parameterized queries via SQLAlchemy ORM (no SQL injection)
- CSP headers on all responses

## Data
- Passwords: bcrypt hashed
- Payment data: Stripe tokenization (no raw card data stored)
- Audit log on all critical events

## Reporting Vulnerabilities
Email: security@orderoasis.com
