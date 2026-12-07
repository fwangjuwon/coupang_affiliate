// Finishes the static build: index.html for hosts, and the owner's picks as topics.json.
import { copyFileSync, existsSync, renameSync } from "node:fs";
import { fileURLToPath } from "node:url";

const out = fileURLToPath(new URL("../dist-static/", import.meta.url));
const own = fileURLToPath(new URL("../../public_topics.json", import.meta.url));
const example = fileURLToPath(new URL("../../public_topics.example.json", import.meta.url));
const topics = existsSync(own) ? own : example;

renameSync(`${out}public.html`, `${out}index.html`);
copyFileSync(topics, `${out}topics.json`);
console.log("dist-static ready: index.html, assets/, topics.json");
