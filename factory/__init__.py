"""Innodata Task Factory — generate Harbor 0.25.x task packages for click."""

BASE_COMMIT = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
BASE_REPO = "https://github.com/pallets/click"
BASE_TAG = "8.5.1"
# python:3.12.7-slim-bookworm manifest-list digest (Docker Hub, verified 1 Dec 2026)
IMAGE_DIGEST = (
    "sha256:60d9996b6a8a3689d36db740b49f4327be3be09a21122bd02fb8895abb38b50d"
)
IMAGE_REF = f"python:3.12.7-slim-bookworm@{IMAGE_DIGEST}"
PYTEST_VERSION = "9.2.0"
FLIT_CORE_VERSION = "3.12.0"
AGENT_USER = "agent"
