const { spawn, spawnSync } = require("child_process");
const fs = require("fs");
const path = require("path");

const isWin = process.platform === "win32";
const rootDir = path.resolve(__dirname, "..");
const backendDir = path.join(rootDir, "backend");
const frontendDir = path.join(rootDir, "frontend");
const venvDir = path.join(backendDir, ".venv");
const venvPython = isWin
  ? path.join(venvDir, "Scripts", "python.exe")
  : path.join(venvDir, "bin", "python");

function findSystemPython() {
  for (const cmd of isWin ? ["python", "py", "python3"] : ["python3", "python"]) {
    const res = spawnSync(cmd, ["--version"], { stdio: "ignore" });
    if (res.status === 0) return cmd;
  }
  console.error("Error: Python 3 was not found in PATH. Please install Python 3.10+.");
  process.exit(1);
}

function getPythonBin() {
  if (fs.existsSync(venvPython)) return venvPython;
  return findSystemPython();
}

function runSync(cmd, args, cwd, label) {
  console.log(`\n==> [${label}] Running: ${cmd} ${args.join(" ")}`);
  const res = spawnSync(cmd, args, { cwd, stdio: "inherit", shell: isWin });
  if (res.status !== 0) {
    console.error(`\n[ERROR] ${label} failed with exit code ${res.status}`);
    process.exit(res.status || 1);
  }
}

function setup() {
  const sysPy = findSystemPython();
  if (!fs.existsSync(venvDir)) {
    runSync(sysPy, ["-m", "venv", ".venv"], backendDir, "Create Python venv");
  }
  const py = getPythonBin();
  runSync(py, ["-m", "pip", "install", "--upgrade", "pip"], backendDir, "Upgrade pip");
  runSync(py, ["-m", "pip", "install", "-r", "requirements.txt"], backendDir, "Install Backend Dependencies");
  runSync(isWin ? "npm.cmd" : "npm", ["install"], frontendDir, "Install Frontend Dependencies");
  console.log("\nSetup complete! Now run: npm start\n");
}

function startBackend() {
  const py = getPythonBin();
  const proc = spawn(py, ["-m", "uvicorn", "app.main:app", "--reload", "--port", "8000"], {
    cwd: backendDir,
    stdio: "inherit",
    shell: false,
  });
  return proc;
}

function startFrontend() {
  const proc = spawn(isWin ? "npm.cmd" : "npm", ["run", "dev"], {
    cwd: frontendDir,
    stdio: "inherit",
    shell: isWin,
  });
  return proc;
}

function startBoth() {
  console.log("Starting CashIQ Backend (http://localhost:8000) & Frontend (http://localhost:5173)...\n");
  const be = startBackend();
  const fe = startFrontend();

  const shutdown = () => {
    try { be.kill(); } catch {}
    try { fe.kill(); } catch {}
    process.exit(0);
  };

  process.on("SIGINT", shutdown);
  process.on("SIGTERM", shutdown);

  be.on("exit", (code) => {
    if (code && code !== 0) console.error(`Backend exited with code ${code}`);
  });
  fe.on("exit", (code) => {
    if (code && code !== 0) console.error(`Frontend exited with code ${code}`);
  });
}

const mode = process.argv[2] || "start";
if (mode === "setup") setup();
else if (mode === "backend") startBackend();
else if (mode === "frontend") startFrontend();
else startBoth();
