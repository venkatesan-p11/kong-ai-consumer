# Kong AI Gateway 2.x onboarding with Terraform workspaces

One Issue Form, one Terraform root, one reusable module, four JSON contracts and four **local** Terraform workspaces (`dev`, `qa`, `preprod`, `prod`).

## Setup
1. Replace `gateway_id` in each `environments/<env>/onboarding.json` with the actual AI Gateway UUID.
2. Create GitHub secret `PR_TOKEN` (GitHub App installation token or fine-grained PAT with contents and pull-request write), and secret `KONNECT_TOKEN` for the issue workflow and each GitHub Environment.
3. Set `KONNECT_SERVER_URL` (Konnect API base URL for your region) at repository and environment level.
4. Provision a persistent **self-hosted** runner labeled `kong-terraform`. Install Terraform on the runner or permit setup-terraform to install it.
5. In each GitHub Environment, set `STATE_ROOT` to a persistent **absolute directory** such as `/srv/terraform-state/kong-ai`. It must be writable by the runner, outside GitHub's checkout directory, and protected. The backend uses `path=$STATE_ROOT/terraform.tfstate` and `workspace_dir=$STATE_ROOT/workspaces`, keeping local state outside the checkout. Use the same `STATE_ROOT` for all four workspaces so Terraform keeps them under one workspace state directory.
6. Protect the `prod` GitHub Environment with required reviewers. Set branch protections and require plan checks before merge.
7. Enable GitHub Actions to create PRs; test in DEV first.

## Workflow
- Submit an Issue and choose environment, Consumer and group action.
- `issue-onboarding.yml` reads `environments/<env>/onboarding.json`, updates that file, and opens a PR.
- Existing group list is posted as an Issue comment on open (first page only). GitHub Issue Form cannot show live Konnect dropdowns. For `existing`, enter a UUID and edit the Issue.
- `terraform.yml` plans changed environments and applies on merge to main using a local workspace on the persistent self-hosted runner.
- If Terraform module/root changes, all environments are planned, and merging may apply all environments. Require approvals.

## Local state caution
The local backend is not safe on ephemeral GitHub-hosted runners. `STATE_ROOT` must persist across jobs and runner restarts, and access must be serialized per environment. Back up the local state directory. If a runner is replaced without migrating its state, Terraform may attempt to recreate resources. Workspace separation is **state separation**, not security isolation.

## Existing resources
If Consumer `test` or Group `conusmergroup` already exists in Konnect, import it into the appropriate workspace state before applying. Do not blindly recreate an existing UUID. Existing group references in JSON only use `existing_group_id`, without creating or importing that group.

## Verification
Run `python -m unittest discover -s tests -v` locally. Live Terraform provider validation and Konnect API integration must be tested with your credentials.
