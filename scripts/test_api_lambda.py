"""
Local Unit / Smoke Test for lambdas/api/lambda_function.py (no AWS credentials needed).

Verifies all HTTP API v2.0 routes using lightweight in-memory S3 & Step Functions mocks:
  - OPTIONS /run (CORS preflight)
  - GET /health
  - GET /runs
  - GET /summary (latest & specific run_id)
  - GET /benchmarks
  - POST /run (passcode check, validation, Step Functions start_execution)
  - GET /status (ARN prefix guard + workflow_ms calculation)
"""

import io
import json
import os
import sys
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "lambdas", "api"))

import lambda_function as api  # noqa: E402


class FakePaginator:
    def __init__(self, objects):
        self._objects = objects

    def paginate(self, Bucket, Prefix=""):
        matched = [obj for obj in self._objects if obj["Key"].startswith(Prefix)]
        yield {"Contents": matched}


class FakeS3:
    def __init__(self):
        t1 = datetime(2026, 12, 9, 13, 0, 0, tzinfo=timezone.utc)
        t2 = datetime(2026, 12, 10, 14, 0, 0, tzinfo=timezone.utc)
        self.files = {
            "output/run-old/summary.json": (
                json.dumps({"run_id": "run-old", "total_events": 500000}).encode(),
                t1,
            ),
            "output/run-new/summary.json": (
                json.dumps({"run_id": "run-new", "total_events": 2756101}).encode(),
                t2,
            ),
            "results/benchmark_results.json": (
                json.dumps([{"experiment": "concurrency", "concurrency": 10, "workflow_ms": 16120}]).encode(),
                t2,
            ),
            "input/full_100k/batch-0001.csv": (b"a,b\n1,2\n", t1),
            "input/full_100k/batch-0002.csv": (b"a,b\n3,4\n", t1),
            "input/full_100k/_ground_truth.json": (b"{}", t1),
        }

    def get_paginator(self, name):
        assert name == "list_objects_v2"
        objs = [
            {"Key": k, "Size": len(v[0]), "LastModified": v[1]}
            for k, v in self.files.items()
        ]
        return FakePaginator(objs)

    def get_object(self, Bucket, Key):
        if Key not in self.files:
            raise FileNotFoundError(f"NoSuchKey: {Key}")
        return {"Body": io.BytesIO(self.files[Key][0])}


class FakeSFN:
    def __init__(self):
        self.started = []

    def start_execution(self, stateMachineArn, name, input):
        exec_arn = stateMachineArn.replace(":stateMachine:", ":execution:") + f":{name}"
        self.started.append({"arn": exec_arn, "name": name, "input": json.loads(input)})
        return {"executionArn": exec_arn}

    def describe_execution(self, executionArn):
        t0 = datetime(2026, 12, 10, 15, 0, 0, tzinfo=timezone.utc)
        t1 = t0 + timedelta(seconds=16.12)
        return {
            "executionArn": executionArn,
            "name": executionArn.rsplit(":", 1)[-1],
            "status": "SUCCEEDED",
            "startDate": t0,
            "stopDate": t1,
            "output": json.dumps({"summary_key": "output/web-test/summary.json"}),
        }


def make_event(method: str, path: str, query=None, body=None, headers=None):
    return {
        "rawPath": path,
        "queryStringParameters": query or {},
        "headers": headers or {},
        "body": json.dumps(body) if body is not None else "",
        "isBase64Encoded": False,
        "requestContext": {"http": {"method": method}, "stage": "$default"},
    }


def main():
    os.environ["BUCKET_NAME"] = "retailrocket-test-bucket"
    os.environ["STATE_MACHINE_ARN"] = "arn:aws:states:ap-southeast-1:123456789012:stateMachine:retailrocket-parallel-workflow"
    os.environ["RUN_PASSCODE"] = "test-passcode-only"

    fake_s3 = FakeS3()
    fake_sfn = FakeSFN()
    api._s3_client = fake_s3
    api._sfn_client = fake_sfn

    # 1. CORS preflight
    r = api.lambda_handler(make_event("OPTIONS", "/run"), None)
    assert r["statusCode"] == 204
    assert r["headers"]["Access-Control-Allow-Origin"] == "*"

    # 2. Health
    r = api.lambda_handler(make_event("GET", "/health"), None)
    assert r["statusCode"] == 200
    health = json.loads(r["body"])
    assert health["status"] == "ok" and health["passcode_required"] is True

    # 3. List runs
    r = api.lambda_handler(make_event("GET", "/runs"), None)
    assert r["statusCode"] == 200
    runs = json.loads(r["body"])
    assert runs["count"] == 2
    assert runs["runs"][0]["run_id"] == "run-new"  # newest first

    # 4. Summary (latest & specific)
    r = api.lambda_handler(make_event("GET", "/summary"), None)
    assert r["statusCode"] == 200
    assert json.loads(r["body"])["run_id"] == "run-new"

    r = api.lambda_handler(make_event("GET", "/summary", query={"run_id": "run-old"}), None)
    assert r["statusCode"] == 200
    assert json.loads(r["body"])["run_id"] == "run-old"

    # 5. Benchmarks
    r = api.lambda_handler(make_event("GET", "/benchmarks"), None)
    assert r["statusCode"] == 200
    assert len(json.loads(r["body"])) == 1

    # 6. POST /run — wrong passcode rejected
    r = api.lambda_handler(make_event("POST", "/run", body={"dataset": "input/full_100k", "concurrency": 5, "passcode": "wrong"}), None)
    assert r["statusCode"] == 403

    # 7. POST /run — valid passcode accepted
    r = api.lambda_handler(make_event("POST", "/run", body={"dataset": "input/full_100k", "concurrency": 10, "passcode": "test-passcode-only"}), None)
    assert r["statusCode"] == 202
    run_resp = json.loads(r["body"])
    assert run_resp["batch_count"] == 2
    assert run_resp["concurrency"] == 10
    assert fake_sfn.started[0]["input"]["max_concurrency"] == 10
    assert len(fake_sfn.started[0]["input"]["batch_keys"]) == 2

    # 8. GET /status — foreign ARN rejected
    r = api.lambda_handler(make_event("GET", "/status", query={"execution_arn": "arn:aws:states:ap-southeast-1:999:execution:other:abc"}), None)
    assert r["statusCode"] == 403

    # 9. GET /status — valid ARN returns SUCCEEDED + workflow_ms
    r = api.lambda_handler(make_event("GET", "/status", query={"execution_arn": run_resp["execution_arn"]}), None)
    assert r["statusCode"] == 200
    st = json.loads(r["body"])
    assert st["status"] == "SUCCEEDED"
    assert st["workflow_ms"] == 16120.0

    print("ALL 9 API LAMBDA TESTS PASSED!")


if __name__ == "__main__":
    main()
