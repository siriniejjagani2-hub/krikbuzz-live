
# Krikbuzz Live – AI-Powered Cricket Match Centre

## Overview

Krikbuzz Live is a full-stack cricket simulation platform developed for the AccioJob India AI Open Full Stack Developer Challenge.

The application provides real-time cricket scores, ball-by-ball commentary, fan predictions, leaderboards, AI-moderated live chat and an AI-powered match assistant.

## Features

- Automatic cricket ball simulation every three seconds.
- Real-time score updates using WebSockets.
- Persistent ball history and missed-ball recovery.
- User registration and JWT-based authentication.
- Fan and admin roles.
- Next-over predictions and automatic point allocation.
- Dynamic leaderboard.
- Live chat with AI moderation and rate limiting.
- Cached AI-generated commentary with fallback responses.
- AI-powered question answering using stored match data.
- Responsive cricket dashboard.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | Next.js, React, Tailwind CSS |
| Backend | Python, FastAPI |
| Database | SQLite |
| Real-time communication | WebSockets |
| Authentication | JWT, Argon2 |
| AI Integration | Groq API |
| Version Control | Git |

## Project Structure

    krikbuzz-live/
    ├── backend/
    │   ├── main.py
    │   ├── database.py
    │   ├── simulator.py
    │   ├── auth.py
    │   ├── admin.py
    │   ├── predictions.py
    │   ├── chat.py
    │   ├── ask.py
    │   ├── ai_service.py
    │   ├── commentary.py
    │   ├── create_admin.py
    │   ├── requirements.txt
    │   └── .env.example
    ├── frontend/
    │   ├── app/
    │   ├── public/
    │   └── package.json
    ├── .gitignore
    └── README.md

## Installation

### Backend Setup

Navigate to the backend folder:

    cd backend
    python -m venv venv

Install dependencies on Windows:

    .\venv\Scripts\python.exe -m pip install -r requirements.txt

Create a .env file using .env.example and configure the Groq API key.

Start the backend:

    .\venv\Scripts\python.exe -m uvicorn main:app

Backend URL: http://127.0.0.1:8000

API documentation: http://127.0.0.1:8000/docs

### Frontend Setup

Open a separate terminal:

    cd frontend
    npm install
    npm run dev

Frontend URL: http://localhost:3000

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /api/health | Backend health check |
| GET | /api/matches | Match scores |
| GET | /api/matches/demo/balls | Ball history |
| POST | /api/auth/signup | User registration |
| POST | /api/auth/login | User login |
| GET | /api/auth/me | User profile |
| POST | /api/matches/demo/simulate | Admin simulation |
| POST | /api/matches/demo/predictions | Submit prediction |
| GET | /api/matches/demo/leaderboard | Leaderboard |
| POST | /api/matches/demo/chat | Send chat message |
| GET | /api/matches/demo/chat | Retrieve messages |
| POST | /api/matches/demo/ask | AI match assistant |

WebSocket connection:

    ws://127.0.0.1:8000/ws?matchId=demo&since=0

## Prediction Rules

Fans can predict the number of runs in an upcoming over.

- 0–5 runs
- 6–10 runs
- 11+ runs

Correct prediction: 10 points.

Adjacent prediction: 3 points.

Incorrect prediction: 0 points.

## AI Integration

Groq is used for:

- Chat moderation.
- Cricket commentary generation.
- Match question answering.

AI-generated commentary templates are cached to reduce API usage. Fallback commentary is used when the AI service is unavailable.

## Administrator Account

Create an admin account by running:

    .\venv\Scripts\python.exe create_admin.py

Enter a secure password when prompted.

## Testing Results

| Test | Result |
|---|---|
| Backend health check | Passed |
| User registration | Passed |
| User login | Passed |
| JWT authentication | Passed |
| Role-based access control | Passed |
| Admin simulation | Passed |
| Prediction submission | Passed |
| Duplicate prediction prevention | Passed |
| Automatic prediction scoring | Passed |
| Leaderboard retrieval | Passed |
| Chat moderation | Passed |
| AI question answering | Passed |
| WebSocket reconnection | Passed |
| 50-client WebSocket load test | Passed on Render: 50/50 clients received the same ball with 300 ms delivery spread  |

## Security

- Passwords are hashed using Argon2.
- Protected APIs require JWT authentication.
- Admin-only operations enforce role-based authorization.
- Environment secrets and local databases are excluded from Git.

## Limitations

- Cricket scores are simulated rather than obtained from real-world cricket feeds.
- Match innings follow a simplified continuous simulation.
- AI services are subject to provider quotas.
- Commentary uses cached AI-generated templates rather than a fresh AI request for every delivery.
- Single-instance SQLite and WebSocket polling are used in the current implementation.
- Production deployment is completed on Vercel and Render. The 50-client single-ball delivery test passed; sustained performance testing remains unverified.
- Free Render hosting may sleep during inactivity and reset SQLite data.

## AI Usage Disclosure

ChatGPT assisted with project planning, code generation, debugging, frontend design, testing and documentation. Groq provides the application's AI features.

## Developer

Ejjagani Sirini

B.Tech – Electronics and Communication Engineering (ECE)

Institute of Aeronautical Engineering, Hyderabad.

## Live Deployment

- Frontend: https://krikbuzz-live-sandy.vercel.app/
- Backend: https://krikbuzz-live-7ys5.onrender.com/
- API Docs: https://krikbuzz-live-7ys5.onrender.com/docs

## Demo Account

- Email: demo.fan@example.com
- Password: KrikbuzzDemo@2026
- Role: Fan

This account is intended for evaluator testing only.
If the account becomes unavailable after a hosting reset,
evaluators can register a new fan account.
