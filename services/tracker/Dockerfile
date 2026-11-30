FROM python:3.12-slim
WORKDIR /app
RUN pip install uv
COPY services/tracker/pyproject.toml services/tracker/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY contracts /contracts
COPY services/tracker ./
RUN uv run --no-dev python scripts/generate_protos.py
ENV PYTHONPATH=/app/src
EXPOSE 50052
CMD ["uv", "run", "--no-dev", "python", "-m", "forge_tracker.main"]
