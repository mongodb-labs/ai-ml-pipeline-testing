#!/bin/bash

set -eu

# Install the Go toolchain that langchaingo's go.mod asks for. The Evergreen
# hosts do not reliably provide it under /opt/golang, so download it from
# go.dev. Prefer the `toolchain` line, then fall back to the `go` line.
GO_VERSION="$(awk '$1 == "toolchain" {print $2; exit}' go.mod)"
if [ -z "$GO_VERSION" ]; then
  GO_VERSION="go$(awk '$1 == "go" {print $2; exit}' go.mod)"
fi

case "$(uname -m)" in
x86_64) GO_ARCH="amd64" ;;
aarch64 | arm64) GO_ARCH="arm64" ;;
*)
  echo "Unsupported architecture: $(uname -m)" >&2
  exit 1
  ;;
esac

GO_INSTALL_DIR="$(pwd)/.go-install"
mkdir -p "$GO_INSTALL_DIR"
curl -fsSL --retry 5 --retry-all-errors \
  "https://go.dev/dl/${GO_VERSION}.linux-${GO_ARCH}.tar.gz" |
  tar -xz -C "$GO_INSTALL_DIR"

export GOROOT="$GO_INSTALL_DIR/go"
export PATH="$GOROOT/bin:$PATH"
# Use exactly the toolchain installed above; never download another.
export GOTOOLCHAIN=local
go version

cd vectorstores/mongovector

# TODO(GODRIVER-3606): Update expected error in LangChainGo test for
# non-tokenized filter.
go test -v -failfast -race -shuffle=on \
  -skip "TestStore_SimilaritySearch_NonExactQuery/with_non-tokenized_filter"
