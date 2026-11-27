#!/usr/bin/env bash
# get_token.sh: print a Cognito ID token for testing the API by hand
# Usage: ./scripts/get_token.sh <user-pool-id> <client-id> <username> <password>
set -euo pipefail

USER_POOL_ID="${1:?user-pool-id required}"
CLIENT_ID="${2:?client-id required}"
USERNAME="${3:?username required}"
PASSWORD="${4:?password required}"
REGION="${AWS_DEFAULT_REGION:-ap-south-1}"

RESULT=$(aws cognito-idp initiate-auth \
  --region "${REGION}" \
  --auth-flow USER_SRP_AUTH \
  --client-id "${CLIENT_ID}" \
  --auth-parameters "USERNAME=${USERNAME},SRP_A=$(python3 -c "import os; print(os.urandom(32).hex())")" \
  2>&1 || true)

# Fall back to ALLOW_USER_PASSWORD_AUTH if SRP not configured
TOKEN=$(aws cognito-idp initiate-auth \
  --region "${REGION}" \
  --auth-flow USER_PASSWORD_AUTH \
  --client-id "${CLIENT_ID}" \
  --auth-parameters "USERNAME=${USERNAME},PASSWORD=${PASSWORD}" \
  --query "AuthenticationResult.IdToken" \
  --output text)

echo "${TOKEN}"
