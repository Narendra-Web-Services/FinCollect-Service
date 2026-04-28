# App Development Starter

This workspace now contains a cross-platform Expo frontend and a FastAPI backend wired for MongoDB-backed authentication.

## What is implemented

- Login using email or phone number plus password
- Role-based user payload returned from the backend
- Protected dashboard endpoint that returns user ID and role-scoped cards
- Expo UI for Android, iOS, and web with login and dashboard screens
- MongoDB seed script for demo users

## Project structure

- `frontend/` Expo app for Android, iOS, and web
- `backend/` FastAPI API with MongoDB integration

## Backend setup

1. Update `backend/.env` if needed.
2. If MongoDB requires authentication, set `MONGODB_URL` to a full connection string such as:
   `mongodb://username:password@localhost:27017/app_development?authSource=admin`
3. Install backend packages if you need to repeat the setup:
   `"C:/Program Files/Python313/python.exe" -m pip install -r backend/requirements.txt`
4. Seed demo users:
   `"C:/Program Files/Python313/python.exe" backend/scripts/seed_demo_users.py`
5. Run the API:
   `"C:/Program Files/Python313/python.exe" -m uvicorn --app-dir backend app.main:app --reload`
   or
   `"C:/Program Files/Python313/python.exe" backend/app/main.py`

## Frontend setup

1. Install dependencies:
   `cd frontend && npm install`
2. Optional: set a custom API URL for physical devices:
   `EXPO_PUBLIC_API_URL=http://YOUR-LAN-IP:8000/api`
3. Start Expo:
   `cd frontend && npm run web`
   or
   `cd frontend && npm run android`

## Demo accounts

These accounts are created by the seed script.

- `admin@example.com` / `Password@123`
- `manager@example.com` / `Password@123`
- `user@example.com` / `Password@123`

You can also log in with these phone numbers using the same password:

- `+919900000001`
- `+919900000002`
- `+919900000003`

## Notes

- Android emulator uses `http://10.0.2.2:8010/api` by default in the frontend.
- Web and iOS simulator use `http://localhost:8010/api` by default.
- Physical devices need `EXPO_PUBLIC_API_URL` pointing to your machine's LAN IP.
