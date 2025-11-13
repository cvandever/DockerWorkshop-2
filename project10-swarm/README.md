# Project 10 – Scale with Docker Swarm, Secrets & Configs

Welcome to the final Day 2 challenge! In this project you will take the 
Compose stack from Project 9 and re-deploy it on Docker Swarm. The goal is to 
ship the same pipeline + Postgres + FastAPI dashboard, but with:

- Docker **secrets** for your API key and database password
- A shared **config** object that ships the logging configuration to every service
- Multiple replicas of stateless services with **rolling updates**
- Clear deploy / verify / cleanup steps you can repeat on any Swarm cluster

> **Student Note:** Everything inside this folder is ready to build. Your job 
> is to follow the steps, observe how Swarm behaves, and experiment with 
> scaling or updating services.

---

## 1. Prerequisites

- Docker Desktop or Docker Engine with Swarm mode enabled (`docker version` should show "Swarm: inactive" prior to init)
- A shell with the current working directory at `Day2/project10-swarm`
- Python is not required on the host; all code runs inside containers

Optional but helpful:
- `docker compose` plugin (used earlier) for comparison
- Existing familiarity with `docker secret`, `docker config`, and `docker stack`

---

## 2. Inspect the Project Structure

```
project10-swarm/
├── docker-stack.yml          # Swarm stack definition
├── configs/
│   └── logging.ini           # Shared logging configuration
├── secrets/
│   ├── api_key.txt           # Placeholder secret (replace before deploying)
│   └── db_password.txt       # Placeholder secret (replace before deploying)
├── pipeline/                 # Data pipeline image context
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── scheduler.py
│   └── pipeline/
│       ├── __init__.py
│       ├── fetch_data.py
│       └── transform.py
└── dashboard/                # FastAPI dashboard image context
    ├── Dockerfile
    ├── requirements.txt
    └── main.py
```

Spend a minute reading through `scheduler.py` and `main.py` to see how secrets 
and configs are read from `/run/secrets/...` and `/app/logging.ini`.

---

## 3. Build the Service Images

Swarm does **not** build from Dockerfiles automatically. Build the images on 
your Swarm manager node (your local machine if using Docker Desktop):

```bash
# From project10-swarm/
docker build -t project10-pipeline:latest ./pipeline

# The dashboard still uses FastAPI
docker build -t project10-dashboard:latest ./dashboard
```

If you make code changes later, rebuild and re-tag these images before rolling 
out an update.

---

## 4. Replace Placeholder Secrets

The sample files in `secrets/` are not real values. Update them before 
creating Docker secrets:

```bash
# Edit the files (VS Code, nano, etc.)
# secrets/api_key.txt -> put your real API key or demo token
# secrets/db_password.txt -> choose a strong database password
```

> **Tip:** Docker secrets are immutable. If you change the files after the
> secrets are created, you must remove and recreate the secrets.

---

## 5. Initialize Swarm (if needed)

```bash
docker swarm init
```

If Swarm is already active, you can skip this step. The command prints a join
string—no need to run it unless you are adding another node.

---

## 6. Create Secrets and Configs

Run these commands once per cluster. They read directly from the files in this
folder:

```bash
docker secret create api_key ./secrets/api_key.txt
docker secret create db_password ./secrets/db_password.txt
docker config create logging_ini ./configs/logging.ini
```

You can verify with `docker secret ls` and `docker config ls`.

---

## 7. Deploy the Stack

Deploy all three services (database, pipeline, dashboard) with a single stack
command:

```bash
docker stack deploy -c docker-stack.yml project10
```

Key things to notice in `docker-stack.yml`:
- `postgres:15` stores data in a named volume (`pgdata`)
- Pipeline and dashboard mount the same `logging.ini` config
- Swarm manages rolling updates and restart policies for you

---

## 8. Watch the Stack Come Alive

```bash
docker stack ps project10
# or
watch docker service ls
```

You should see two replicas for both `pipeline` and `dashboard`. The database
runs on the manager node (enforced with a placement constraint).

To follow logs from the replicated services:

```bash
docker service logs project10_pipeline --follow
docker service logs project10_dashboard --follow
```

Because the logging config routes output to STDOUT, logs from every replica are
collected automatically.

---

## 9. Verify Functionality

1. **Database schema:** The pipeline container ensures the `analytics.metrics`
table exists on startup. If `project10_pipeline` keeps restarting, run
`docker service logs` to check for connection issues.
2. **API data:** Each pipeline run fetches JSON (default is `https://httpbin.org/json`),
transforms it with pandas, and inserts the payload into Postgres.
3. **Dashboard endpoint:** Visit `http://localhost:8080/recent` from your host
browser. You should receive JSON with the most recent rows.

Optional checks:

```bash
# Confirm two replicas are running for dashboard
docker service ps project10_dashboard

# Execute a SQL query inside the database container
docker exec -it $(docker ps --filter name=project10_db -q) psql -U pipeline -d analytics -c "SELECT COUNT(*) FROM analytics.metrics;"
```

---

## 10. Scale or Update (Stretch Goals)

Try these experiments without leaving the stack:

```bash
# Scale the dashboard to 4 replicas
docker service scale project10_dashboard=4

# Trigger a rolling update of the pipeline image after rebuilding
docker service update --image project10-pipeline:latest project10_pipeline
```

Observe how Swarm performs rolling updates (`start-first` strategy) and how
Docker secrets/configs remain mounted inside each new replica.

---

## 11. Tear Down Cleanly

When you are done testing:

```bash
docker stack rm project10

# Wait for resources to disappear, then remove secrets/configs if no longer needed
docker secret rm api_key db_password
docker config rm logging_ini

# Optional: leave Swarm mode entirely
docker swarm leave --force
```

The named volume `project10_pgdata` persists until you remove it manually 
(`docker volume rm project10_pgdata`).

---

## 12. Reflection Questions

- How did secrets and configs change your deployment process compared to Compose?
- What happens if you roll the pipeline service back to a previous image tag?
- How would you integrate a load balancer (e.g., Traefik) for the dashboard service?

Document your answers to share with teammates or mentors. Understanding the 
trade-offs between Compose and Swarm is key for production deployments.

Happy Swarm-ing! 🐳
