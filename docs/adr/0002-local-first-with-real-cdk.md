# Runs locally via docker-compose; AWS CDK is real but deployed only once

The pipeline runs on `docker-compose` (Postgres, Redis, worker, queue) so anyone cloning the repo can execute it. Genuine AWS CDK for the serverless architecture (EventBridge, Lambda, SQS, Step Functions) also lives in the repo, is deployed once to prove it works, screenshotted, and torn down.

Gemma 3 runs locally through Ollama on Apple Silicon rather than on a rented GPU. A 24 GB M4 runs the 12B model at 4-bit comfortably, which makes both development and the model bake-off free.

## Considered options

Deploying to AWS and leaving it running gives the strongest demo but costs roughly $160/month standing, and a reviewer still cannot run it themselves. Local-only with no CDK saves about a week but leaves the "serverless AWS pipeline" claim — the part tied directly to prior production experience — with no code behind it. LocalStack was rejected as a build dependency: its Step Functions and CDK support has sharp edges that consume days.

## Consequences

- Two execution paths must stay coherent. The worker is written against a queue interface so the local queue and SQS are interchangeable, which is also what makes the Ollama/cloud-GPU swap a config change.
- The proof deploy costs roughly $5 and produces screenshots plus a teardown script, not a live URL.
- CI runs the local path only.
