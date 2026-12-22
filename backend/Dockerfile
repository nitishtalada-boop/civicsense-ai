FROM python:3.11-slim

# Set environment defaults (Hugging Face Spaces defaults to port 7860)
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=7860 \
    HF_HOME=/home/user/.cache/huggingface \
    CIVICSENSE_EMBEDDING_MODEL=all-MiniLM-L6-v2 \
    CIVICSENSE_DB_PATH=/app/data/civicsense.db

# Create non-root user (required by Hugging Face Spaces security policy)
RUN useradd -m -u 1000 user

WORKDIR /app

# Install CPU-only PyTorch first to keep the container smaller and build faster
COPY requirements.txt ./
RUN pip install --upgrade pip && \
    pip install --index-url https://download.pytorch.org/whl/cpu torch && \
    pip install -r requirements.txt

# Copy backend source and ensure writable data directories
COPY --chown=user:user . /app
RUN mkdir -p /app/data/uploads /home/user/.cache/huggingface && \
    chown -R user:user /app /home/user/.cache

USER user

# Pre-download all-MiniLM-L6-v2 into the image so startup is instant & reliable
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"

EXPOSE 7860

CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-7860}"]
