# Signed, Sealed, Deployed - AKS Secure Supply Chain

[![CI](https://github.com/Subhasis0007/aks-secure-supply-chain/actions/workflows/ci.yml/badge.svg)](https://github.com/Subhasis0007/aks-secure-supply-chain/actions/workflows/ci.yml)
[![Live demo](https://img.shields.io/badge/live-demo-brightgreen)](https://subhasis0007.github.io/aks-secure-supply-chain/)

**Live demo:** https://subhasis0007.github.io/aks-secure-supply-chain/

> **Only verified images run on AKS.** Every image is scanned, given an SBOM, signed keylessly, attested with provenance, and checked again at admission. Unsigned or tampered images are denied.
>
> By Subhasis Nanda, Bengaluru - Azure production background, AZ-400. Honest scope: CI, signed GHCR image and live demo are real and public; the AKS cluster is Terraform/Helm code you apply with your own Azure subscription (no cloud spend was used to build this).

## The problem in simple words
Most pipelines build an image and deploy it. Nobody can prove: Who built this image? From which commit? What is inside it? Was it changed after the build? One compromised dependency or leaked registry credential and production runs attacker code. Product companies now ask exactly this in DevOps/SRE interviews (SBOM, SLSA, Sigstore, admission control).

## Architecture
```mermaid
flowchart LR
  A[Developer push] --> B[GitHub Actions CI]
  B --> C[Unit tests]
  C --> D[Docker build]
  D --> E[Trivy vulnerability scan]
  E --> F[Syft SBOM - list of ingredients]
  F --> G[Push image to GHCR / ACR]
  G --> H[Cosign keyless sign - OIDC, no stored keys]
  H --> I[SLSA provenance attestation]
  I --> J[Argo CD sync to AKS]
  J --> K{Kyverno admission: signature valid?}
  K -->|yes| L[Pod runs]
  K -->|no| M[DENIED - unsigned/tampered]
  L --> N[Prometheus + Grafana + /metrics]
```

## Each tool and why
| Tool | Why it is here |
|---|---|
| GitHub Actions | CI a recruiter can open and verify - green runs are public evidence |
| Docker | Reproducible, non-root image with healthcheck |
| Trivy | Finds known CVEs before release |
| Syft SBOM | Ingredient list of the image; answer 'are we affected?' in minutes |
| Cosign / Sigstore | Keyless signing with GitHub OIDC identity - no private key to leak |
| SLSA provenance | Tamper-evident record: repo + commit + builder that produced the image |
| Kyverno | Admission gate inside Kubernetes: unsigned images never start |
| Argo CD | GitOps deploy to AKS; cluster state always matches Git |
| Helm + Terraform | Repeatable AKS + app install; OIDC/Workload Identity, no stored Azure secrets |
| Prometheus/Grafana | /metrics endpoint, probes, admission-decision dashboard |

## Flows
- **Request:** user -> Service -> pod -> `/healthz`, `/readyz`, `/metrics`, `/verify?image=...&signed=true`.
- **CI/CD:** push -> test -> build -> smoke test -> scan -> SBOM -> push GHCR -> Cosign sign -> verify -> provenance -> Argo CD sync.
- **Deployment:** Git change -> Argo CD -> Kyverno verifies signature -> pod admitted or denied.
- **Observability:** Prometheus annotations, /metrics, Grafana dashboard in `observability/`; alert on denied decisions.
- **Security:** non-root, read-only root FS, dropped capabilities, least-privilege workflow permissions, OIDC instead of long-lived secrets.
- **Cost:** $0 for CI/demo. Terraform demo is 1 small AKS node; delete the resource group after a demo.

## Recruiter demo (2 minutes)
1. Live demo: click **Unsigned image** -> DENIED. Click **Signed image** -> ADMITTED.
2. Green GitHub Actions run: tests, build, scan, SBOM artifact, signed image, provenance.
3. Kyverno policy + Terraform/Helm that enforce the same rule on AKS.

## Better than researched projects - 3 named ways
1. **Negative proof:** tests + live simulator show unsigned/untrusted images denied, not only a happy-path deploy.
2. **Public evidence chain:** signed GHCR image + SBOM + provenance + green CI + live URL, verifiable without my laptop/Azure account.
3. **Azure/AKS-specific:** Terraform AKS+ACR with OIDC/Workload Identity, Helm, Argo CD, AZ-400 practices - matched to Azure DevOps/SRE JDs.

## Inspirations (credited, original implementation)
Azure-Samples/aks-store-demo, OpenTelemetry Demo, Backstage, Argo Rollouts, Kyverno and Sigstore/Cosign docs. No code copied.

## Run locally
```bash
python3 app/main.py
curl localhost:8080/healthz
curl "localhost:8080/verify?image=ghcr.io/subhasis0007/aks-secure-supply-chain:latest&signed=true"
python3 -m unittest discover -s tests -v
```

## Interview questions this prepares me for
Prove an image came from your pipeline? SBOM use cases? Keyless signing vs stored keys? Admission control vs CI checks - why both? SLSA levels? Compromised registry credential? OIDC federation to Azure? Rollback of a signed-but-bad image?

## Roadmap
- [ ] Real AKS deploy + denial screenshot
- [ ] ACR + Ratify/Azure Policy verification
- [ ] Vulnerability SLA dashboard from Trivy + SBOM diffs

## Real deployment, $0 - Floci Azure emulator (2026-12-27)
Honest scope: this is NOT real Azure cloud. It is [floci-az](https://github.com/floci-io/floci-az) (MIT, free, no account) emulating Azure APIs on localhost:4577, backed by **real k3s Kubernetes** for AKS and **real registry:2** for ACR. The same Terraform/Helm/Kyverno code targets real AKS by changing endpoint/credentials (see `terraform/` vs `floci/terraform/`).

**Proof - green workflow:** https://github.com/Subhasis0007/aks-secure-supply-chain/actions/runs/52144036476 (1m33s, evidence artifact `floci-evidence`)

| Evidence | Real result |
|---|---|
| Kubernetes node | `aks-secure-supply-agentpool` Ready, v1.37.2+k3s1 |
| Signed app pod | `secure-supply-chain-686d5dbf55-g7h6f` 1/1 Running |
| Health | `{"status": "ok", "service": "aks-secure-supply-chain"}` |
| Load test | 500 requests, 0 errors (0.00%), p50 2.6ms, **p95 4.3ms**, max 8.0ms |
| Unsigned image | **DENIED by Kyverno**: `image attestors verification failed ... tag 'unsigned' was not found` |
| Multi-cloud bonus | Floci AWS job green: S3 bucket + object, SQS queue created via AWS CLI |
| Cost | $0 - GitHub Actions + local emulator, no Azure subscription |

Note: Terraform apply against the emulator exited with an error in this run, so the workflow's documented ARM REST fallback created RG/ACR/AKS and fetched kubeconfig; logs/evidence show which path ran. Fixing Terraform-to-emulator parity is a roadmap item - not hidden.

Run locally:
```bash
docker compose -f floci/docker-compose.yml up -d
# then trigger .github/workflows/floci-azure-deploy.yml or follow its steps
```
