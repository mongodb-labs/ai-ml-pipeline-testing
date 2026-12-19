#!/bin/bash

set -eu

# Get the MONGODB_URI and AZURE_OPENAI_API_KEY.
SCRIPT_DIR=$(realpath "$(dirname ${BASH_SOURCE[0]})")
ROOT_DIR=$(dirname $SCRIPT_DIR)
. $ROOT_DIR/env.sh

. $ROOT_DIR/.evergreen/utils.sh

PYTHON_BINARY=$(find_python3)
$PYTHON_BINARY -c "import sys; print(f'Python version found: {sys.version_info}')"

# cd to the MongoDB integration. It has its own project
# shellcheck disable=SC2164
cd llama-index-integrations/vector_stores/llama-index-vector-stores-mongodb

# Install uv.
$PYTHON_BINARY -m venv venv_pipeline
source venv_pipeline/bin/activate

export_ssl_cert_file

pip install -U pip
pip install uv

# The venv above is the host's system Python (3.10 on rhel8.9), which does not
# satisfy the package's requires-python, so pin the version the task asks for
# and let uv download it if the host does not have it.
export UV_PYTHON=${PYTHON_VERSION:-3.11}

# Run tests.
MONGODB_DATABASE="llama_index_test_db" \
MONGODB_COLLECTION="llama_index_test_vectorstore" \
MONGODB_INDEX="vector_index" \
uv run pytest -v tests
