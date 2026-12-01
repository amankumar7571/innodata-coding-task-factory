FROM python:3.12.7-slim-bookworm@sha256:60d9996b6a8a3689d36db740b49f4327be3be09a21122bd02fb8895abb38b50d

# Click at the pinned base commit; pytest pinned for reproducibility.
# apt git is pinned to the bookworm 2.39 line; the clone is shallow
# (--depth 1 on the 8.5.1 tag, which points at the pinned commit) and
# blobless, so the build fetches as little as possible. Build deps are
# pinned too: flit_core is installed first and `pip install -e .` runs
# with --no-build-isolation so no unpinned build backend is fetched.
RUN apt-get update \
    && apt-get install -y --no-install-recommends git=1:2.39.* \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m -u 1000 agent

WORKDIR /app

RUN git clone --depth 1 --filter=blob:none --branch 8.5.1 https://github.com/pallets/click.git . \
    && git checkout cf19179e8e2fd54c601378cec9e0d21bb12b6fb1 \
    && chown -R agent:agent /app

RUN pip install --no-cache-dir flit_core==3.12.0 \
    && pip install --no-cache-dir --no-build-isolation -e . pytest==9.2.0

USER agent
