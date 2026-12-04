# Lane3 RSS daily CSV knowledge pack

This is a small, read-only operational knowledge pack for the public RSS daily CSV example. It records network bounds, the CSV contract, and repeatable daily verification/scheduling guidance. It does not collect RSS articles or personal data, call a model, use API keys, or claim a customer's script is deployed or model batching is complete.

## Provenance and licenses

Source implementation, README, validation record, and public example URL:

<https://github.com/huakelilinjie/agent-api-gateway-demo/tree/ed4390ac4d6379544a1014166450fadb020a3e7b/examples/rss-daily>

The source RSS example and fixtures are separately MIT-licensed. The three short knowledge notes in `skills/` are independently authored operational notes licensed under Apache-2.0; they summarize public facts and do not relicense the original example.

## Contents

- `skills/rss-network/SKILL.md`: public-feed boundary, 1 MiB limit, timeout, and finite retry rules.
- `skills/rss-csv/SKILL.md`: fields, missing dates, ordering, deduplication, atomic replacement, and failure preservation.
- `skills/rss-daily-ops/SKILL.md`: offline test/run verification and scheduling configuration examples.
- `skills.v5`, `pins.json`, `policy.json`: the exported skills image and its local integrity metadata.
- `receipt.json`, `verification.json`, `verified-answer.json`, `VALIDATION.md`: redacted query receipt, actual verifier/citation output, and local verification record.

## Reproduce the local build

Requires an installed, built Knolo checkout. Tested against upstream commit `16a65b64e62331b2688dfb3eecf81487588f0b09`: core 6.2.5, CLI 6.2.11, box 0.1.2 and MCP 0.2.4. This harness does not install dependencies or compile Knolo. Follow the upstream checkout's setup instructions first.

From this directory, pass that checkout; no user home, memory, or transcript path is used. The harness replaces only its reserved local `.run/` scratch directory and regenerates the published build artifacts:

```text
node repro.mjs C:\path\to\knolo-core
```

To verify the provided artifacts without rebuilding them, from this directory:

```text
node C:\path\to\knolo-core\packages\cli\bin\knolo.mjs verify skills.v5
node C:\path\to\knolo-core\packages\cli\bin\knolo.mjs receipt verify receipt.json --pack skills.v5
node C:\path\to\knolo-core\packages\cli\bin\knolo.mjs receipt cite receipt.json --pack skills.v5
```

Each build can produce new image bytes, pins and receipt IDs. Use the pins that accompany that build. A receipt verifies image integrity, authorization and query replay; it does not independently prove the accuracy of the source instructions.

The reproduction uses only the `skills` scope, exports without `--allow-private`, mounts the copied image into a local stdio MCP process, queries the RSS terms, and runs receipt verify/cite. It does not publish to Knolo Hub. The saved validation states exactly which Windows commands were measured; untested platforms are not claimed.

Built and validated with Codex using local automation; this is not a human-only contribution claim. It is an offline evidence package, not a claim of customer deployment.
