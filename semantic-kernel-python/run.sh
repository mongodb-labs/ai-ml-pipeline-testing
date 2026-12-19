#!/bin/bash

set -eu

# Get the MONGODB_URI and OPENAI_API_KEY.
SCRIPT_DIR=$(realpath "$(dirname ${BASH_SOURCE[0]})")
ROOT_DIR=$(dirname $SCRIPT_DIR)
. $ROOT_DIR/env.sh

. $ROOT_DIR/.evergreen/utils.sh

PYTHON_BINARY=$(find_python3)

# WORKING_DIR = src/semantic-kernel-python/semantic-kernel
# shellcheck disable=SC2164
cd python

# Temporary solution until https://github.com/microsoft/semantic-kernel/issues/9067 resolves
$PYTHON_BINARY -m venv venv_wrapper
source venv_wrapper/bin/activate
pip install --upgrade uv

# The wrapper venv above is the host's system Python (3.10 on rhel8.9), which
# does not satisfy semantic-kernel's requires-python (>=3.11). It only exists to
# provide uv, so deactivate it as the target environment: otherwise
# `uv pip install` installs into it instead of the .venv that `make install-sk`
# creates. uv stays on PATH. Pin the version of that .venv (the Makefile
# defaults to the newest CPython, which some dependencies do not support yet).
unset VIRTUAL_ENV
export PYTHON_VERSION=${PYTHON_VERSION:-3.11}

make install-python
make install-sk
make install-pre-commit
export_ssl_cert_file

cp $SCRIPT_DIR/test_mongodb_atlas_memory_store.py .

# shellcheck disable=SC2154
OPENAI_API_KEY="" \
    OPENAI_ORG_ID="" \
    AZURE_OPENAI_DEPLOYMENT_NAME="" \
    AZURE_OPENAI_ENDPOINT="" \
    AZURE_OPENAI_API_KEY="" \
    MONGODB_ATLAS_CONNECTION_STRING=$MONGODB_URI \
    Python_Integration_Tests=1 \
    uv run pytest -rav test_mongodb_atlas_memory_store.py -k test_collection_knn

# shellcheck disable=SC2154
OPENAI_API_KEY="" \
    OPENAI_ORG_ID="" \
    AZURE_OPENAI_DEPLOYMENT_NAME="" \
    AZURE_OPENAI_ENDPOINT="" \
    AZURE_OPENAI_API_KEY="" \
    MONGODB_ATLAS_CONNECTION_STRING=$MONGODB_URI \
    Python_Integration_Tests=1 \
    uv run pytest -rav test_mongodb_atlas_memory_store.py
