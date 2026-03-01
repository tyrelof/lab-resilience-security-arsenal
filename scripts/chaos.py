import boto3
import time
import argparse
from botocore.exceptions import ClientError
from kubernetes import client, config

def flap_bgp_tunnel(region="us-east-1", vpc_id=None, duration=30):
    print(f"[CHAOS] Initiating BGP Tunnel Flapping sequence...")
    ec2 = boto3.client('ec2', region_name=region)
    
    if not vpc_id:
        print("[ERROR] Please provide a VPC ID to locate the relevant Network ACL.")
        return

    try:
        # Find the default NACL for the VPC
        response = ec2.describe_network_acls(
            Filters=[{'Name': 'vpc-id', 'Values': [vpc_id]}]
        )
        if not response['NetworkAcls']:
            print(f"[ERROR] No NACLs found for VPC {vpc_id}")
            return
            
        nacl_id = response['NetworkAcls'][0]['NetworkAclId']
        print(f"[INFO] Target Network ACL identified: {nacl_id}")

        # Inject a Deny rule for UDP 500 (IKE) and 4500 (NAT-T) to disrupt IPsec/BGP
        print("[CHAOS] Injecting temporary DENY rules for IPsec (UDP 500/4500)...")
        ec2.create_network_acl_entry(
            NetworkAclId=nacl_id,
            RuleNumber=1,
            Protocol='17', # UDP
            RuleAction='deny',
            Egress=False,
            CidrBlock='0.0.0.0/0',
            PortRange={'From': 500, 'To': 500}
        )
        ec2.create_network_acl_entry(
            NetworkAclId=nacl_id,
            RuleNumber=2,
            Protocol='17', # UDP
            RuleAction='deny',
            Egress=False,
            CidrBlock='0.0.0.0/0',
            PortRange={'From': 4500, 'To': 4500}
        )
        
        print(f"[INFO] BGP packets are now being dropped. Waiting {duration} seconds to allow Hold Timers to expire and failover to occur...")
        time.sleep(duration)
        
    except ClientError as e:
        print(f"[ERROR] AWS API Error: {e}")
    finally:
        # ALWAYS cleanup
        print("[CLEANUP] Removing DENY rules to restore Tunnel 1...")
        try:
             ec2.delete_network_acl_entry(NetworkAclId=nacl_id, RuleNumber=1, Egress=False)
             ec2.delete_network_acl_entry(NetworkAclId=nacl_id, RuleNumber=2, Egress=False)
             print("[SUCCESS] BGP tunnel restored. Reconvergence should begin.")
        except Exception as e:
             print(f"[FATAL] Failed to clean up NACL entries. Manual intervention required on NACL {nacl_id}: {e}")

def kill_stateful_pod(namespace="default", label_selector="app=fastapi"):
    print(f"[CHAOS] Initiating Stateful Pod Assassination...")
    try:
        config.load_kube_config()
        v1 = client.CoreV1Api()
        
        pods = v1.list_namespaced_pod(namespace, label_selector=label_selector)
        if not pods.items:
            print(f"[ERROR] No pods found matching label {label_selector} in namespace {namespace}")
            return
            
        target_pod = pods.items[0].metadata.name
        print(f"[CHAOS] Identified active pod {target_pod}. Executing termination...")
        
        v1.delete_namespaced_pod(target_pod, namespace)
        print(f"[SUCCESS] Pod {target_pod} terminated. Watch 'kubectl get pods' to verify HPA/Deployment recovery and EFS PVC re-attachment.")
        
    except Exception as e:
        print(f"[ERROR] Kubernetes API Error: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Chaos Engine for Lab 03")
    parser.add_argument("--action", choices=["bgp-flap", "kill-pod"], required=True, help="Chaos action to execute")
    parser.add_argument("--vpc-id", help="VPC ID required for bgp-flap")
    
    args = parser.parse_args()
    
    if args.action == "bgp-flap":
        flap_bgp_tunnel(vpc_id=args.vpc_id)
    elif args.action == "kill-pod":
        kill_stateful_pod()
