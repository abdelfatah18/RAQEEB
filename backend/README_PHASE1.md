# Phase 1 - Backend foundation

## تشغيل (Windows)
1. انسخ `.env.example` إلى `.env` واملأه (أو ضع `USE_SQLITE=True` للتجربة بدون PostgreSQL).
2. لو عندك داتابيز قديمة: امسحها / أنشئ واحدة جديدة (الـ models اتغيرت بشكل كبير، والـ migrations القديمة اتشالت).
3. الأوامر:

    pip install -r requirements.txt
    python manage.py makemigrations users leads crm
    python manage.py migrate
    python manage.py test
    python manage.py runserver

## Endpoints
- POST /api/auth/register/  (username, email, password, organization_name) -> ينشئ شركة + أدمن
- POST /api/token/ , /api/token/refresh/
- GET/PATCH /api/auth/me/ , /api/auth/organization/ , /api/auth/team/ (أدمن فقط)
- /api/leads/  (+ POST /api/leads/{id}/convert/)
- /api/companies/ /api/contacts/ /api/deals/ (+ GET /api/deals/board/) /api/tasks/ /api/notes/
- GET /api/dashboard/
