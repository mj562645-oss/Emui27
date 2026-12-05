import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "..");
const PORT = Number(process.env.PORT || 4173);
const HOST = "0.0.0.0";

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".mjs": "application/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".xml": "text/plain; charset=utf-8",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".svg": "image/svg+xml",
  ".ttf": "font/ttf",
  ".txt": "text/plain; charset=utf-8",
  ".hwt": "application/octet-stream",
  ".attheme": "application/octet-stream",
};

// Whitelisted directory prefixes mapped to workspace roots
const ROUTES = [
  { prefix: "/media/", dir: path.join(__dirname, "media") },
  { prefix: "/fonts/", dir: path.join(REPO_ROOT, "assets", "fonts") },
  { prefix: "/sheets/", dir: path.join(REPO_ROOT, "docs", "sheets") },
  { prefix: "/releases/", dir: path.join(REPO_ROOT, "releases") },
  { prefix: "/extras/", dir: path.join(REPO_ROOT, "extras") },
  { prefix: "/tokens/", dir: path.join(REPO_ROOT, "design-system") },
  { prefix: "/tests/", dir: path.join(REPO_ROOT, "tests") },
  { prefix: "/theme-src/", dir: path.join(REPO_ROOT, "theme-src") },
];

function safeResolve(baseDir, relPath) {
  const cleaned = decodeURIComponent(relPath).replace(/^\/+/, "");
  const resolved = path.resolve(baseDir, cleaned);
  if (resolved !== baseDir && !resolved.startsWith(baseDir + path.sep)) {
    return null;
  }
  return resolved;
}

function sendFile(res, filePath, forceDownload = false) {
  fs.stat(filePath, (err, st) => {
    if (err || !st.isFile()) {
      res.writeHead(404, { "Content-Type": "text/plain; charset=utf-8" });
      res.end("Not Found");
      return;
    }
    const ext = path.extname(filePath).toLowerCase();
    const headers = {
      "Content-Type": MIME[ext] || "application/octet-stream",
      "Content-Length": st.size,
      "Cache-Control": ext === ".html" || ext === ".js" || ext === ".css" ? "no-cache" : "public, max-age=3600",
      "Access-Control-Allow-Origin": "*",
    };
    if (forceDownload || ext === ".hwt" || ext === ".attheme") {
      headers["Content-Disposition"] = `attachment; filename="${path.basename(filePath)}"`;
    }
    res.writeHead(200, headers);
    fs.createReadStream(filePath).pipe(res);
  });
}

function listXmlSources(baseDir) {
  const out = [];
  function walk(cur) {
    if (!fs.existsSync(cur)) return;
    for (const ent of fs.readdirSync(cur, { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name))) {
      const full = path.join(cur, ent.name);
      if (ent.isDirectory()) {
        if (ent.name === "ninepatch-sources") continue;
        walk(full);
      } else if (ent.name.endsWith(".xml")) {
        out.push(path.relative(baseDir, full).replace(/\\/g, "/"));
      }
    }
  }
  walk(baseDir);
  return out;
}

const server = http.createServer((req, res) => {
  const url = new URL(req.url || "/", `http://${req.headers.host || "localhost"}`);
  const pathname = url.pathname;

  if (pathname === "/healthz") {
    res.writeHead(200, { "Content-Type": "application/json" });
    res.end(JSON.stringify({ ok: true, service: "emui27-preview" }));
    return;
  }

  if (pathname === "/api/xml-list") {
    const files = listXmlSources(path.join(REPO_ROOT, "theme-src"));
    res.writeHead(200, { "Content-Type": "application/json; charset=utf-8" });
    res.end(JSON.stringify({ files }));
    return;
  }

  for (const r of ROUTES) {
    if (pathname.startsWith(r.prefix)) {
      const target = safeResolve(r.dir, pathname.slice(r.prefix.length));
      if (!target) {
        res.writeHead(403, { "Content-Type": "text/plain" });
        res.end("Forbidden");
        return;
      }
      sendFile(res, target, url.searchParams.get("download") === "1");
      return;
    }
  }

  // Static app root files
  const rootFile = pathname === "/" ? "index.html" : pathname.slice(1);
  const resolved = safeResolve(__dirname, rootFile);
  if (!resolved || !fs.existsSync(resolved) || !fs.statSync(resolved).isFile()) {
    sendFile(res, path.join(__dirname, "index.html"));
    return;
  }
  sendFile(res, resolved);
});

server.listen(PORT, HOST, () => {
  console.log(`EMUI OS 27 Liquid Glass Preview listening on http://${HOST}:${PORT}`);
});
