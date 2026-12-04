# UNVERIFIED: this image has not been built on the development machine (Docker Desktop was not running).
# No secrets are baked in. Pass keys at runtime with --env-file .env or docker-compose env_file.
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    CREWAI_TRACING_ENABLED=false

WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY agentforge ./agentforge
RUN pip install --no-cache-dir -e . && pip install --no-cache-dir "crewai[google-genai]==1.15.49"

COPY tests ./tests
COPY output/.gitkeep ./output/.gitkeep

ENTRYPOINT ["python", "-m", "agentforge"]
CMD ["--help"]
