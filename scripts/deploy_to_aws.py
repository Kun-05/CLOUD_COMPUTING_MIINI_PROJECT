"""
One-Command AWS Deployment Script (Pure boto3 — No AWS SAM CLI required).

Creates/updates in ap-southeast-1:
  1. Private S3 bucket (Block Public Access enabled)
  2. Least-privilege IAM Role for Lambda (CloudWatch Logs + S3 bucket access)
  3. Least-privilege IAM Role for Step Functions (Invoke Worker & Aggregator Lambdas)
  4. AWS Lambda: retailrocket-clickstream-worker (Python 3.12, 512 MB, 120s)
  5. AWS Lambda: retailrocket-clickstream-aggregator (Python 3.12, 512 MB, 120s)
  6. AWS Step Functions Standard State Machine: retailrocket-parallel-workflow

Prerequisites:
  Set AWS credentials in environment or ~/.aws/credentials:
    $env:AWS_ACCESS_KEY_ID = "..."
    $env:AWS_SECRET_ACCESS_KEY = "..."
    $env:AWS_DEFAULT_REGION = "ap-southeast-1"

Usage:
  python scripts/deploy_to_aws.py --bucket retailrocket-cloud-npc-2026 --region ap-southeast-1 --upload-batches
"""

import argparse
import io
import json
import os
import time
import zipfile

import boto3
from botocore.exceptions import ClientError

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def zip_lambda_file(py_path: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write(py_path, arcname="lambda_function.py")
    return buf.getvalue()


def ensure_bucket(s3, bucket: str, region: str) -> None:
    try:
        s3.head_bucket(Bucket=bucket)
        print(f"[S3] Bucket already exists: {bucket}")
    except ClientError:
        params = {"Bucket": bucket}
        if region != "us-east-1":
            params["CreateBucketConfiguration"] = {"LocationConstraint": region}
        s3.create_bucket(**params)
        s3.put_public_access_block(
            Bucket=bucket,
            PublicAccessBlockConfiguration={
                "BlockPublicAcls": True,
                "IgnorePublicAcls": True,
                "BlockPublicPolicy": True,
                "RestrictPublicBuckets": True,
            },
        )
        print(f"[S3] Created private bucket: {bucket} ({region})")


def ensure_role(iam, role_name: str, service_principal: str, inline_policy_name: str, policy_doc: dict) -> str:
    assume_doc = {
        "Version": "2012-10-17",
        "Statement": [{
            "Effect": "Allow",
            "Principal": {"Service": service_principal},
            "Action": "sts:AssumeRole",
        }],
    }
    try:
        role_arn = iam.get_role(RoleName=role_name)["Role"]["Arn"]
        print(f"[IAM] Role exists: {role_name}")
    except ClientError:
        role_arn = iam.create_role(
            RoleName=role_name,
            AssumeRolePolicyDocument=json.dumps(assume_doc),
            Description=f"Least-privilege role for Retailrocket Mini-Project ({role_name})",
        )["Role"]["Arn"]
        print(f"[IAM] Created role: {role_name}")
        time.sleep(8)  # Wait for IAM propagation

    iam.put_role_policy(
        RoleName=role_name,
        PolicyName=inline_policy_name,
        PolicyDocument=json.dumps(policy_doc),
    )
    return role_arn


def ensure_lambda(lam, func_name: str, role_arn: str, py_path: str, memory_mb: int = 512) -> str:
    code_bytes = zip_lambda_file(py_path)
    try:
        lam.get_function(FunctionName=func_name)
        lam.update_function_code(FunctionName=func_name, ZipFile=code_bytes)
        lam.get_waiter("function_updated_v2").wait(FunctionName=func_name)
        resp = lam.update_function_configuration(
            FunctionName=func_name,
            Role=role_arn,
            Runtime="python3.12",
            Handler="lambda_function.lambda_handler",
            Timeout=120,
            MemorySize=memory_mb,
        )
        lam.get_waiter("function_updated_v2").wait(FunctionName=func_name)
        print(f"[LAMBDA] Updated: {func_name}")
        return resp["FunctionArn"]
    except ClientError:
        resp = lam.create_function(
            FunctionName=func_name,
            Runtime="python3.12",
            Role=role_arn,
            Handler="lambda_function.lambda_handler",
            Code={"ZipFile": code_bytes},
            Timeout=120,
            MemorySize=memory_mb,
            Publish=True,
        )
        lam.get_waiter("function_active_v2").wait(FunctionName=func_name)
        print(f"[LAMBDA] Created: {func_name}")
        return resp["FunctionArn"]


def ensure_state_machine(sfn, sm_name: str, role_arn: str, worker_arn: str, agg_arn: str) -> str:
    asl_path = os.path.join(ROOT, "infrastructure", "step_functions_asl.json")
    with open(asl_path, "r", encoding="utf-8") as f:
        definition = f.read()
    definition = definition.replace("${WorkerFunctionArn}", worker_arn)
    definition = definition.replace("${AggregatorFunctionArn}", agg_arn)

    # Check if state machine already exists
    existing_arn = None
    for page in sfn.get_paginator("list_state_machines").paginate():
        for sm in page["stateMachines"]:
            if sm["name"] == sm_name:
                existing_arn = sm["stateMachineArn"]
                break

    if existing_arn:
        sfn.update_state_machine(stateMachineArn=existing_arn, definition=definition, roleArn=role_arn)
        print(f"[SFN] Updated State Machine: {existing_arn}")
        return existing_arn
    else:
        resp = sfn.create_state_machine(
            name=sm_name,
            definition=definition,
            roleArn=role_arn,
            type="STANDARD",
        )
        print(f"[SFN] Created State Machine: {resp['stateMachineArn']}")
        return resp["stateMachineArn"]


def upload_folder(s3, local_dir: str, bucket: str, prefix: str) -> None:
    if not os.path.isdir(local_dir):
        print(f"[SKIP] Missing local folder: {local_dir}")
        return
    files = sorted(f for f in os.listdir(local_dir) if f.endswith(".csv") and not f.startswith("_"))
    for idx, fname in enumerate(files, 1):
        key = f"{prefix.strip('/')}/{fname}"
        s3.upload_file(os.path.join(local_dir, fname), bucket, key)
        if idx % 10 == 0 or idx == len(files):
            print(f"[S3] Uploaded {idx}/{len(files)} -> s3://{bucket}/{key}")


def main():
    parser = argparse.ArgumentParser(description="Deploy Retailrocket Serverless stack to AWS using boto3.")
    parser.add_argument("--bucket", required=True, help="Globally unique S3 bucket name")
    parser.add_argument("--region", default="ap-southeast-1")
    parser.add_argument("--upload-batches", action="store_true", help="Upload prepared batches to S3")
    args = parser.parse_args()

    session = boto3.Session(region_name=args.region)
    sts = session.client("sts")
    ident = sts.get_caller_identity()
    print(f"[AWS] Account={ident['Account']} | ARN={ident['Arn']} | Region={args.region}")

    s3 = session.client("s3")
    iam = session.client("iam")
    lam = session.client("lambda")
    sfn = session.client("stepfunctions")

    ensure_bucket(s3, args.bucket, args.region)

    lambda_policy = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Action": ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"],
                "Resource": "arn:aws:logs:*:*:*",
            },
            {
                "Effect": "Allow",
                "Action": ["s3:GetObject", "s3:PutObject", "s3:ListBucket"],
                "Resource": [f"arn:aws:s3:::{args.bucket}", f"arn:aws:s3:::{args.bucket}/*"],
            },
        ],
    }
    lambda_role_arn = ensure_role(
        iam, "retailrocket-lambda-exec-role", "lambda.amazonaws.com",
        "RetailrocketLambdaS3LogsPolicy", lambda_policy
    )

    worker_arn = ensure_lambda(
        lam, "retailrocket-clickstream-worker", lambda_role_arn,
        os.path.join(ROOT, "lambdas", "worker", "lambda_function.py"), memory_mb=512
    )
    agg_arn = ensure_lambda(
        lam, "retailrocket-clickstream-aggregator", lambda_role_arn,
        os.path.join(ROOT, "lambdas", "aggregator", "lambda_function.py"), memory_mb=512
    )

    sfn_policy = {
        "Version": "2012-10-17",
        "Statement": [{
            "Effect": "Allow",
            "Action": ["lambda:InvokeFunction"],
            "Resource": [worker_arn, agg_arn],
        }],
    }
    sfn_role_arn = ensure_role(
        iam, "retailrocket-sfn-exec-role", "states.amazonaws.com",
        "RetailrocketSfnInvokeLambdaPolicy", sfn_policy
    )

    sm_arn = ensure_state_machine(sfn, "retailrocket-parallel-workflow", sfn_role_arn, worker_arn, agg_arn)

    if args.upload_batches:
        upload_folder(s3, os.path.join(ROOT, "data", "batches_full_100k"), args.bucket, "input/full_100k")
        upload_folder(s3, os.path.join(ROOT, "data", "batches_exp2_10k"), args.bucket, "input/exp2_10k")
        upload_folder(s3, os.path.join(ROOT, "data", "batches_exp2_50k"), args.bucket, "input/exp2_50k")
        upload_folder(s3, os.path.join(ROOT, "data", "batches_exp2_100k"), args.bucket, "input/exp2_100k")

    print("\n=== DEPLOYMENT COMPLETE ===")
    print(f"Bucket           : {args.bucket}")
    print(f"Worker ARN       : {worker_arn}")
    print(f"Aggregator ARN   : {agg_arn}")
    print(f"StateMachine ARN : {sm_arn}")
    print("\nNext — Run Experiment 1 (Concurrency = 1, 5, 10):")
    print(
        f'python scripts/run_benchmark.py --bucket {args.bucket} --prefix input/full_100k '
        f'--state-machine-arn {sm_arn} --experiment concurrency --concurrencies 1 5 10 --memories 512 --batch-size 100000 --repeats 3'
    )


if __name__ == "__main__":
    main()
