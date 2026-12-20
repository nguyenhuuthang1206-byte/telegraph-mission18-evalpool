#!/usr/bin/env node
/**
 * Reproducible Telegraph MCP stdio runner for Mission 18 (Science & Engineering).
 * Reads TELEGRAPH_API_KEY from environment or .env.local (never printed or logged).
 * Spawns `@telegraphprotocol/telegraph-protocol-mcp@latest`, initializes MCP stdio,
 * lists available tools, invokes a Mission 18 Science & Engineering request,
 * and prints a sanitized JSON evidence record (zero secrets).
 */

import { spawn } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

function loadApiKey(envPath) {
  if (process.env.TELEGRAPH_API_KEY) return process.env.TELEGRAPH_API_KEY.trim();
  if (fs.existsSync(envPath)) {
    for (const line of fs.readFileSync(envPath, "utf8").split(/\r?\n/)) {
      const t = line.replace(/^\uFEFF/, "").trim();
      if (t.startsWith("TELEGRAPH_API_KEY=")) {
        return t.slice("TELEGRAPH_API_KEY=".length).trim().replace(/^["']|["']$/g, "");
      }
    }
  }
  throw new Error("TELEGRAPH_API_KEY not found in env or .env.local");
}

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const apiKey = loadApiKey(path.join(root, ".env.local"));

const cmd = process.platform === "win32" ? "npx.cmd" : "npx";
const child = spawn(cmd, ["-y", "@telegraphprotocol/telegraph-protocol-mcp@latest"], {
  env: { ...process.env, TELEGRAPH_API_KEY: apiKey },
  stdio: ["pipe", "pipe", "pipe"],
  shell: process.platform === "win32",
});

let buf = "";
let stderrLog = "";
const pending = new Map();
let nextId = 1;

child.stderr.on("data", (d) => {
  stderrLog += d.toString("utf8");
});

child.stdout.on("data", (d) => {
  buf += d.toString("utf8");
  let idx;
  while ((idx = buf.indexOf("\n")) !== -1) {
    const line = buf.slice(0, idx).trim();
    buf = buf.slice(idx + 1);
    if (!line) continue;
    try {
      const msg = JSON.parse(line);
      if (msg.id && pending.has(msg.id)) {
        const { resolve, reject } = pending.get(msg.id);
        pending.delete(msg.id);
        if (msg.error) reject(new Error(JSON.stringify(msg.error)));
        else resolve(msg.result);
      }
    } catch {
      // ignore non-JSON stdout banners
    }
  }
});

function rpc(method, params = {}) {
  const id = nextId++;
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => {
      pending.delete(id);
      reject(new Error(`Timeout waiting for ${method}`));
    }, 90000);
    pending.set(id, {
      resolve: (v) => {
        clearTimeout(timer);
        resolve(v);
      },
      reject: (e) => {
        clearTimeout(timer);
        reject(e);
      },
    });
    child.stdin.write(JSON.stringify({ jsonrpc: "2.0", id, method, params }) + "\n");
  });
}

function notify(method, params = {}) {
  child.stdin.write(JSON.stringify({ jsonrpc: "2.0", method, params }) + "\n");
}

async function main() {
  try {
    const init = await rpc("initialize", {
      protocolVersion: "2024-11-05",
      capabilities: {},
      clientInfo: { name: "telegraph-mission18-verifier", version: "1.0.0" },
    });
    notify("notifications/initialized", {});

    const toolsRes = await rpc("tools/list", {});
    const toolNames = (toolsRes.tools || []).map((t) => t.name);

    // Pick ask/chat/query tool exposed by Telegraph MCP
    const askTool =
      (toolsRes.tools || []).find((t) => /ask|query|chat|request/i.test(t.name)) ||
      (toolsRes.tools || [])[0];

    const queryText =
      "Mission 18 engineering check: Compare 6061-T6 vs 5052-H32 aluminum alloy yield strength (MPa), density (g/cm3), and marine corrosion suitability for a prototype bracket requiring >= 240 MPa yield strength. Include units and assumptions.";

    let callResult = null;
    if (askTool) {
      const props = askTool.inputSchema?.properties || {};
      const argKey =
        ["question", "prompt", "message", "query", "input", "text"].find((k) => k in props) ||
        Object.keys(props)[0] ||
        "question";
      const args = { [argKey]: queryText };
      if ("max_cost_usd" in props) args.max_cost_usd = 0.05;
      if ("maxCostUsd" in props) args.maxCostUsd = 0.05;
      callResult = await rpc("tools/call", { name: askTool.name, arguments: args });
    }

    const out = {
      executed_at_utc: new Date().toISOString(),
      node_version: process.version,
      mcp_package: "@telegraphprotocol/telegraph-protocol-mcp@latest",
      network: "Ethereum Sepolia (Anjoman Testnet Escrow)",
      server_info: init.serverInfo || null,
      tools_discovered: toolNames,
      tool_invoked: askTool ? askTool.name : null,
      query: queryText,
      result: callResult,
    };

    const outPath = path.join(root, "inventory", "mcp_evidence_raw.json");
    fs.mkdirSync(path.dirname(outPath), { recursive: true });
    // Scrub API key defensively if it ever appeared anywhere
    const scrubbed = JSON.stringify(out, null, 2).split(apiKey).join("[REDACTED]");
    fs.writeFileSync(outPath, scrubbed, "utf8");
    console.log("MCP_CHECK_OK", "tools=", toolNames.join(","), "invoked=", askTool?.name);
  } finally {
    child.kill();
  }
}

main().catch((err) => {
  console.error("MCP_CHECK_ERR:", err.message);
  if (stderrLog) console.error("STDERR:", stderrLog.slice(0, 600));
  process.exit(1);
});
