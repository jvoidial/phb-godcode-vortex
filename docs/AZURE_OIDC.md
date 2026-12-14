# Keyless Azure deployment

The Azure deploy workflow authenticates with GitHub OIDC, not a client secret.
The only Azure requirement is a subscription with permission to create a
service principal and a role assignment. Azure's free tier is enough; premium
Azure is not required.

Xbox and Epic Games developer accounts do not include an Azure subscription.
Use a Microsoft account that has an Azure subscription, including the free
tier, for the steps below.

## Why the workflow says "No subscriptions found"

`azure/login@v2` received a valid GitHub OIDC token, but the service principal
is not assigned to a subscription. Fix that by granting the identity a role on
the subscription or resource group.

## One-time bootstrap

```bash
az login --use-device-code
gh auth login

./scripts/azure_oidc_bootstrap.sh \
  --repo jvoidial/phb-godcode-vortex \
  --resource-group phb-rg \
  --app-name phb-godcode-vortex \
  --create-app
```

For the API repository:

```bash
./scripts/azure_oidc_bootstrap.sh \
  --repo jvoidial/phb-api \
  --resource-group phb-rg \
  --app-name phb-api \
  --create-app
```

The script:

1. Signs in with a device code, so no password or client secret is stored.
2. Creates or reuses an Entra app registration and service principal.
3. Adds a federated credential for `repo:OWNER/REPO:ref:refs/heads/main`.
4. Grants `Contributor` on the resource group.
5. Optionally creates a free-tier `F1` Linux App Service plan and web app.
6. Writes the client ID, tenant ID, and subscription ID to GitHub Actions
   secrets using the names already referenced by the deploy workflow.

If `F1` is unavailable in the chosen region, pass `--sku B1` or another SKU.

## Verify

Rerun the failed workflow from the Actions tab, or push to `main`. The deploy
job should now log in and deploy without any stored Azure key.

## Scope

The script grants `Contributor` on the resource group, not the whole
subscription. To narrow it further, create a custom role or assign the role to
the individual web app after the first deployment.
