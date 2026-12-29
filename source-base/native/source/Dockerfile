FROM python:3.12-slim-bookworm
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 FIREHOSE_DATA_PATH=/data
RUN apt-get update && apt-get install --no-install-recommends -y ca-certificates util-linux \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd -g 10001 firehose && useradd -u 10001 -g 10001 -M firehose
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY catsoop-src/ ./catsoop-src/
COPY app.py native_config.py build_course.py course.json firehose_check.py firehose_efficiency.py build_source.py README.md LICENSES.md Dockerfile .dockerignore entrypoint.sh ./
COPY assets/ ./assets/
COPY tests/ ./tests/
RUN python build_course.py && python build_source.py
EXPOSE 8080
ENTRYPOINT ["/bin/sh","/app/entrypoint.sh"]
