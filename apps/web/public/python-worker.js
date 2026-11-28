const distribution = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/";
let runtime;
let booted = false;
let chain = Promise.resolve();
const progress = (message) => self.postMessage({ progress: message });
const sync = (populate) =>
  new Promise((resolve, reject) =>
    runtime.FS.syncfs(populate, (error) => (error ? reject(error) : resolve())),
  );

async function boot() {
  if (!self.navigator.locks)
    throw new Error(
      "This browser needs Web Locks support to coordinate saved data. Use a current Chrome, Firefox or Safari.",
    );
  await new Promise((resolve, reject) => {
    self.navigator.locks
      .request(
        "elip-intelligence-lab-sqlite",
        { ifAvailable: true },
        async (lock) => {
          if (!lock) {
            reject(
              new Error(
                "This demo is already open in another tab. Close that tab, then retry here.",
              ),
            );
            return;
          }
          resolve();
          await new Promise(() => {}); // Release automatically when this worker is terminated.
        },
      )
      .catch(reject);
  });
  progress("Loading the local Python engine…");
  const { loadPyodide } = await import(distribution + "pyodide.mjs");
  runtime = await loadPyodide({ indexURL: distribution });
  progress("Loading FastAPI, validation and SQLite…");
  await runtime.loadPackage(["micropip", "fastapi", "sqlalchemy"]);
  await runtime.runPythonAsync(
    "import micropip\nawait micropip.install(['pydantic-settings==2.16.3', 'pgvector==0.5.1', 'alembic==1.20.1'])",
  );
  runtime.FS.mkdirTree("/elip-intelligence-lab-data");
  runtime.FS.mount(
    runtime.FS.filesystems.IDBFS,
    {},
    "/elip-intelligence-lab-data",
  );
  await sync(true);
  progress("Opening your private demo database…");
  const response = await fetch(new URL("browser-app.zip", self.location.href));
  if (!response.ok)
    throw new Error("The Python application bundle could not be loaded.");
  runtime.unpackArchive(new Uint8Array(await response.arrayBuffer()), "zip", {
    extractDir: "/app",
  });
  await runtime.runPythonAsync("exec(open('/app/browser_runtime.py').read())");
  await sync(false);
  booted = true;
  progress("Python + SQLite ready · saved on this device");
}

let ready;
self.onmessage = ({ data }) => {
  chain = chain.then(async () => {
    try {
      ready ??= boot();
      await ready;
      runtime.globals.set("_browser_request", JSON.stringify(data.request));
      const result = JSON.parse(
        await runtime.runPythonAsync("await request_json(_browser_request)"),
      );
      await sync(false);
      self.postMessage({ id: data.id, result });
    } catch (error) {
      self.postMessage({ id: data.id, error: String(error), fatal: !booted });
    }
  });
};
