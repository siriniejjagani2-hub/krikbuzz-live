
# Krikbuzz Live – System Architecture

## 1. Architecture Overview

Krikbuzz Live uses a client-server architecture with a Next.js frontend, FastAPI backend, SQLite database and Groq AI integration.

## 2. System Architecture Diagram

```mermaid
flowchart TD
    A[Next.js Frontend] <-->|REST API and WebSockets| B[FastAPI Backend]
    B --> C[Authentication and RBAC]
    B --> D[Cricket Ball Simulator]
    B --> E[Prediction Engine]
    B --> F[Live Chat]
    B --> G[Ask AI]
    D --> H[SQLite Database]
    C --> H
    E --> H
    F --> H
    G --> H
    D --> I[Background Commentary Queue]
    I --> J[Groq AI]
    F --> J
    G --> J
    I --> H
```

## 3. Frontend

The Next.js frontend displays live scores, commentary, predictions, leaderboards, chat, authentication and admin controls using a responsive interface.

## 4. Backend

FastAPI handles REST APIs, authentication, match simulation, predictions, chat moderation and AI question answering.

## 5. Database Design

| Table | Purpose |
|---|---|
| users | Stores accounts, hashed passwords and roles |
| matches | Stores current match state |
| balls | Stores individual cricket deliveries |
| predictions | Stores fan predictions and points |
| chat | Stores approved chat messages |

## 6. Real-Time Communication

The simulator generates deliveries approximately every three seconds.

Each delivery receives a unique increasing sequence number and is stored in SQLite.

WebSocket connections retrieve new deliveries and chat messages through database polling.

On reconnection, the client provides its last received sequence number to recover missed deliveries.

## 7. Authentication

JWT tokens authenticate users.

Argon2 protects stored passwords.

Role-based access control restricts administrative operations.

## 8. Prediction Engine

Fans predict upcoming over totals using three run buckets.

Predictions are locked once the target over begins.

Points are automatically calculated when an over or innings finishes.

## 9. Artificial Intelligence

Groq provides chat moderation, commentary generation and match question answering.

Background processing prevents commentary generation from blocking the simulator.

Cached AI-generated templates and fallback commentary reduce API quota usage.

## 10. Engineering Trade-offs

SQLite simplifies development and persistence but limits horizontal scalability.

Database polling simplifies WebSocket recovery but creates repeated database queries for connected clients.

Cached commentary reduces AI usage but provides less contextual detail than fresh generation for every delivery.

The current simulator uses simplified continuous innings.

Future improvements include PostgreSQL, event-driven broadcasting, Redis Pub/Sub, realistic match rules and production monitoring.
