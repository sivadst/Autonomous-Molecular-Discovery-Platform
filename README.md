# Autonomous Molecular Discovery Platform (Self-Driving Lab v0.1)

A complete, production-ready software platform that simulates and orchestrates a self-driving laboratory for molecular discovery. This is the "brain" of an autonomous lab that designs molecules, predicts properties, queues simulated experiments, analyzes results, and iterates without human intervention.

## Architecture

```mermaid
graph TD
    A[Frontend: Next.js] -->|REST/WS| B[Backend: FastAPI]
    B --> C[PostgreSQL]
    B --> D[Molecule Generator RDKit]
    B --> E[Property Predictor RandomForest]
    B --> F[Discovery Loop Surrogate GP]
    B --> G[Redis]
    G --> H[Celery Worker Simulation]
    H --> C
```

## Setup & Running

1. **Prerequisites:** Docker and Docker Compose.
2. **Launch:** Run `docker-compose up --build`. The system will automatically:
   - Run database migrations (`alembic upgrade head`)
   - Seed the initial data, including a demo project, user, and synthetic dataset.
3. **Login:** Access the dashboard at `http://localhost:3000`. Use the following credentials:
   - Email: `admin@autolab.dev`
   - Password: `Aut0L@bD3m0!`

## API Documentation

- FastAPI auto-generated interactive documentation is available at `http://localhost:8000/docs` once the server is running.
- Includes standard endpoints for Auth (`/token`), Experiments (`/experiments`), and Discovery Loops (`/loops`).

## Features
- **Closed-Loop Discovery**: Bayesian optimization using scikit-learn's Gaussian Process to select RDKit generated candidates.
- **Molecular Engines**: Predicts properties using RF models, generating valid simulated structures.
- **Job Orchestration**: Simulated laboratory environment processing using Redis + Celery.
