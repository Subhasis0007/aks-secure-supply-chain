# Signed, Sealed, Deployed - AKS Secure Supply Chain

[![CI](https://github.com/Subhasis0007/aks-secure-supply-chain/actions/workflows/ci.yml/badge.svg)](https://github.com/Subhasis0007/aks-secure-supply-chain/actions/workflows/ci.yml)
[![Live demo](https://img.shields.io/badge/live-demo-brightgreen)](https://subhasis0007.github.io/aks-secure-supply-chain/)

> **Only verified images run on AKS.** Every image is scanned, given an SBOM, signed keylessly, attested with provenance, and checked again at admission. Unsigned or tampered images are denied.
>
> By Subhasis Nanda, Bengaluru - Azure production background, AZ-400. Honest scope: CI + live demo are real and public; the AKS cluster itself is Terraform/Helm code you apply with your own Azure subscription (no cloud spend was used to build this).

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
                          | GitHub Actions | CI the recruiter can open and verify - green runs are public evidence |
                          | Docker | Reproducible, non-root image with healthcheck |
                          | Trivy | Finds known CVEs before release |
                          | Syft SBOM | Ingredient list of the image; answer 'are we affected?' in minutes |
                          | Cosign / Sigstore | Keyless signing with GitHub OIDC identity - no private key to leak |
                          | SLSA provenance | Tamper-evident record: repo + commit + builder that produced the image |
                          | Kyverno | Admission gate inside Kubernetes: unsigned images never start |
                          | Argo CD | GitOps deploy to AKS; cluster state always matches Git |
                          | Helm + Terraform | Repeatable AKS + app install; OIDC/Workload Identity, no stored Azure secrets |
                          | Prometheus/Grafana | /metrics endpoint, probes, SLO dashboards |
                          
                          ## Flows
                          - **Request flow:** user -> Service -> pod -> `GET /healthz`, `GET /readyz`, `GET /metrics`, `GET /verify?image=...` (demo policy check).
                          - **CI/CD flow:** push -> test -> build -> scan -> SBOM -> push GHCR -> Cosign sign -> verify signature in CI -> (AKS) Argo CD sync.
                          - **Deployment flow:** Git change -> Argo CD -> Kyverno verifies signature + provenance -> pod admitted or denied.
                          - **Observability:** structured health/readiness, Prometheus-style metrics, Grafana dashboard JSON placeholder in `observability/`.
                          - **Security:** non-root, read-only policy, least-privilege workflow permissions, OIDC instead of long-lived secrets, admission denial for unsigned images.
                          - **Cost:** $0 for CI/demo (GitHub-hosted). AKS demo node pool in Terraform is 1 small node; delete the resource group after a demo to stop cost.
                          
                          ## What a recruiter sees in 2 minutes
                          1. Live demo page: click **Unsigned image** -> DENIED. Click **Signed image** -> ADMITTED, with SBOM/provenance evidence.
                          2. Green GitHub Actions run: tests, build, scan, SBOM artifact, signed image.
                          3. This README diagram + Kyverno policy that enforces it in the cluster.
                          
                          ## Better than the projects I researched - in 3 named ways
                          1. **Negative proof, not just happy path:** policy tests + live simulator show an unsigned image being denied (most demos only show a successful deploy).
                          2. **Public evidence chain:** signed GHCR image + SBOM artifact + green CI + live demo URL anyone can verify without my laptop or Azure account.
                          3. **Azure/AKS-specific, not generic:** Terraform AKS with OIDC issuer, Helm chart, Argo CD app, and AZ-400-style approvals/audit - matched to Azure DevOps/SRE job descriptions.
                          
                          ## Inspirations (credited, original implementation)
                          Azure-Samples/aks-store-demo, OpenTelemetry Demo, Backstage, Argo Rollouts, Kyverno and Sigstore/Cosign documentation. No code copied from those projects.
                          
                          ## Run locally
                          ```bash
                          python3 app/main.py
                          curl localhost:8080/healthz
                          curl "localhost:8080/verify?image=ghcr.io/subhasis0007/aks-secure-supply-chain:latest&signed=true"
                          python3 -m unittest discover -s tests -v
                          ```
                          
                          ## Interview questions this prepares me for
                          How do you prove an image came from your pipeline? What is an SBOM and when do you use it? Keyless signing vs stored keys? Admission controllers vs CI checks - why both? SLSA levels? How do you stop a compromised registry credential? OIDC federation to Azure without secrets? Rollback when a signed image is still bad (Argo CD + SLO gates)?
                          
                          ## Roadmap
                          - [ ] Deploy to a real AKS cluster and record the denial screenshot
                          - [ ] ACR + Azure Policy / Ratify verification
                          - [ ] Vulnerability SLA dashboard from Trivy + SBOM diffs
                          - [ ] SLSA Level 3 builder + dependency review gates
                          # aks-secure-supply-chain
Signed, sealed, deployed: SBOM + Cosign keyless signing + SLSA provenance + Kyverno admission for AKS. Only verified images run. Live demo, CI evidence, Terraform/Helm.
