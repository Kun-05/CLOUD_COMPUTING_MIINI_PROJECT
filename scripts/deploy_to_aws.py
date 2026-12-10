"""
One-Command AWS Deployment Script (Pure boto3 — No AWS SAM CLI required).

Creates/updates in ap-southeast-1:
  1. Private S3 bucket (Block Public Access enabled)
  2. Least-privilege IAM Role for Lambda (CloudWatch Logs + S3 bucket access)
  3. Least-privilege IAM Role for Step Functions (Invoke Worker & Aggregator Lambdas)
  4. AWS Lambda: retailrocket-clickstream-worker (Python 3.12, 512 MB, 120s)
  5. AWS Lambda: retailrocket-clickstream-aggregator (Python 3.12, 512 MB, 120s)
  6. AWS Step Functions Standard State Machine: retailrocket-parallel-workflow
  7. Least-privilege IAM Role + AWS Lambda: retailrocket-dashboard-api (Python 3.12, 256 MB, 30s)
  8. Amazon API Gateway HTTP API (v2): retailrocket-dashboard-http-api (with CORS & throttling)

Prerequisites:
  Set AWS credentials in environment or ~/.aws/credentials:
    $env:AWS_ACCESS_KEY_ID = "..."
    $env:AWS_SECRET_ACCESS_KEY = "..."
    $env:AWS_DEFAULT_REGION = "ap-southeast-1"

Usage:
  python scripts/deploy_to_aws.py --bucket retailrocket-cloud-npc-2026 --region ap-southeast-1 --upload-batches --upload-results --run-passcode <YOUR_SECRET_PASSCODE> --deploy-frontend
"""

import argparse
import io
import json
import os
import time
import urllib.request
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


def ensure_lambda(lam, func_name: str, role_arn: str, py_path: str,
                  memory_mb: int = 512, timeout: int = 120, env_vars: dict | None = None) -> str:
    code_bytes = zip_lambda_file(py_path)
    config_kwargs = {
        "FunctionName": func_name,
        "Role": role_arn,
        "Runtime": "python3.12",
        "Handler": "lambda_function.lambda_handler",
        "Timeout": timeout,
        "MemorySize": memory_mb,
    }
    if env_vars is not None:
        config_kwargs["Environment"] = {"Variables": env_vars}

    try:
        lam.get_function(FunctionName=func_name)
        lam.update_function_code(FunctionName=func_name, ZipFile=code_bytes)
        lam.get_waiter("function_updated_v2").wait(FunctionName=func_name)
        resp = lam.update_function_configuration(**config_kwargs)
        lam.get_waiter("function_updated_v2").wait(FunctionName=func_name)
        print(f"[LAMBDA] Updated: {func_name}")
        return resp["FunctionArn"]
    except ClientError:
        create_kwargs = {
            "FunctionName": func_name,
            "Runtime": "python3.12",
            "Role": role_arn,
            "Handler": "lambda_function.lambda_handler",
            "Code": {"ZipFile": code_bytes},
            "Timeout": timeout,
            "MemorySize": memory_mb,
            "Publish": True,
        }
        if env_vars is not None:
            create_kwargs["Environment"] = {"Variables": env_vars}
        for attempt in range(1, 6):
            try:
                resp = lam.create_function(**create_kwargs)
                break
            except ClientError as exc:
                msg = str(exc)
                if "cannot be assumed" in msg and attempt < 5:
                    print(f"[LAMBDA] Waiting for IAM role propagation (attempt {attempt}/5)...")
                    time.sleep(4)
                else:
                    raise
        lam.get_waiter("function_active_v2").wait(FunctionName=func_name)
        print(f"[LAMBDA] Created: {func_name}")
        return resp["FunctionArn"]


def ensure_http_api(apigw, lam, account_id: str, region: str, api_name: str,
                    api_lambda_arn: str, allowed_origin: str = "*") -> str:
    """Create or update an API Gateway HTTP API (v2) wired to the Dashboard API Lambda."""
    cors_config = {
        "AllowOrigins": [allowed_origin],
        "AllowMethods": ["GET", "POST", "OPTIONS"],
        "AllowHeaders": ["content-type", "x-run-passcode"],
        "MaxAge": 3600,
    }

    existing_api = None
    for item in apigw.get_apis().get("Items", []):
        if item.get("Name") == api_name and item.get("ProtocolType") == "HTTP":
            existing_api = item
            break

    if existing_api:
        api_id = existing_api["ApiId"]
        api_endpoint = existing_api["ApiEndpoint"]
        apigw.update_api(ApiId=api_id, CorsConfiguration=cors_config)
        print(f"[APIGW] Updated HTTP API: {api_name} ({api_id})")
    else:
        resp = apigw.create_api(
            Name=api_name,
            ProtocolType="HTTP",
            CorsConfiguration=cors_config,
            Description="Serverless HTTP API for Retailrocket Clickstream Dashboard",
        )
        api_id = resp["ApiId"]
        api_endpoint = resp["ApiEndpoint"]
        print(f"[APIGW] Created HTTP API: {api_name} ({api_id})")

    # Ensure Lambda proxy integration (PayloadFormatVersion 2.0)
    integration_id = None
    for integ in apigw.get_integrations(ApiId=api_id).get("Items", []):
        if integ.get("IntegrationUri") == api_lambda_arn:
            integration_id = integ["IntegrationId"]
            break

    if not integration_id:
        integ_resp = apigw.create_integration(
            ApiId=api_id,
            IntegrationType="AWS_PROXY",
            IntegrationUri=api_lambda_arn,
            IntegrationMethod="POST",
            PayloadFormatVersion="2.0",
        )
        integration_id = integ_resp["IntegrationId"]
        print(f"[APIGW] Created Lambda integration: {integration_id}")

    # Ensure all API routes exist
    desired_routes = [
        "GET /",
        "GET /health",
        "GET /runs",
        "GET /summary",
        "GET /benchmarks",
        "POST /run",
        "GET /status",
    ]
    existing_routes = {
        r["RouteKey"] for r in apigw.get_routes(ApiId=api_id).get("Items", [])
    }
    target = f"integrations/{integration_id}"
    for route_key in desired_routes:
        if route_key not in existing_routes:
            apigw.create_route(ApiId=api_id, RouteKey=route_key, Target=target)
            print(f"[APIGW] Added route: {route_key}")

    # Ensure $default stage with AutoDeploy + rate-limiting (cost/spam guard)
    stage_settings = {
        "ThrottlingBurstLimit": 10,
        "ThrottlingRateLimit": 5.0,
    }
    existing_stages = {
        s["StageName"] for s in apigw.get_stages(ApiId=api_id).get("Items", [])
    }
    if "$default" in existing_stages:
        apigw.update_stage(
            ApiId=api_id,
            StageName="$default",
            AutoDeploy=True,
            DefaultRouteSettings=stage_settings,
        )
    else:
        apigw.create_stage(
            ApiId=api_id,
            StageName="$default",
            AutoDeploy=True,
            DefaultRouteSettings=stage_settings,
        )
        print("[APIGW] Created $default stage (AutoDeploy=True, Throttle=5 req/s)")

    # Grant API Gateway permission to invoke the API Lambda
    source_arn = f"arn:aws:execute-api:{region}:{account_id}:{api_id}/*/*"
    try:
        lam.add_permission(
            FunctionName=api_lambda_arn,
            StatementId=f"AllowApiGwInvoke-{api_id}",
            Action="lambda:InvokeFunction",
            Principal="apigateway.amazonaws.com",
            SourceArn=source_arn,
        )
        print("[LAMBDA] Added API Gateway invoke permission")
    except ClientError as exc:
        if exc.response.get("Error", {}).get("Code") != "ResourceConflictException":
            raise

    return api_endpoint


def upload_default_results(s3, bucket: str) -> None:
    """Upload pre-computed local summary & benchmark JSONs so the web dashboard loads immediately."""
    uploads = [
        (os.path.join(ROOT, "results", "real_full", "summary.json"), "results/real_full/summary.json"),
        (os.path.join(ROOT, "results", "benchmark_results.json"), "results/benchmark_results.json"),
    ]
    for local_path, s3_key in uploads:
        if os.path.isfile(local_path):
            s3.upload_file(
                local_path,
                bucket,
                s3_key,
                ExtraArgs={"ContentType": "application/json"},
            )
            print(f"[S3] Uploaded -> s3://{bucket}/{s3_key}")
        else:
            print(f"[SKIP] Missing local result file: {local_path}")


def zip_directory_bytes(folder_path: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for fname in sorted(os.listdir(folder_path)):
            fpath = os.path.join(folder_path, fname)
            if os.path.isfile(fpath):
                zf.write(fpath, arcname=fname)
    return buf.getvalue()


def deploy_amplify_frontend(amplify, app_name: str, branch_name: str, dashboard_dir: str) -> str:
    """Deploy dashboard/ (index.html + config.js) to AWS Amplify Hosting and return public HTTPS URL."""
    existing_app = None
    for app in amplify.list_apps().get("apps", []):
        if app.get("name") == app_name:
            existing_app = app
            break

    if existing_app:
        app_id = existing_app["appId"]
        default_domain = existing_app["defaultDomain"]
        print(f"[AMPLIFY] Using existing app: {app_name} ({app_id})")
    else:
        resp = amplify.create_app(
            name=app_name,
            platform="WEB",
            description="Retailrocket Serverless Clickstream Analytics Dashboard (Group Cloud_NPC)",
        )
        app_id = resp["app"]["appId"]
        default_domain = resp["app"]["defaultDomain"]
        print(f"[AMPLIFY] Created app: {app_name} ({app_id})")

    try:
        amplify.get_branch(appId=app_id, branchName=branch_name)
    except ClientError:
        amplify.create_branch(appId=app_id, branchName=branch_name)
        print(f"[AMPLIFY] Created branch: {branch_name}")

    zip_bytes = zip_directory_bytes(dashboard_dir)
    dep = amplify.create_deployment(appId=app_id, branchName=branch_name)
    job_id = dep["jobId"]
    upload_url = dep["zipUploadUrl"]

    req = urllib.request.Request(upload_url, data=zip_bytes, method="PUT")
    with urllib.request.urlopen(req, timeout=60) as resp:
        if resp.status not in (200, 201, 204):
            raise RuntimeError(f"Amplify zip upload failed with HTTP {resp.status}")

    amplify.start_deployment(appId=app_id, branchName=branch_name, jobId=job_id)
    print(f"[AMPLIFY] Deployment started (jobId={job_id})...")

    for _ in range(30):
        job = amplify.get_job(appId=app_id, branchName=branch_name, jobId=job_id)
        status = job["job"]["summary"]["status"]
        if status == "SUCCEED":
            print("[AMPLIFY] Deployment SUCCEEDED!")
            break
        if status in ("FAILED", "CANCELLED"):
            raise RuntimeError(f"Amplify deployment ended with status={status}")
        time.sleep(2)

    return f"https://{branch_name}.{default_domain}"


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
    parser.add_argument("--upload-results", action="store_true", help="Upload local summary & benchmark JSONs to S3 for dashboard")
    parser.add_argument("--run-passcode", default="", help="Optional secret passcode required for POST /run on public API")
    parser.add_argument("--allowed-origin", default="*", help="CORS Access-Control-Allow-Origin for public API (e.g. https://main.xxx.amplifyapp.com)")
    parser.add_argument("--deploy-frontend", action="store_true", help="Deploy dashboard/ to AWS Amplify Hosting (public HTTPS) and lock CORS automatically")
    parser.add_argument("--skip-api", action="store_true", help="Skip deploying the Dashboard API Lambda & API Gateway")
    args = parser.parse_args()

    session = boto3.Session(region_name=args.region)
    sts = session.client("sts")
    ident = sts.get_caller_identity()
    account_id = ident["Account"]
    print(f"[AWS] Account={account_id} | ARN={ident['Arn']} | Region={args.region}")

    s3 = session.client("s3")
    iam = session.client("iam")
    lam = session.client("lambda")
    sfn = session.client("stepfunctions")
    apigw = session.client("apigatewayv2")
    amplify = session.client("amplify")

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

    api_arn = None
    api_endpoint = None
    if not args.skip_api:
        exec_arn_wildcard = sm_arn.replace(":stateMachine:", ":execution:") + ":*"
        api_policy = {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Effect": "Allow",
                    "Action": ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"],
                    "Resource": "arn:aws:logs:*:*:*",
                },
                {
                    "Effect": "Allow",
                    "Action": ["s3:GetObject", "s3:ListBucket"],
                    "Resource": [f"arn:aws:s3:::{args.bucket}", f"arn:aws:s3:::{args.bucket}/*"],
                },
                {
                    "Effect": "Allow",
                    "Action": ["states:StartExecution"],
                    "Resource": [sm_arn],
                },
                {
                    "Effect": "Allow",
                    "Action": ["states:DescribeExecution"],
                    "Resource": [exec_arn_wildcard],
                },
            ],
        }
        api_role_arn = ensure_role(
            iam, "retailrocket-api-exec-role", "lambda.amazonaws.com",
            "RetailrocketApiReadS3AndRunSfnPolicy", api_policy
        )
        api_arn = ensure_lambda(
            lam,
            "retailrocket-dashboard-api",
            api_role_arn,
            os.path.join(ROOT, "lambdas", "api", "lambda_function.py"),
            memory_mb=256,
            timeout=30,
            env_vars={
                "BUCKET_NAME": args.bucket,
                "STATE_MACHINE_ARN": sm_arn,
                "OUTPUT_PREFIX": "output",
                "ALLOWED_ORIGIN": args.allowed_origin,
                "RUN_PASSCODE": args.run_passcode,
            },
        )
        api_endpoint = ensure_http_api(
            apigw,
            lam,
            account_id,
            args.region,
            "retailrocket-dashboard-http-api",
            api_arn,
            allowed_origin=args.allowed_origin,
        )
        config_js_path = os.path.join(ROOT, "dashboard", "config.js")
        with open(config_js_path, "w", encoding="utf-8") as f:
            f.write(
                "// Auto-generated by scripts/deploy_to_aws.py\n"
                f'window.DASHBOARD_CONFIG = {{\n  API_BASE_URL: "{api_endpoint}",\n}};\n'
            )
        print(f"[WEB] Updated dashboard/config.js -> {api_endpoint}")

    if args.upload_batches:
        upload_folder(s3, os.path.join(ROOT, "data", "batches_full_100k"), args.bucket, "input/full_100k")
        upload_folder(s3, os.path.join(ROOT, "data", "batches_exp2_10k"), args.bucket, "input/exp2_10k")
        upload_folder(s3, os.path.join(ROOT, "data", "batches_exp2_50k"), args.bucket, "input/exp2_50k")
        upload_folder(s3, os.path.join(ROOT, "data", "batches_exp2_100k"), args.bucket, "input/exp2_100k")

    if args.upload_results:
        upload_default_results(s3, args.bucket)

    public_web_url = None
    if args.deploy_frontend:
        public_web_url = deploy_amplify_frontend(
            amplify,
            app_name="retailrocket-clickstream-dashboard",
            branch_name="prod",
            dashboard_dir=os.path.join(ROOT, "dashboard"),
        )
        # Step 5: Automatically lock CORS to the live Amplify HTTPS origin if still "*"
        if api_arn and api_endpoint and args.allowed_origin == "*":
            lam.update_function_configuration(
                FunctionName="retailrocket-dashboard-api",
                Environment={
                    "Variables": {
                        "BUCKET_NAME": args.bucket,
                        "STATE_MACHINE_ARN": sm_arn,
                        "OUTPUT_PREFIX": "output",
                        "ALLOWED_ORIGIN": public_web_url,
                        "RUN_PASSCODE": args.run_passcode,
                    }
                },
            )
            lam.get_waiter("function_updated_v2").wait(FunctionName="retailrocket-dashboard-api")
            ensure_http_api(
                apigw,
                lam,
                account_id,
                args.region,
                "retailrocket-dashboard-http-api",
                api_arn,
                allowed_origin=public_web_url,
            )
            print(f"[CORS] Locked API CORS -> {public_web_url}")

    print("\n=== DEPLOYMENT COMPLETE ===")
    print(f"Bucket           : {args.bucket}")
    print(f"Worker ARN       : {worker_arn}")
    print(f"Aggregator ARN   : {agg_arn}")
    print(f"StateMachine ARN : {sm_arn}")
    if api_arn and api_endpoint:
        print(f"API Lambda ARN   : {api_arn}")
        print(f"Dashboard API URL: {api_endpoint}")
        print(f"Health Check     : {api_endpoint}/health")
    if public_web_url:
        print(f"Public Web URL   : {public_web_url}")
    print("\nNext — Run Experiment 1 (Concurrency = 1, 5, 10):")
    print(
        f'python scripts/run_benchmark.py --bucket {args.bucket} --prefix input/full_100k '
        f'--state-machine-arn {sm_arn} --experiment concurrency --concurrencies 1 5 10 --memories 512 --batch-size 100000 --repeats 3'
    )


if __name__ == "__main__":
    main()
