FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg fonts-dejavu-core ca-certificates \
    && rm -rf /var/lib/apt/lists/* && useradd -r -u 10001 playout && mkdir -p /var/lib/nexodum/cache \
    && chown -R playout /var/lib/nexodum
WORKDIR /app
COPY engine.py .
USER playout
CMD ["python3", "-u", "engine.py"]
