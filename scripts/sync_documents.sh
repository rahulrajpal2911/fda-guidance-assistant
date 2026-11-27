#!/usr/bin/env bash
# sync_documents.sh: upload the FDA PDFs from corpus/ to the S3 corpus bucket
# Usage: ./scripts/sync_documents.sh <BUCKET_NAME>
set -euo pipefail

BUCKET="${1:?Usage: sync_documents.sh <bucket-name>}"
CORPUS_DIR="$(dirname "$0")/../corpus"

echo "Syncing PDFs from ${CORPUS_DIR} to s3://${BUCKET}/"

aws s3 sync \
  --exclude "*" \
  --include "*.pdf" \
  --sse AES256 \
  --no-progress \
  "${CORPUS_DIR}/" \
  "s3://${BUCKET}/"

echo "Done. Files in bucket:"
aws s3 ls "s3://${BUCKET}/" --human-readable
