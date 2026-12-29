FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr tesseract-ocr-spa tesseract-ocr-eng libarchive-tools locales ca-certificates \
    && sed -i 's/# en_US.UTF-8/en_US.UTF-8/' /etc/locale.gen && locale-gen \
    && rm -rf /var/lib/apt/lists/*
COPY --from=rclone/rclone:1.76.1 /usr/local/bin/rclone /usr/local/bin/rclone
COPY requirements.txt /tmp/
RUN pip install --no-cache-dir -r /tmp/requirements.txt
ENV TZ=America/Bogota PYTHONUNBUFFERED=1 PYTHONUTF8=1 PYTHONWARNINGS=ignore \
    OMP_THREAD_LIMIT=1 RCLONE_CONFIG=/work/secretos/rclone.conf
WORKDIR /work
