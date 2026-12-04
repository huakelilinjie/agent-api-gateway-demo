import { createHash } from "node:crypto";
import {
  copyFile,
  lstat,
  mkdir,
  readFile,
  rm,
  writeFile,
} from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { spawn, spawnSync } from "node:child_process";

const taskDir = path.dirname(fileURLToPath(import.meta.url));
const knoloRoot = path.resolve(process.argv[2] ?? "");
if (!process.argv[2])
  throw new Error("usage: node repro.mjs <knolo-core-checkout>");
const runDir = path.join(taskDir, ".run");
const sourceSkills = path.join(taskDir, "skills");
const publisher = path.join(runDir, "publisher");
const receiver = path.join(runDir, "receiver");
const boxBin = path.join(knoloRoot, "packages/box/bin/knolo-box.mjs");
const cliBin = path.join(knoloRoot, "packages/cli/bin/knolo.mjs");
const mcpBin = path.join(knoloRoot, "packages/mcp/bin/knolo-mcp.mjs");
const node = process.execPath;

function run(label, args) {
  const result = spawnSync(node, args, {
    cwd: knoloRoot,
    encoding: "utf8",
    stdio: ["ignore", "pipe", "pipe"],
  });
  if (result.status !== 0)
    throw new Error(`${label} failed with exit ${result.status}`);
  return result.stdout;
}

function sha256(bytes) {
  return createHash("sha256").update(bytes).digest("hex");
}

function waitFor(session, id, timeout = 30000) {
  return new Promise((resolve, reject) => {
    const found = session.messages.find((message) => message.id === id);
    if (found) return resolve(found);
    const timer = setTimeout(
      () => reject(new Error(`MCP request ${id} timed out`)),
      timeout,
    );
    session.waiters.push({
      id,
      resolve: (message) => {
        clearTimeout(timer);
        resolve(message);
      },
    });
  });
}

function startMcp(configPath) {
  const child = spawn(node, [mcpBin, "--config", configPath], {
    cwd: knoloRoot,
    stdio: ["pipe", "pipe", "pipe"],
  });
  const session = { child, messages: [], waiters: [], buffer: "" };
  child.stdout.setEncoding("utf8");
  child.stdout.on("data", (chunk) => {
    session.buffer += chunk;
    const lines = session.buffer.split("\n");
    session.buffer = lines.pop() ?? "";
    for (const line of lines) {
      try {
        const message = JSON.parse(line);
        session.messages.push(message);
        const pending = session.waiters.find((item) => item.id === message.id);
        if (pending) {
          session.waiters = session.waiters.filter((item) => item !== pending);
          pending.resolve(message);
        }
      } catch {}
    }
  });
  child.stderr.resume();
  session.send = (message) => child.stdin.write(`${JSON.stringify(message)}\n`);
  session.close = async () => {
    if (child.exitCode !== null || child.signalCode !== null) return;
    await new Promise((resolve, reject) => {
      const timer = setTimeout(
        () => reject(new Error("MCP child did not exit")),
        3000,
      );
      child.once("close", () => {
        clearTimeout(timer);
        resolve();
      });
      child.kill();
    });
  };
  return session;
}

async function call(session, id, name, args) {
  session.send({
    jsonrpc: "2.0",
    id,
    method: "tools/call",
    params: { name, arguments: args },
  });
  const response = await waitFor(session, id);
  if (response.error || response.result?.isError)
    throw new Error(`MCP ${name} failed`);
  return response.result;
}

async function main() {
  const resolvedTaskDir = path.resolve(taskDir);
  const resolvedRunDir = path.resolve(runDir);
  if (
    path.dirname(resolvedRunDir) !== resolvedTaskDir ||
    path.basename(resolvedRunDir) !== ".run"
  ) {
    throw new Error("Refusing an unexpected scratch directory");
  }
  const priorRun = await lstat(resolvedRunDir).catch((error) => {
    if (error.code === "ENOENT") return null;
    throw error;
  });
  if (priorRun && (!priorRun.isDirectory() || priorRun.isSymbolicLink())) {
    throw new Error("Refusing a scratch directory link or non-directory");
  }
  await rm(runDir, { recursive: true, force: true });
  await mkdir(path.join(publisher, "grok"), { recursive: true });
  await mkdir(path.join(receiver, "audit"), { recursive: true });
  const boxOut = path.join(publisher, "box");
  const configPath = path.join(publisher, "box.config.json");
  const config = {
    output: boxOut,
    grokHome: path.join(publisher, "grok"),
    agents: ["box"],
    agentId: "publisher",
    scopes: {
      files: { roots: [] },
      skills: { roots: [sourceSkills] },
      memory: { roots: [] },
      transcripts: { roots: [] },
    },
  };
  await writeFile(configPath, `${JSON.stringify(config, null, 2)}\n`);

  run("box build", [boxBin, "build", "--config", configPath]);
  const exportDir = path.join(publisher, "export");
  run("box export", [
    boxBin,
    "export",
    "--config",
    configPath,
    "--out",
    exportDir,
    "--scope",
    "skills",
    "--license",
    "Apache-2.0",
  ]);
  const sourceImage = path.join(exportDir, "skills.v5");
  const sourcePolicy = path.join(boxOut, "policy.json");
  const receiverImage = path.join(receiver, "skills.v5");
  const receiverPolicy = path.join(receiver, "policy.json");
  await copyFile(sourceImage, receiverImage);
  await copyFile(sourcePolicy, receiverPolicy);
  run("cli verify", [cliBin, "verify", sourceImage]);

  const pins = JSON.parse(
    await readFile(path.join(boxOut, "pins.json"), "utf8"),
  );
  const skillPin = pins.scopes?.skills;
  if (!skillPin?.sha256 || !skillPin?.stateRoot)
    throw new Error("skills pin is missing");
  const receiverConfig = path.join(receiver, "knolo-mcp.json");
  run("cli mount", [
    cliBin,
    "mount",
    "add",
    `sha256:${skillPin.sha256}`,
    "--path",
    receiverImage,
    "--policy",
    receiverPolicy,
    "--config",
    receiverConfig,
    "--id",
    "skills",
    "--agent",
    "receiver",
    "--audit-dir",
    path.join(receiver, "audit"),
  ]);

  const session = startMcp(receiverConfig);
  let receiptId;
  try {
    session.send({
      jsonrpc: "2.0",
      id: 1,
      method: "initialize",
      params: {
        protocolVersion: "2025-11-25",
        capabilities: {},
        clientInfo: { name: "rss-pack-repro", version: "1.0.0" },
      },
    });
    const initialized = await waitFor(session, 1);
    if (initialized.result?.protocolVersion !== "2025-11-25")
      throw new Error("unexpected MCP protocol");
    session.send({ jsonrpc: "2.0", method: "notifications/initialized" });
    session.send({ jsonrpc: "2.0", id: 2, method: "tools/list" });
    const listed = await waitFor(session, 2);
    const toolNames = listed.result?.tools?.map((tool) => tool.name) ?? [];
    for (const tool of [
      "knolo_search",
      "knolo_get",
      "knolo_verify",
      "knolo_status",
    ]) {
      if (!toolNames.includes(tool))
        throw new Error(`missing MCP tool ${tool}`);
    }
    const searched = await call(session, 3, "knolo_search", {
      query: "RSS CSV published",
      imageIds: ["skills"],
    });
    const hit = searched.structuredContent?.hits?.[0];
    if (!hit || !/RSS|CSV|published/i.test(hit.excerpt ?? ""))
      throw new Error("RSS query did not hit pack content");
    receiptId = searched.structuredContent?.receipts?.[0]?.receiptId;
    if (!receiptId) throw new Error("search receipt id missing");
    const loaded = await call(session, 4, "knolo_get", {
      imageId: "skills",
      objectId: hit.objectId,
      stateRoot: hit.stateRoot,
    });
    if (!/RSS|CSV|published/i.test(loaded.structuredContent?.content ?? ""))
      throw new Error("knolo_get did not return RSS content");
    const verified = await call(session, 5, "knolo_verify", {
      imageId: "skills",
    });
    if (verified.structuredContent?.results?.[0]?.valid !== true)
      throw new Error("knolo_verify did not pass");
    const status = await call(session, 6, "knolo_status", {});
    if (status.structuredContent?.mounts?.[0]?.stateRoot !== skillPin.stateRoot)
      throw new Error("knolo_status pin mismatch");
  } finally {
    await session.close();
  }

  const auditPath = path.join(receiver, "audit", `${receiptId}.json`);
  await readFile(auditPath);
  const receiptPath = path.join(taskDir, "receipt.json");
  const answerPath = path.join(taskDir, "verified-answer.json");
  run("receipt export", [
    cliBin,
    "receipt",
    "export",
    receiptId,
    "--config",
    receiverConfig,
    "--out",
    receiptPath,
    "--redact",
  ]);
  const verification = run("receipt verify", [
    cliBin,
    "receipt",
    "verify",
    receiptPath,
    "--pack",
    receiverImage,
  ]);
  if (JSON.parse(verification).ok !== true)
    throw new Error("receipt verification did not pass");
  await writeFile(path.join(taskDir, "verification.json"), verification);
  run("receipt cite", [
    cliBin,
    "receipt",
    "cite",
    receiptPath,
    "--pack",
    receiverImage,
    "--out",
    answerPath,
  ]);

  const image = await readFile(sourceImage);
  await writeFile(path.join(taskDir, "skills.v5"), image);
  await copyFile(sourcePolicy, path.join(taskDir, "policy.json"));
  await writeFile(
    path.join(taskDir, "pins.json"),
    `${JSON.stringify({ version: 1, scopes: { skills: { sha256: skillPin.sha256, stateRoot: skillPin.stateRoot } } }, null, 2)}\n`,
  );
  await writeFile(
    path.join(taskDir, "VALIDATION.md"),
    `# Validation record\n\n- Platform: Windows (local measured run).\n- Scope: skills only; memory and transcripts omitted; export did not use --allow-private.\n- Build: box build and skills-only export passed; exported image verified.\n- Mount: copied image mounted into local stdio MCP with principal box:reader.\n- MCP: knolo_search, knolo_get, knolo_verify, and knolo_status passed; query "RSS CSV published" returned and retrieved RSS pack content.\n- Receipt: redacted query receipt exported without --pack-ref; receipt verify and cite passed.\n- Image sha256: ${sha256(image)}\n- Image stateRoot: ${skillPin.stateRoot}\n- No Hub upload, authentication, private scope, model call, RSS article archive, or customer data was used.\n`,
  );
  console.log(
    JSON.stringify(
      {
        imageSha256: sha256(image),
        stateRoot: skillPin.stateRoot,
        receipt: "receipt.json",
        answer: "verified-answer.json",
      },
      null,
      2,
    ),
  );
}

main().catch((error) => {
  console.error(`repro failed: ${error.message}`);
  process.exitCode = 1;
});
