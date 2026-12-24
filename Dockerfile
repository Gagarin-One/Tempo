FROM python:3.14-slim-bookworm AS build
WORKDIR /app
RUN pip install --no-cache-dir uv==0.14.0
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project --no-cache
FROM python:3.14-slim-bookworm
WORKDIR /app
ENV PATH="/app/.venv/bin:$PATH" PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN useradd --system --create-home tempo
COPY --from=build /app/.venv .venv
COPY . .
RUN SECRET_KEY=build POSTGRES_PASSWORD=build python manage.py collectstatic --noinput
USER tempo
CMD ["gunicorn","config.wsgi","-b","0.0.0.0:8000","-w","2","--threads","4"]
