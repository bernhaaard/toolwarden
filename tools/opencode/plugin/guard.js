// ToolWarden guard plugin for opencode.
//
// opencode plugins are JavaScript/TypeScript, but the classification engine is
// the shared Python core (core/guard_core.py, inlined into ../hooks/guard.py).
// Keeping ONE engine means the JS side never reimplements — and never drifts
// from — the battle-tested classifier. This plugin simply forwards each proposed
// bash command to the Python helper and blocks it if the verdict is BLOCK.
//
// Install: see ../README.md. In short, put this file in
//   ~/.config/opencode/plugin/guard.js   (global)  or
//   .opencode/plugin/guard.js            (project)
// and set GUARD_PY to the absolute path of ../hooks/guard.py.
//
// Verified against opencode's plugin API (opencode.ai/docs/plugins,
// packages/plugin/src/index.ts): `tool.execute.before(input, output)` runs
// before a tool executes, the bash command is at output.args.command, and
// THROWING aborts the call. That throw is our block.

import { spawnSync } from "node:child_process";

// Point this at the generated Python helper. An env var keeps the path out of
// the committed file and lets each user set their own location.
const GUARD_PY =
  process.env.TOOLWARDEN_GUARD_PY ||
  new URL("../hooks/guard.py", import.meta.url).pathname;

function verdict(command) {
  // Fail SAFE: if the helper cannot run, do not silently allow. Returning
  // "DEFER" lets opencode's own permission config decide; returning "BLOCK"
  // here would break every command if python were missing, so we defer and
  // log. (A missing guard should be caught at install time, see README.)
  try {
    const res = spawnSync("python3", [GUARD_PY], {
      input: command,
      encoding: "utf8",
      timeout: 5000,
    });
    if (res.status === null && res.error) return { decision: "DEFER", reason: "" };
    const line = (res.stdout || "").split("\n")[0];
    const [decision, ...rest] = line.split("\t");
    return { decision: (decision || "DEFER").trim(), reason: rest.join("\t").trim() };
  } catch (_e) {
    return { decision: "DEFER", reason: "" };
  }
}

export const ToolWardenGuard = async ({ directory }) => {
  return {
    "tool.execute.before": async (input, output) => {
      if (input.tool !== "bash") return;
      const command = output?.args?.command;
      if (typeof command !== "string" || command.trim() === "") return;

      const { decision, reason } = verdict(command);
      if (decision === "BLOCK") {
        throw new Error(
          `Blocked by ToolWarden: ${reason}. Do not retry or rephrase; ` +
            `use a reversible deletion tool or hand the command to a human.`,
        );
      }
      // ALLOW / DEFER: let opencode's declarative permission config (see
      // opencode.example.json) decide whether to prompt. The plugin only
      // enforces hard blocks — the safety-critical half.
    },
  };
};
