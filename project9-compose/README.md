# Project 9 – Docker Compose Data Pipeline

Welcome! In this lab you will orchestrate a mini analytics stack: a PostgreSQL
database, the Project 8 pipeline container, and a FastAPI dashboard. Your goal
is to bring the stack online, observe the services working together, and
experiment with real Compose workflows.

## Prerequisites

- Docker Desktop or Docker Engine with Docker Compose v2 (`docker compose` CLI)
- Basic familiarity with Projects 7 and 8
- Internet access (pipeline fetches sample JSON from https://httpbin.org/json)

## Repository Tour

```
project9-compose/
├── docker-compose.yml        # Multi-service definition
├── db/
│   └── init.sql              # Creates analytics schema & metrics table
├── pipeline/                 # Project 8 code, updated for database writes
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── scheduler.py
│   └── pipeline/
│       ├── fetch_data.py
│       └── transform.py
└── dashboard/                # FastAPI service exposing recent metrics
    ├── Dockerfile
    ├── requirements.txt
    └── main.py
```

## Step-by-Step Instructions

1. **Build and start the stack**
   ```bash
   docker compose up -d --build
   ```
   Compose will pull Postgres, build the pipeline and dashboard images, then
   start each container. The database health check must succeed before the
   pipeline or dashboard begin.

2. **Watch logs while data flows**
   ```bash
   docker compose logs -f pipeline
   ```
   After the first successful fetch you should see messages about rows being
   written to `analytics.metrics`.

3. **Call the dashboard API**
   ```bash
   curl http://localhost:8080/recent | jq
   ```
   (If you do not have `jq`, just run `curl`.) You should see a JSON payload with
   the most recent records and the original flattened data stored in `payload`.

4. **Inspect the database directly**
   ```bash
   docker compose exec db psql -U pipeline -d analytics -c "SELECT collected_at, payload->>'slideshow.title' AS title FROM analytics.metrics ORDER BY collected_at DESC LIMIT 5;"
   ```
   Try modifying the SQL to explore the JSON column further.

5. **Experiment**
   - Change `FETCH_INTERVAL` in `docker-compose.yml`, then run `docker compose up -d` again.
   - Point `SOURCE_URL` to another JSON endpoint and observe how the payload changes.
   - Use `docker compose restart pipeline` to simulate a redeploy.

6. **Shut everything down**
   ```bash
   docker compose down -v
   ```
   The `-v` flag removes the `pgdata` volume so the database starts clean next time.

## Troubleshooting Tips

- **Pipeline cannot connect to the database**: make sure the `db` container is
  healthy (`docker compose ps`). The hostname must stay `db`—do not use
  `localhost` inside containers.
- **Dashboard returns 503**: the service retries immediately; check
  `docker compose logs dashboard` for connection errors.
- **Need a fresh database**: run `docker compose down -v` to drop the Postgres
  volume and re-run the stack.

## Stretch Goals

- Add a `/stats` endpoint in `dashboard/main.py` that returns the total row
  count.
- Add a `docker compose logs db` watcher to spot database errors.
- Create a Git tag once you are confident with the workflow.

Happy orchestrating! 🐳
