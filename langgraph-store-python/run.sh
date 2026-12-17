#!/bin/bash

# WORKING_DIR = src/langchain-python/langchain
set -eu

# Get the MONGODB_URI and OPENAI_API_KEY.
SCRIPT_DIR=$(realpath "$(dirname ${BASH_SOURCE[0]})")
ROOT_DIR=$(dirname $SCRIPT_DIR)
. $ROOT_DIR/env.sh

. $ROOT_DIR/.evergreen/utils.sh

PYTHON_BINARY=$(find_python3)

# shellcheck disable=SC2164
cd libs/langgraph-store-mongodb

$PYTHON_BINARY -m venv venv_pipeline
source venv_pipeline/bin/activate

export_ssl_cert_file

pip install uv rust-just

# The venv above is the host's system Python (3.10 on ubuntu2204), which does
# not satisfy the package's requires-python, so uv would otherwise download the
# newest CPython it knows about, for which some dependencies (e.g. ormsgpack)
# have no wheels and cannot be built from source. Pin it to the version the
# task asks for.
export UV_PYTHON=${PYTHON_VERSION:-3.11}

just install

just unit_tests

just integration_tests
