#!/usr/bin/env bash
# Download a DEM source COG from ordered bucket/key candidates.
# Usage: download_dem_source.sh <dest.tif> <bucket1> <key1> [<bucket2> <key2> ...]

set -euo pipefail

DEST="${1:?destination path required}"
AWS_BIN="${AWS_BIN:-aws}"
shift

if (( $# < 2 || $# % 2 != 0 )); then
  echo "usage: download_dem_source.sh <dest.tif> <bucket1> <key1> [<bucket2> <key2> ...]" >&2
  exit 2
fi

is_missing_object_error() {
  local err_file="$1"
  grep -Eiq '(\b404\b|NoSuchKey|Not[[:space:]]+Found|Key does not exist|NotFound)' "$err_file"
}

while (( $# > 0 )); do
  BUCKET="$1"
  KEY="$2"
  shift 2
  ERR_FILE="$(mktemp -t dem-aws-error-XXXXXX)"

  echo "[render] downloading s3://$BUCKET/$KEY" >&2
  if "$AWS_BIN" s3 cp --no-sign-request \
    --region eu-central-1 \
    --cli-read-timeout 30 --cli-connect-timeout 10 \
    "s3://$BUCKET/$KEY" "$DEST" 2>"$ERR_FILE"; then
    rm -f "$ERR_FILE"
    exit 0
  fi

  cat "$ERR_FILE" >&2
  if is_missing_object_error "$ERR_FILE" && (( $# > 0 )); then
    echo "[render] source object missing in $BUCKET; falling back to next DEM source" >&2
    rm -f "$ERR_FILE"
    continue
  fi

  rm -f "$ERR_FILE"
  exit 1
done

exit 1
