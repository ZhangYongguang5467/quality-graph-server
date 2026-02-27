# ---- builder stage: install dependencies ----
FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PIPENV_VENV_IN_PROJECT=0 \
    PIPENV_IGNORE_VIRTUALENVS=1

WORKDIR /build

RUN pip install --no-cache-dir -U pip pipenv

COPY Pipfile Pipfile.lock* ./
RUN pipenv lock && \
    pipenv requirements > requirements.txt && \
    pip install --no-cache-dir --prefix=/install -r requirements.txt

# ---- runtime stage: lean final image ----
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UVICORN_WORKERS=4

WORKDIR /app

COPY --from=builder /install /usr/local
COPY . /app

EXPOSE 8000

CMD sh -c "uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers ${UVICORN_WORKERS:-1}"
