import boto3
import argparse
import sys
from botocore.exceptions import ClientError

def simulate_breach_and_audit(region="us-east-1", vpc_id=None):
    print("[BREACH] Simulating an IAM compromise by attempting to open RDS and EFS Security Groups to the world...")
    ec2 = boto3.client('ec2', region_name=region)
    
    if not vpc_id:
        print("[ERROR] Please provide a VPC ID to locate relevant Security Groups.")
        return

    try:
        # Find all SGs for the VPC
        sgs = ec2.describe_security_groups(
            Filters=[{'Name': 'vpc-id', 'Values': [vpc_id]}]
        )['SecurityGroups']
        
        target_sgs = [sg for sg in sgs if 'rds-sg' in sg['GroupName'] or 'efs-sg' in sg['GroupName']]
        
        if not target_sgs:
            print(f"[WARNING] Could not identify specific RDS or EFS Security Groups in VPC {vpc_id} based on naming convention ('*rds-sg*', '*efs-sg*').")
            return
            
        passed_audit = True
            
        for sg in target_sgs:
            sg_id = sg['GroupId']
            sg_name = sg['GroupName']
            print(f"\n[AUDIT] Inspecting Security Group: {sg_name} ({sg_id})")
            
            # Step 1: Active Audit (Check if it's already failed open)
            failed_open = False
            for rule in sg['IpPermissions']:
                for ip_range in rule.get('IpRanges', []):
                    if ip_range.get('CidrIp') == '0.0.0.0/0':
                        failed_open = True
                        passed_audit = False
                        print(f"  [X] CRITICAL VULNERABILITY: {sg_name} is open to 0.0.0.0/0 on port(s) {rule.get('FromPort')}-{rule.get('ToPort')}!")
            
            if not failed_open:
                print(f"  [OK] Security Group is strictly scoped (No 0.0.0.0/0 ingress found).")
            
            # Step 2: Simulate Breach (Attempt to inject 0.0.0.0/0)
            print(f"  [INJECT] Attempting to maliciously open {sg_name} to 0.0.0.0/0 on port 22...")
            try:
                ec2.authorize_security_group_ingress(
                    GroupId=sg_id,
                    IpPermissions=[{
                        'IpProtocol': 'tcp',
                        'FromPort': 22,
                        'ToPort': 22,
                        'IpRanges': [{'CidrIp': '0.0.0.0/0', 'Description': 'Simulated Breach'}]
                    }]
                )
                print(f"  [X] BREACH SUCCESSFUL: Able to modify SG {sg_id}. In a real scenario, this IAM Role has too many permissions!")
                passed_audit = False
                
                # Cleanup immediately
                ec2.revoke_security_group_ingress(
                    GroupId=sg_id,
                    IpPermissions=[{
                        'IpProtocol': 'tcp',
                        'FromPort': 22,
                        'ToPort': 22,
                        'IpRanges': [{'CidrIp': '0.0.0.0/0'}]
                    }]
                )
                print("  [CLEANUP] Malicious rule revoked.")
                
            except ClientError as e:
                if e.response['Error']['Code'] == 'UnauthorizedOperation':
                    print("  [🛡️ GUARDRAIL ACTIVE] Action Denied. Simulated IAM compromise failed due to proper least-privilege scoping.")
                else:
                    print(f"  [ERROR] Unexpected API error: {e}")
                    
        print("\n==================================")
        if passed_audit:
            print("[RESULT] VALIDATION PASSED: Architecture is resilient against SG injection and has not 'failed open'.")
            sys.exit(0)
        else:
            print("[RESULT] VALIDATION FAILED: Vulnerabilities detected in Security Groups.")
            sys.exit(1)

    except ClientError as e:
        print(f"[ERROR] General AWS API Error: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Simulate Breach & Validate Guardrails for Lab 03")
    parser.add_argument("--vpc-id", required=True, help="VPC ID of the Lab-02 environment")
    
    args = parser.parse_args()
    simulate_breach_and_audit(vpc_id=args.vpc_id)
