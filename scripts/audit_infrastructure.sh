#!/bin/bash
# ==============================================================================
# Unified Audit Script: Lab 01 & Lab 02 Validation
# Outputs a Markdown Compliance Dashboard
# ==============================================================================

set -e

LAB3_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LAB1_DIR="${LAB3_DIR}/../Lab-01-AWS-VyOS-VPN"
LAB2_DIR="${LAB3_DIR}/../Lab-02-EKS-Karpenter-Observability"
REPORT_FILE="${LAB3_DIR}/compliance_dashboard.md"

echo "Running Unified Infrastructure Audit..."
echo "# Security & Resilience Compliance Dashboard" > "$REPORT_FILE"
echo "Generated: $(date)" >> "$REPORT_FILE"
echo "" >> "$REPORT_FILE"

# --- 1. Lab 01: Hybrid VPN (BGP) ---
echo "## 🛡️ Lab 01: Hybrid BGP VPN Status" >> "$REPORT_FILE"
echo "Retrieving VPN metadata..."

cd "$LAB1_DIR/terraform" || exit 1
VPN_CONN_ID=$(terraform output -raw vpn_connection_id 2>/dev/null || echo "NOT_FOUND")

if [ "$VPN_CONN_ID" != "NOT_FOUND" ] && [ -n "$VPN_CONN_ID" ]; then
    VPN_STATE=$(aws ec2 describe-vpn-connections --vpn-connection-ids "$VPN_CONN_ID" --query 'VpnConnections[0].State' --output text 2>/dev/null || echo "UNKNOWN")
    BGP_STATUS_T1=$(aws ec2 describe-vpn-connections --vpn-connection-ids "$VPN_CONN_ID" --query 'VpnConnections[0].VgwTelemetry[0].Status' --output text 2>/dev/null || echo "UNKNOWN")
    BGP_STATUS_T2=$(aws ec2 describe-vpn-connections --vpn-connection-ids "$VPN_CONN_ID" --query 'VpnConnections[0].VgwTelemetry[1].Status' --output text 2>/dev/null || echo "UNKNOWN")
    
    echo "- **VPN Connection ID**: \`$VPN_CONN_ID\`" >> "$REPORT_FILE"
    echo "- **Connection State**: \`$VPN_STATE\`" >> "$REPORT_FILE"
    echo "- **BGP Tunnel 1**: \`$BGP_STATUS_T1\`" >> "$REPORT_FILE"
    echo "- **BGP Tunnel 2**: \`$BGP_STATUS_T2\`" >> "$REPORT_FILE"
else
    echo "- ❌ VPN Connection details could not be retrieved. Ensure Lab 01 is deployed." >> "$REPORT_FILE"
fi
echo "" >> "$REPORT_FILE"

# --- 2. Lab 02: EKS Karpenter & Stateful Workloads ---
echo "## 🛡️ Lab 02: Stateful EKS Environment Status" >> "$REPORT_FILE"
echo "Retrieving Kubernetes and AWS metadata..."

cd "$LAB2_DIR/terraform" || exit 1
CLUSTER_NAME=$(terraform output -raw cluster_name 2>/dev/null || echo "NOT_FOUND")
RDS_ENDPOINT=$(terraform output -raw rds_endpoint 2>/dev/null || echo "NOT_FOUND")

if [ "$CLUSTER_NAME" != "NOT_FOUND" ] && [ -n "$CLUSTER_NAME" ]; then
    echo "Updating kubeconfig..."
    # Suppress output of update-kubeconfig to avoid stderr polluting terminal
    aws eks update-kubeconfig --region us-east-1 --name "$CLUSTER_NAME" > /dev/null 2>&1
    
    NODE_COUNT=$(kubectl get nodes --no-headers 2>/dev/null | wc -l | tr -d ' ' || echo "0")
    FASTAPI_PODS=$(kubectl get pods -n default -l app=fastapi --no-headers 2>/dev/null | grep Running | wc -l | tr -d ' ' || echo "0")
    
    echo "- **EKS Cluster**: \`$CLUSTER_NAME\`" >> "$REPORT_FILE"
    echo "- **Active Nodes**: \`$NODE_COUNT\`" >> "$REPORT_FILE"
    echo "- **FastAPI Replicas (Running)**: \`$FASTAPI_PODS\`" >> "$REPORT_FILE"

    # RDS Verification
    if [ "$RDS_ENDPOINT" != "NOT_FOUND" ] && [ -n "$RDS_ENDPOINT" ]; then
       # Attempt to parse DB identifier from endpoint (assumes identifier.xxxx.region.rds.amazonaws.com)
       DB_ID=$(echo "$RDS_ENDPOINT" | cut -d'.' -f1)
       RDS_PUBLIC=$(aws rds describe-db-instances --db-instance-identifier "$DB_ID" --query 'DBInstances[0].PubliclyAccessible' --output text 2>/dev/null || echo "UNKNOWN")
       
       if [ "$RDS_PUBLIC" == "False" ]; then
           echo "- **RDS Security**: 🟢 Confirmed Private (PubliclyAccessible = False)" >> "$REPORT_FILE"
       else
           echo "- **RDS Security**: 🔴 FAILED (PubliclyAccessible = $RDS_PUBLIC)" >> "$REPORT_FILE"
       fi
    else
       echo "- ⚠️ RDS endpoint not found in Terraform outputs." >> "$REPORT_FILE"
    fi
else
    echo "- ❌ EKS Cluster details could not be retrieved. Ensure Lab 02 is deployed." >> "$REPORT_FILE"
fi

echo "" >> "$REPORT_FILE"
echo "---" >> "$REPORT_FILE"
echo "Report generated fully autonomously by the Unified Audit Script." >> "$REPORT_FILE"

echo "Audit complete! Run 'cat $REPORT_FILE' to view."
