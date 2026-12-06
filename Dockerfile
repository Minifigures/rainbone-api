FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
RUN apt-get update \
 && apt-get install -y --no-install-recommends git build-essential cmake ninja-build \
 && rm -rf /var/lib/apt/lists/*
RUN useradd -m -u 1000 user
WORKDIR /app

# The unchanged Rainbone backend, pinned to the commit that was running on Vultr.
ARG RAINBONE_COMMIT=caf683305c9122b23eaad8ed23ac39b4b186107f
RUN git init -q repo \
 && git -C repo remote add origin https://github.com/galitau/Rainbone_prod_hackthevalley11 \
 && git -C repo fetch -q --depth 1 origin "$RAINBONE_COMMIT" \
 && git -C repo checkout -q FETCH_HEAD \
 && rm -rf repo/.git

# sfepy has no prebuilt wheels: build it against the classic scikit-build, then the rest.
RUN pip install "scikit-build<1" cmake ninja cython "numpy<2.6" setuptools wheel \
 && pip install --no-build-isolation "sfepy==2026.3" \
 && pip install -r repo/backend/requirements.txt "moto[s3]==5.2.6"

COPY seed.tar.gz rainbone_space.py /app/
RUN tar -xzf seed.tar.gz && rm seed.tar.gz \
 && mkdir -p /home/user/.aws \
 && printf '[default]\ns3 =\n    addressing_style = path\n' > /home/user/.aws/config \
 && chown -R user:user /app /home/user

USER user
# Small-memory settings for the 512 MB free instance.
ENV HOME=/home/user AWS_CONFIG_FILE=/home/user/.aws/config \
    SEED_DIR=/app/seed BACKEND_DIR=/app/repo/backend PORT=10000 \
    MALLOC_ARENA_MAX=2 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
EXPOSE 10000
CMD ["python", "/app/rainbone_space.py"]
