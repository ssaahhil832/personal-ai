const {
  app, BrowserWindow, ipcMain, Tray, Menu,
  nativeImage, globalShortcut, screen,
} = require("electron");
const path = require("path");
const { spawn } = require("child_process");
const http = require("http");

let mainWindow = null;
let tray = null;
let backendProcess = null;
let backendReady = false;
const isDev = !app.isPackaged;
const BACKEND_PORT = 8742;
const BACKEND_URL = `http://127.0.0.1:${BACKEND_PORT}`;
const BACKEND_DIR = isDev
  ? path.join(__dirname, "..", "..", "backend")
  : path.join(process.resourcesPath, "backend");

function activateVenv() {
  const venv = path.join(BACKEND_DIR, ".venv", "Scripts", "python.exe");
  return require("fs").existsSync(venv) ? venv : "python";
}

function tryConnectToBackend() {
  return new Promise((resolve) => {
    const req = http.get(`${BACKEND_URL}/api/system/health`, (res) => {
      res.resume();
      resolve(res.statusCode === 200);
    });
    req.on("error", () => resolve(false));
    req.setTimeout(2000, () => { req.destroy(); resolve(false); });
  });
}

async function startBackend() {
  if (await tryConnectToBackend()) {
    console.log("[AURA] Backend already running");
    backendReady = true;
    return;
  }
  const pythonExe = activateVenv();
  const mainPy = path.join(BACKEND_DIR, "app", "main.py");
  if (!require("fs").existsSync(pythonExe)) return;
  backendProcess = spawn(pythonExe, ["-m", "app.main"], {
    cwd: BACKEND_DIR,
    env: { ...process.env, AURA_HOST: "127.0.0.1", AURA_PORT: String(BACKEND_PORT), PYTHONUNBUFFERED: "1" },
    stdio: ["ignore", "pipe", "pipe"],
    windowsHide: true,
  });
  backendProcess.stdout.on("data", (d) => {
    const m = d.toString().trim();
    if (m.includes("ready") || m.includes("startup complete")) backendReady = true;
  });
  backendProcess.stderr.on("data", (d) => {});
  backendProcess.on("exit", () => { backendProcess = null; backendReady = false; });
  backendProcess.on("error", () => { backendProcess = null; });
}

function createTrayIcon() {
  const size = 32;
  const buf = Buffer.alloc(size * size * 4);
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const dx = x - 16, dy = y - 16, dist = Math.sqrt(dx * dx + dy * dy);
      const i = (y * size + x) * 4;
      if (dist < 14) { buf[i] = 92; buf[i + 1] = 124; buf[i + 2] = 250; buf[i + 3] = 255; }
      else if (dist < 18) { const a = Math.max(0, 1 - (dist - 14) / 4); buf[i] = 92; buf[i + 1] = 124; buf[i + 2] = 250; buf[i + 3] = Math.floor(a * 100); }
    }
  }
  return nativeImage.createFromBuffer(buf, { width: size, height: size });
}

function createWindow() {
  const { width: sw } = screen.getPrimaryDisplay().workAreaSize;

  mainWindow = new BrowserWindow({
    width: 380,
    height: 600,
    x: sw - 400,
    y: 60,
    frame: false,
    transparent: true,
    alwaysOnTop: true,
    skipTaskbar: true,
    resizable: false,
    hasShadow: false,
    show: true,
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
      devTools: isDev,
    },
  });

  if (isDev) {
    mainWindow.loadURL("http://localhost:5173").catch(() => {});
  } else {
    mainWindow.loadFile(path.join(__dirname, "../dist/index.html"));
  }

  mainWindow.on("close", (e) => {
    if (!app.isQuitting) { e.preventDefault(); mainWindow.hide(); }
  });
}

function createTray() {
  tray = new Tray(createTrayIcon());
  tray.setToolTip("AURA");
  tray.setContextMenu(Menu.buildFromTemplate([
    { label: "Open AURA", click: () => { if (mainWindow) { mainWindow.show(); mainWindow.focus(); } } },
    { type: "separator" },
    { label: backendReady ? "● Connected" : "○ Starting...", enabled: false },
    { type: "separator" },
    { label: "Quit", click: () => { app.isQuitting = true; app.quit(); } },
  ]));
  tray.on("click", () => {
    if (mainWindow) { mainWindow.isVisible() ? mainWindow.hide() : mainWindow.show(); }
  });
}

function registerShortcuts() {
  globalShortcut.register("Alt+Space", () => {
    if (mainWindow) { mainWindow.isVisible() ? mainWindow.hide() : mainWindow.show(); }
  });
}

app.whenReady().then(async () => {
  createWindow();
  createTray();
  registerShortcuts();
  await startBackend();
  try {
    await (async function wait(attempts = 0) {
      if (attempts > 20) throw new Error("timeout");
      const h = await tryConnectToBackend();
      if (h) return true;
      await new Promise(r => setTimeout(r, 1000));
      return wait(attempts + 1);
    })();
    console.log("[AURA] Backend ready");
    if (mainWindow) mainWindow.webContents.send("backend-status", true);
  } catch { console.warn("[AURA] Backend not reachable"); }
});

app.on("will-quit", () => {
  globalShortcut.unregisterAll();
  if (backendProcess) { backendProcess.kill("SIGTERM"); setTimeout(() => backendProcess?.kill("SIGKILL"), 3000); }
});

ipcMain.on("hide-window", () => mainWindow?.hide());
ipcMain.handle("get-backend-status", () => backendReady);
ipcMain.handle("get-backend-url", () => BACKEND_URL);
