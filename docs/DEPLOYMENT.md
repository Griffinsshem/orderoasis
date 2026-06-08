# OrderOasis Deployment Guide

## Backend → Render.com

1. Create account at render.com
2. New → Web Service → Connect GitHub repo
3. Settings:
   - Root directory: `backend`
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn wsgi:app --workers 4 --bind 0.0.0.0:$PORT`
4. Add environment variables (from backend/.env.example)
5. Add PostgreSQL database from Render dashboard
6. Set DATABASE_URL to the Render PostgreSQL URL
7. Run migrations: open Shell → `flask db upgrade`

## Frontend → Vercel

1. Install Vercel CLI: `npm i -g vercel`
2. From frontend folder: `vercel`
3. Set environment variables in Vercel dashboard
4. Set NEXT_PUBLIC_API_URL to your Render backend URL
5. Deploy: `vercel --prod`

## Post-Deployment Checklist
- [ ] All environment variables set
- [ ] Database migrations applied
- [ ] Health check passing: GET /api/health
- [ ] CORS configured with production frontend URL
- [ ] HTTPS enabled on both services
- [ ] JWT_COOKIE_SECURE=True in production
