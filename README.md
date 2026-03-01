# Lab 03: The Resilience & Security Arsenal

Welcome to **Lab 03**, the capstone of this hybrid-cloud portfolio series. 

While Lab 01 built the network backbone (VyOS BGP over IPsec) and Lab 02 deployed a highly scalable, stateful Kubernetes environment (EKS + Karpenter + RDS/EFS), **Lab 03 is designed to close the loop.** 

This lab introduces active **Chaos Engineering** and **Automated Security Auditing** to empirically prove that the architectures we built can withstand catastrophic failure and malicious intent.

## 🎯 Core Objectives
1. **Prove Resilience (Chaos Engineering)**: Actively break components of the architecture and watch the system self-heal without human intervention.
2. **Prove Security (Automated Validation)**: Ensure that our least-privilege IAM models and Zero-Trust Security Groups do not "fail open" during an incident.
3. **Continuous Compliance**: Generate a unified Markdown dashboard that reports the real-time health and security posture of the entire multi-lab environment.

---

📖 Project Overview

This lab serves as the Operational Excellence capstone for my infrastructure portfolio. It provides a modular "Arsenal" designed to audit, stress-test, and verify the resilience of the networks and clusters built in previous labs:

    Continuous Security Auditing: Automates static analysis of Infrastructure as Code (IaC) using Trivy to identify misconfigurations before deployment.

    Chaos Engineering: Injects controlled failures—such as BGP tunnel flaps and stateful pod deletions—to prove the self-healing capabilities of BGP HA and Karpenter.

    Zero-Trust Validation: Executes active breach simulations to verify that private data tiers (RDS/EFS) remain unreachable from public spaces, even during infrastructure instability.

    Modular Recovery Verification: Logs and monitors Recovery Time Objectives (RTO) to ensure the platform meets enterprise-grade availability standards.

---
## 🌪️ The Chaos Engine (`scripts/chaos.py`)
This Python utility leverages `boto3` and the `kubernetes` Python client to inject programmatic failure into the environment.

### 1. BGP Tunnel Flapping
```bash
python scripts/chaos.py --action bgp-flap --vpc-id <LAB_02_VPC_ID>
```
**What it does:** Uses Boto3 to inject a temporary `DENY` rule into the AWS Network ACL covering the VPN Gateway, explicitly blocking UDP ports 500 (IKE) and 4500 (NAT-T). 
**What it proves:** Simulates a hard physical cut on ISP 1. You will watch the BGP Hold Timers expire on the VyOS router, and traffic will seamlessly and autonomously drain from Tunnel 1 and reconverge onto Tunnel 2.

### 2. Stateful Pod Assassination
```bash
python scripts/chaos.py --action kill-pod
```
**What it does:** Uses the Kubernetes API to forcefully terminate the active FastAPI pod that is currently holding the connection to the RDS database and EFS filesystem.
**What it proves:** Validates the speed of the HorizontalPodAutoscaler (HPA) and Karpenter. A new pod will immediately spawn, successfully re-attach the EFS PersistentVolumeClaim, and re-establish the PostgreSQL connection via IRSA without missing a beat.

---

## 🛡️ Recovery Validation (`scripts/simulate_breach.py`)
```bash
python scripts/simulate_breach.py --vpc-id <LAB_02_VPC_ID>
```
**What it does:** Simulates an attacker who has compromised a low-level IAM role and is attempting to modify Security Groups to allow public (`0.0.0.0/0`) ingress to the private RDS database or EFS storage.
**What it proves:** Validates our "Exclusive Management Path" from Lab 02. The script will actively audit the SGs to ensure they haven't failed open, and it will confirm that AWS IAM guardrails successfully block the unauthorized modification attempt.

---

## 📊 Unified Audit Dashboard
Instead of manually clicking through the AWS Console, the environment state is validated autonomously.

```bash
bash scripts/audit_infrastructure.sh
```
This script queries both Lab 01 and Lab 02, outputting `compliance_dashboard.md`. It verifies:
- VPN Connection State and BGP Telemetry (Lab 01)
- Karpenter Node counts and active FastAPI Replicas (Lab 02)
- Asserts that `PubliclyAccessible` is `False` for the RDS instance (Lab 02)

## 🧠 Conclusion
By combining IaC (Terraform), dynamic compute (Karpenter), and active failure injection (Chaos Engine), this portfolio demonstrates a production-ready, Site Reliability Engineering (SRE) approach to modern cloud platforms. We don't just build it; we prove it works when things go wrong.
