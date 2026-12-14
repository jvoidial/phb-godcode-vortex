#!/usr/bin/env bash
set -euo pipefail

REPO=""
RESOURCE_GROUP=""
APP_NAME=""
SUBSCRIPTION=""
LOCATION="eastus"
SKU="F1"
CREATE_APP=0

usage() {
  cat <<'EOF'
Usage: scripts/azure_oidc_bootstrap.sh --repo OWNER/REPO --resource-group NAME --app-name NAME [options]

Creates a keyless GitHub Actions -> Azure deployment identity:
  - Entra app registration and service principal
  - GitHub OIDC federated credential for refs/heads/main
  - Contributor role on the resource group
  - GitHub Actions secrets used by the existing deploy workflow
  - Optional free-tier App Service plan and web app

Options:
  --subscription ID   Azure subscription to use (prompted if omitted)
  --location REGION   Azure region for --create-app (default: eastus)
  --sku SKU           App Service plan SKU for --create-app (default: F1)
  --create-app        Create the resource group, plan, and web app if missing
  -h, --help          Show this help

Requires: az CLI, gh CLI, and permission to create app registrations and role assignments.
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --repo) REPO="${2:-}"; shift 2 ;;
    --resource-group) RESOURCE_GROUP="${2:-}"; shift 2 ;;
    --app-name) APP_NAME="${2:-}"; shift 2 ;;
    --subscription) SUBSCRIPTION="${2:-}"; shift 2 ;;
    --location) LOCATION="${2:-}"; shift 2 ;;
    --sku) SKU="${2:-}"; shift 2 ;;
    --create-app) CREATE_APP=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown argument: $1" >&2; usage; exit 2 ;;
  esac
done

if [[ -z "$REPO" || -z "$RESOURCE_GROUP" || -z "$APP_NAME" ]]; then
  usage
  exit 2
fi

for tool in az gh; do
  command -v "$tool" >/dev/null 2>&1 || {
    echo "Missing required tool: $tool" >&2
    exit 1
  }
done

if ! az account show >/dev/null 2>&1; then
  echo "Signing in to Azure with a device code..."
  az login --use-device-code >/dev/null
fi

if [[ -n "$SUBSCRIPTION" ]]; then
  az account set --subscription "$SUBSCRIPTION"
fi

SUB_ID=$(az account show --query id -o tsv)
TENANT_ID=$(az account show --query tenantId -o tsv)

if ! az group show --name "$RESOURCE_GROUP" >/dev/null 2>&1; then
  if [[ "$CREATE_APP" -eq 1 ]]; then
    az group create --name "$RESOURCE_GROUP" --location "$LOCATION" >/dev/null
  else
    echo "Resource group '$RESOURCE_GROUP' was not found. Pass --create-app or create it first." >&2
    exit 1
  fi
fi

APP_DISPLAY_NAME="${APP_NAME}-github"
APP_ID=$(az ad app list --display-name "$APP_DISPLAY_NAME" --query "[0].appId" -o tsv)
if [[ -z "$APP_ID" ]]; then
  APP_ID=$(az ad app create \
    --display-name "$APP_DISPLAY_NAME" \
    --sign-in-audience AzureADMyOrg \
    --query appId -o tsv)
fi

SP_ID=$(az ad sp list --filter "appId eq '$APP_ID'" --query "[0].id" -o tsv)
if [[ -z "$SP_ID" ]]; then
  SP_ID=$(az ad sp create --id "$APP_ID" --query id -o tsv)
fi

FED_NAME="github-main"
if ! az ad app federated-credential list --id "$APP_ID" \
  --query "[?name=='$FED_NAME'].name" -o tsv | grep -q .; then
  az ad app federated-credential create --id "$APP_ID" --parameters "{
    \"name\": \"$FED_NAME\",
    \"issuer\": \"https://token.actions.githubusercontent.com\",
    \"subject\": \"repo:$REPO:ref:refs/heads/main\",
    \"audiences\": [\"api://AzureADTokenExchange\"]
  }" >/dev/null
fi

SCOPE="/subscriptions/$SUB_ID/resourceGroups/$RESOURCE_GROUP"
if ! az role assignment list --assignee-object-id "$SP_ID" --scope "$SCOPE" \
  --query "[0].id" -o tsv | grep -q .; then
  az role assignment create \
    --assignee-object-id "$SP_ID" \
    --assignee-principal-type ServicePrincipal \
    --role Contributor \
    --scope "$SCOPE" >/dev/null
fi

if [[ "$CREATE_APP" -eq 1 ]]; then
  PLAN_NAME="${APP_NAME}-plan"
  if ! az appservice plan show --name "$PLAN_NAME" --resource-group "$RESOURCE_GROUP" >/dev/null 2>&1; then
    az appservice plan create \
      --name "$PLAN_NAME" \
      --resource-group "$RESOURCE_GROUP" \
      --sku "$SKU" \
      --is-linux >/dev/null
  fi
  if ! az webapp show --name "$APP_NAME" --resource-group "$RESOURCE_GROUP" >/dev/null 2>&1; then
    az webapp create \
      --name "$APP_NAME" \
      --plan "$PLAN_NAME" \
      --resource-group "$RESOURCE_GROUP" \
      --runtime "PYTHON:3.12" >/dev/null
  fi
  az webapp config appsettings set \
    --name "$APP_NAME" \
    --resource-group "$RESOURCE_GROUP" \
    --settings SCM_DO_BUILD_DURING_DEPLOYMENT=true >/dev/null
fi

WORKFLOW=$(grep -rl "azure/login" .github/workflows 2>/dev/null | head -1 || true)
if [[ -z "$WORKFLOW" ]]; then
  echo "No azure/login workflow found in .github/workflows." >&2
  exit 1
fi

CLIENT_SECRET=$(grep -oE 'AZUREAPPSERVICE_CLIENTID_[A-F0-9]+' "$WORKFLOW" | head -1 || true)
TENANT_SECRET=$(grep -oE 'AZUREAPPSERVICE_TENANTID_[A-F0-9]+' "$WORKFLOW" | head -1 || true)
SUB_SECRET=$(grep -oE 'AZUREAPPSERVICE_SUBSCRIPTIONID_[A-F0-9]+' "$WORKFLOW" | head -1 || true)
CLIENT_SECRET=${CLIENT_SECRET:-AZURE_CLIENT_ID}
TENANT_SECRET=${TENANT_SECRET:-AZURE_TENANT_ID}
SUB_SECRET=${SUB_SECRET:-AZURE_SUBSCRIPTION_ID}

gh secret set "$CLIENT_SECRET" --repo "$REPO" --body "$APP_ID"
gh secret set "$TENANT_SECRET" --repo "$REPO" --body "$TENANT_ID"
gh secret set "$SUB_SECRET" --repo "$REPO" --body "$SUB_ID"

cat <<EOF
Azure OIDC bootstrap complete.

  Repository:        $REPO
  Subscription:      $SUB_ID
  Resource group:    $RESOURCE_GROUP
  Entra application: $APP_ID
  Service principal: $SP_ID

The deploy workflow now authenticates with a short-lived GitHub OIDC token.
No client secret is stored in GitHub.
EOF
