const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("electronAPI", {
  hide: () => ipcRenderer.send("hide-window"),
  getBackendStatus: () => ipcRenderer.invoke("get-backend-status"),
  getBackendUrl: () => ipcRenderer.invoke("get-backend-url"),
  onBackendStatus: (cb) => ipcRenderer.on("backend-status", (_, s) => cb(s)),
});
