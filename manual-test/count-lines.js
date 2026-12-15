#!/usr/bin/env node
import { readFileSync } from "node:fs";

const args = process.argv.slice(2);
if (args.length === 1 && args[0] === "--help") {
  console.log("Usage: count-lines [--help]\nCount lines from standard input.");
} else if (args.length > 0) {
  console.error("Unknown argument: " + args[0]);
  process.exitCode = 1;
} else {
  const input = readFileSync(0, "utf8");
  const lines = input === "" ? 0 : input.split("\n").length - Number(input.endsWith("\n"));
  console.log(lines);
}
