FROM debian:bookworm-slim

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    CODEVISION_RESOURCE_ROOT=/opt/codevision/resources \
    CODEVISION_PYTHON=/opt/codevision/venv/bin/python \
    GSK_RENDERER=gl \
    CODEVISION_DOCKER=1

RUN apt-get update && apt-get install --no-install-recommends -y \
    ca-certificates \
    gir1.2-gtk-4.0 \
    gir1.2-webkit-6.0 \
    libgirepository1.0-dev \
    pkg-config \
    python3 \
    python3-pip \
    python3-venv \
    python3-gi \
    python3-cairo \
    libgtk-4-1 \
    libwebkitgtk-6.0-4 \
    xauth \
    xvfb \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /opt/codevision
COPY pyproject.toml requirements.txt ./
COPY src ./src
COPY resources ./resources

RUN python3 -m venv --system-site-packages /opt/codevision/venv \
 && /opt/codevision/venv/bin/pip install --no-deps . \
 && /opt/codevision/venv/bin/pip install -r requirements.txt

COPY packaging/cli/cv /usr/local/bin/cv
RUN chmod 755 /usr/local/bin/cv

ENTRYPOINT ["cv"]
CMD []
