FROM python:3.13-slim
WORKDIR /app
RUN pip install --no-cache-dir uv
COPY pyproject.toml uv.lock README.md ./
COPY src src
RUN uv sync --locked --no-dev --no-editable
RUN useradd --create-home inspector && mkdir /data && chown inspector /data
USER inspector
ENV WI_DB_PATH=/data/webhooks.db PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1
VOLUME /data
EXPOSE 8000
CMD ["webhook-inspector", "serve", "--host", "0.0.0.0"]
