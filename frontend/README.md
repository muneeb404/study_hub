# StudyHub frontend

This is the React/Vite frontend for the Django API in `backend/`.

## Run locally

1. Start the backend:

   ```powershell
   cd D:\study_hub\backend
   python manage.py runserver
   ```

2. Install and start the frontend:

   ```powershell
   cd D:\study_hub\frontend
   npm install
   npm run dev
   ```

The Vite development server proxies `/api` requests to
`http://127.0.0.1:8000`. Copy `.env.example` to `.env` when pointing the
frontend at a different API host.

## Build

```powershell
npm run build
```

Authentication tokens are kept in `sessionStorage`, and the client refreshes
an expired access token once before returning the user to the login page. The
backend remains the source of truth for roles and authorization.
