FROM python:3.11-slim

WORKDIR /app

# Install dependencies first (layer cache)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY api/       api/
COPY core/      core/
COPY prompts/   prompts/
COPY vault_mcp/ vault_mcp/

ENV HF_HOME=/app/.cache/huggingface

RUN mkdir -p /app/logs /app/data /app/.cache/huggingface && \
    groupadd -g 1000 maxi && \
    useradd -u 1000 -g 1000 -s /bin/bash maxi && \
    chown -R maxi:maxi /app

USER maxi

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health', timeout=4)" || exit 1

CMD ["uvicorn", "api.server:app", "--host", "0.0.0.0", "--port", "8000"]
