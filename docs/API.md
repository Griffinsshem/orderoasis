# OrderOasis API Documentation

Base URL: `http://localhost:5000/api` (dev) | `https://api.orderoasis.com/api` (prod)

## Authentication
All protected endpoints require JWT in httpOnly cookie (set automatically on login).
Send `X-CSRF-TOKEN` header on state-changing requests.

---

## Auth Endpoints

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | /auth/register | Public | Create account |
| POST | /auth/login | Public | Login, returns JWT cookies |
| POST | /auth/logout | Required | Clear JWT cookies |
| POST | /auth/refresh | Refresh token | Get new access token |
| GET | /auth/me | Required | Get current user |
| GET | /auth/verify-email/:token | Public | Verify email |
| POST | /auth/forgot-password | Public | Request reset link |
| POST | /auth/reset-password | Public | Reset with token |
| POST | /auth/2fa/setup | Required | Generate QR code |
| POST | /auth/2fa/confirm | Required | Activate 2FA |

## Restaurant Endpoints

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | /restaurants/ | Public | List approved restaurants |
| GET | /restaurants/:id | Public | Single restaurant |
| POST | /restaurants/ | Owner/Admin | Create restaurant |
| PATCH | /restaurants/:id | Owner/Admin | Update restaurant |
| POST | /restaurants/:id/approve | Admin | Approve restaurant |
| GET | /restaurants/my | Owner | Get own restaurant |

## Menu Endpoints

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | /menu/restaurant/:id | Public | Get restaurant menu |
| GET | /menu/:id | Public | Single menu item |
| POST | /menu/ | Owner/Admin | Add menu item |
| PATCH | /menu/:id | Owner/Admin | Update item |
| DELETE | /menu/:id | Owner/Admin | Soft delete item |

## Order Endpoints

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | /orders/ | Customer | Place order |
| GET | /orders/my | Customer | My order history |
| GET | /orders/:id | Customer/Owner/Admin | Get order |
| POST | /orders/:id/cancel | Customer | Cancel order |
| GET | /orders/restaurant/:id | Owner/Admin | Restaurant orders |
| PATCH | /orders/:id/status | Owner/Admin | Update status |
