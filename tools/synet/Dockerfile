FROM python:2.7.18-slim@sha256:6c1ffdff499e29ea663e6e67c9b6b9a3b401d554d2c9f061f9a45344e3992363
RUN printf 'deb http://archive.debian.org/debian buster main\n' > /etc/apt/sources.list && apt-get -o Acquire::Check-Valid-Until=false update && apt-get install -y --no-install-recommends libgomp1=8.3.0-6 && rm -rf /var/lib/apt/lists/*
COPY requirements.lock.txt /tmp/requirements.txt
RUN pip install --no-cache-dir --require-hashes -r /tmp/requirements.txt
WORKDIR /synet
ENTRYPOINT ["python", "synet.py"]
