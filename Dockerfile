FROM python:3.12-slim

# uv binary from the official image
COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=0 \
    # venv lives outside /app so a dev bind mount of the source doesn't hide it
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH="/opt/venv/bin:$PATH" \
    NLTK_DATA=/usr/share/nltk_data \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install dependencies first (cached layer, only rebuilt when pyproject/uv.lock change)
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    uv sync --locked --no-install-project --no-dev

# NLTK stopwords (spaCy tokenization uses spacy.blank("pt"), no model download needed)
RUN python -m nltk.downloader -d "$NLTK_DATA" stopwords

COPY . .

RUN useradd --create-home --uid 1000 appuser
USER appuser

EXPOSE 5000

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--threads", "2", "--timeout", "120", "app:app"]
