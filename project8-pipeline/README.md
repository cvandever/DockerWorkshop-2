# Project 8 · Automate a Data Pipeline Container

Welcome to the pipeline automation lab. You'll containerize a lightweight ETL
process and schedule it to run on a configurable interval. The goal is to
practice packaging batch jobs so teammates can run them anywhere without
installing Python or Pandas locally.

## Objectives

- Build a Docker image that bundles a fetch/transform workflow.
- Run the container with bind mounts for output data and logs.
- Configure runtime behavior using environment variables.
- Inspect generated CSV files and application logs.
- Consider extensions (retries, alerting, alternative data sources).

## Project Structure

```
project8-pipeline/
├── Dockerfile
├── README.md
├── requirements.txt
├── scheduler.py
├── pipeline/
│   ├── __init__.py
│   ├── fetch_data.py
│   └── transform.py
├── output/    # empty; mapped at runtime
└── logs/      # empty; mapped at runtime
```

## Getting Started

1. Open a terminal in `project8-pipeline`.
2. Build the image:
   ```bash
   docker build -t data-pipeline .
   ```
3. Create local folders for outputs (optional but keeps things tidy):
   ```bash
   mkdir -p output logs
   ```
4. Run the container:
   ```bash
   docker run -e FETCH_INTERVAL=120 -v ${PWD}/output:/app/output -v ${PWD}/logs:/app/logs --name data-pipeline data-pipeline
   ```
   - By default the pipeline reads from the bundled `pipeline/data/sample_data.json` file.
   - Override `SOURCE_FILE` to point at another local JSON file (relative or absolute path).
   - `FETCH_INTERVAL` controls how often the job runs (seconds).
   - `output/` and `logs/` are mounted so results persist on the host.

## Observe & Verify

- Tail the logs:
  ```bash
  docker logs -f data-pipeline
  ```
- Watch CSV files appear in `output/` with timestamped filenames.
- Open `logs/pipeline.log` to review run history and add your own notes.
- Stop the container when you're done:
  ```bash
  docker stop data-pipeline
  ```

## Stretch Ideas

- Add retry/backoff logic in `scheduler.py` for flaky network calls.
- Emit metrics to STDOUT in JSON for easier parsing.
- Swap the fetch URL for a public dataset (e.g., weather, crypto prices).
- Implement unit tests for `fetch_data.py` and `transform.py`.
- Explore multi-stage builds to slim down the image size.

## Cleanup

Remove images and directories when you want a fresh start:
```bash
docker rm -f data-pipeline 2>/dev/null || true
rm -rf output logs
```

Happy automating! 🛠️
