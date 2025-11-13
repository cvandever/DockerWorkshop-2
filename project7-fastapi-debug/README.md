# Project 7 · Debug a FastAPI Service in Containers

Welcome to the troubleshooting lab. Your mission is to bring an unreliable FastAPI
service into a stable state using the container debugging techniques from the
workshop.

## Objectives

- Build and run the provided container image.
- Inspect logs, environment variables, and container configuration.
- Exercise the API endpoints and document any failures.
- Apply targeted fixes **without** rewriting the whole application.
- Capture the steps you used to diagnose each issue.

## Getting Started

1. Clone or copy this project folder to your machine.
2. Open a terminal in `project7-fastapi-debug`.
3. Build the image:
   ```bash
   docker build -t fastapi-debug .
   ```
4. Start a container:
   ```bash
   docker run -p 8000:8000 --name fastapi-debug fastapi-debug
   ```
5. Visit `http://localhost:8000` or use `curl`/`httpie` to interact with the API.


## Recommended Investigation Flow

1. **Check container status**
   - `docker ps`, `docker logs fastapi-debug`
   - Observe startup warnings or stack traces.

2. **Explore configuration**
   - `docker inspect fastapi-debug`
   - Review mounted volumes, environment variables, and exposed ports.

3. **Shell into the container**
   - `docker exec -it fastapi-debug bash`
   - Inspect files, run Python snippets, verify package versions.

4. **Exercise endpoints**
   - `/` root
   - `/items/<id>`
   - `/slow`
   - `/crash`
   - Record behavior, response times, and error messages.

5. **Observe performance**
   - `docker stats fastapi-debug`
   - Identify CPU spikes or blocking behavior.

6. **Diagnose & Patch**
   - Identify missing configuration, blocking calls, crash triggers, or failing dependencies.
   - Apply fixes by updating environment variables or modifying code.
   - Rebuild/restart as needed to confirm resolutions.

### Optional: Diagnostics Helper

Run the bundled `diagnostics.py` script to hit each endpoint, track response times, and tail container logs:

```bash
python diagnostics.py --base-url http://localhost:8000 --container fastapi-debug --include-crash
```

Tips:
- Omit `--include-crash` for a quick health check; add it when you're ready to inspect stack traces.
- Provide an API key with `--api-key YOUR_KEY` or set `FASTAPI_DEBUG_API_KEY` in your environment.
- Pass `--container` to automatically show the latest Docker logs after the checks run.

## Deliverables

- A log of the issues discovered and how you diagnosed them.
- Concrete steps or code changes that stabilize the service.
- Optional: Postmortem summary recommending long-term fixes.

## Tips

- Small, targeted changes beat large rewrites.
- Prefer configuration fixes (env vars, secrets) when possible.
- Document commands and findings—you'll reuse them in larger stacks.
- Remember: a healthy container should survive restarts and respond quickly.

Good luck, and happy debugging! 🐳
