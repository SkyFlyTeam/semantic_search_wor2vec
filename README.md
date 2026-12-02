# Semantic Search – Remote Sensing Images

Semantic search engine over the metadata of remote sensing images. The user types a question
in natural language (e.g. *"Quantas imagens de vegetação existem?"*). The engine preprocesses
it, builds a **Word2Vec** sentence embedding, finds the most similar reference query using
**cosine similarity**, and runs the matching SQL query on **PostgreSQL**.

Stack: Python 3.12 · Flask · PostgreSQL 16 · spaCy · NLTK · gensim (Word2Vec) · uv · Docker Compose.

Diagrams (flowchart, DER, UML) are in [docs/semantic_search_uml.drawio](docs/semantic_search_uml.drawio).

---

## Requirements

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (with Docker Compose v2)
- [uv](https://docs.astral.sh/uv/). Only needed to add or update dependencies on the host.

## Project structure

```
.
├── app.py                  # Flask application
├── pyproject.toml          # Python dependencies (managed by uv)
├── uv.lock                 # Locked dependency versions
├── Dockerfile
├── compose.yaml            # Base services: web + db
├── compose.override.yaml   # Dev overrides (debug server, live reload, db port)
├── db/init/01_schema.sql   # Database schema, applied on the first start
├── models/                 # Word2Vec files (not versioned, mounted into the container)
├── images/                 # Image files (mounted into the container)
└── docs/                   # Diagrams
```

## Setup (first time)

1. **Environment variables (optional).** The defaults work without a `.env` file:
   ```bash
   cp .env.example .env
   ```

2. **Word2Vec model.** Download a pre-trained Portuguese Word2Vec model (e.g. NILC skip-gram,
   https://huggingface.co/collections/nilc-nlp/nilc-embeddings) and convert it to gensim's format, saving it as
   `models/w2v.kv`. The container reads it from `/app/models/w2v.kv`.

3. **Images.** Put the image files in `images/`. The `path` column of `metadata_table` stores
   each file name relative to this folder.

4. **Build the image:**
   ```bash
   docker compose build
   ```

## Running (development)

```bash
docker compose run --rm --service-ports web
```

- Starts the `db` service automatically and waits until it is healthy.
- Runs the Flask **debug server with live reload**. The project folder is mounted into the
  container, so code changes apply without rebuilding.
- `--service-ports` publishes port 5000, and `--rm` removes the container when it stops.

Open http://localhost:5000. Health check: http://localhost:5000/health should return `{"status": "ok"}`.

Stop the app with `Ctrl+C`. The database keeps running in the background. To stop it:

```bash
docker compose down
```

### Other useful commands

| Task | Command |
|---|---|
| Shell inside the app container | `docker compose run --rm web bash` |
| Python REPL with the project's dependencies | `docker compose run --rm web python` |
| Open `psql` in the database | `docker compose exec db psql -U postgres -d sensoriamento` |
| Follow the database logs | `docker compose logs -f db` |
| Reset the database (**deletes all data**, re-applies `db/init/`) | `docker compose down -v` |

The database is also exposed on the host at `localhost:5432` (user/password `postgres`/`postgres`
by default), so you can connect with pgAdmin, DBeaver, etc.

## Running (production-like)

Uses gunicorn and ignores the dev overrides:

```bash
docker compose -f compose.yaml up --build -d
```

## Managing dependencies (uv)

Dependencies live in `pyproject.toml` and are locked in `uv.lock`. Change them **on the host**,
then rebuild the image:

```bash
uv add <package>          # add a dependency
uv remove <package>       # remove a dependency
uv lock --upgrade         # upgrade locked versions
docker compose build web  # rebuild the image with the new dependencies
```

Inside the image, the virtual environment is at `/opt/venv`, outside `/app`. This means the dev
bind mount of the project folder doesn't hide it.

## Database schema

The scripts in `db/init/` run **only when the database volume is empty** (on the first start).
After changing the schema, reset the volume with `docker compose down -v`. This deletes all data.

| Table | Purpose |
|---|---|
| `metadata_table` | Image catalog: `category` (vegetação, solo exposto, água), `date`, `origin`, `path` |
| `intent` | Reference intents: `name`, SQL `query` (with a `{where}` placeholder for filters), `kind` (count, list, group) |
| `intent_example` | Example sentences of each intent, used to build the reference embeddings |

## Configuration

| Variable | Default | Description |
|---|---|---|
| `POSTGRES_USER` | `postgres` | Database user |
| `POSTGRES_PASSWORD` | `postgres` | Database password |
| `POSTGRES_DB` | `sensoriamento` | Database name |
| `WEB_PORT` | `5000` | Host port for the web app |
| `DB_PORT` | `5432` | Host port for PostgreSQL (dev only) |

The `web` container also gets `DATABASE_URL`, `W2V_PATH` (`/app/models/w2v.kv`) and
`IMAGE_DIR` (`/app/images`).
