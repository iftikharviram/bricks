# Responsive Web Frontend

The `frontend/` directory is a Vite + React + TypeScript responsive web dashboard.

## Run

```powershell
cd frontend
copy .env.example .env
npm install
npm run dev
```

The backend should run at `http://127.0.0.1:8000` and the frontend at `http://127.0.0.1:5173`.

## Current frontend scope

- Secure company login using the backend JWT + refresh-token API
- Automatic access-token refresh
- Company-aware dashboard
- Responsive desktop/tablet/mobile navigation
- Permission-aware backend integration foundation
- All ERP modules represented in the navigation
- Sign out and session cleanup

The module pages are intentionally represented by a stable shell first. Individual module screens should be built against the final backend endpoints rather than creating temporary duplicate business logic in React.

## SaaS model

Every company receives every ERP feature. Subscription state is for the company's fixed monthly fee and account lifecycle only. There are no user, employee, production, storage, API, or feature usage limits.
