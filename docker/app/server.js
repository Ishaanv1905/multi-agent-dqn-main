import express from "express";
import { performance } from "node:perf_hooks";

const app = express();
const port = Number(process.env.PORT || 3000);
const workFactor = Number(process.env.WORK_FACTOR || 55000);

const windowMs = 10_000;
let requestTimes = [];
let latencies = [];
let inFlight = 0;

function prune(now) {
  requestTimes = requestTimes.filter((item) => now - item < windowMs);
  latencies = latencies.filter((item) => now - item.t < windowMs);
}

function cpuWork(iterations) {
  let acc = 0;
  for (let i = 0; i < iterations; i += 1) {
    acc += Math.sqrt((i % 97) + acc % 13);
  }
  return acc;
}

app.get("/", (_req, res) => {
  const started = performance.now();
  inFlight += 1;
  const jitter = Math.floor(Math.random() * workFactor * 0.5);
  cpuWork(workFactor + jitter);
  const latency = performance.now() - started;
  const now = Date.now();
  requestTimes.push(now);
  latencies.push({ t: now, v: latency });
  prune(now);
  inFlight -= 1;
  res.json({ ok: true, latencyMs: Number(latency.toFixed(2)) });
});

app.get("/metrics", (_req, res) => {
  const now = Date.now();
  prune(now);
  const avgLatency = latencies.length
    ? latencies.reduce((sum, item) => sum + item.v, 0) / latencies.length
    : 0;
  res.json({
    requestRate: requestTimes.length / (windowMs / 1000),
    queueDepth: inFlight,
    avgLatencyMs: Number(avgLatency.toFixed(2)),
    windowSeconds: windowMs / 1000
  });
});

app.listen(port, () => {
  console.log(`autoscaling demo service listening on ${port}`);
});

