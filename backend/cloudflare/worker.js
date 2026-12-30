import { DurableObject } from "cloudflare:workers";

const PORT = 8000;
const HEALTH_PATH = "/api/v1/system/health";
const INACTIVITY_TIMEOUT_MS = 10 * 60 * 1000;
const REQUIRED_SETTINGS = [
  "DATABASE_URL_DIRECT",
  "DATABASE_URL_POOLER",
  "JWT_SECRET",
  "AUDIT_HMAC_KEY",
  "ED25519_PRIVATE_KEY",
  "ED25519_PUBLIC_KEY",
  "AES_ENCRYPTION_KEY",
  "CORS_ORIGINS",
  "R2_ACCOUNT_ID",
  "R2_BUCKET_NAME",
  "R2_ACCESS_KEY_ID",
  "R2_SECRET_ACCESS_KEY",
];

function getContainerEnvironment(env) {
  const runtimeEnvironment = {};
  for (const name of REQUIRED_SETTINGS) {
    const value = env[name];
    if (typeof value !== "string" || value.trim() === "") {
      throw new Error(`Missing Worker secret or variable: ${name}`);
    }
    runtimeEnvironment[name] = value;
  }

  runtimeEnvironment.ENV = env.ENV ?? "production";
  runtimeEnvironment.LOG_LEVEL = env.LOG_LEVEL ?? "INFO";
  runtimeEnvironment.JWT_ALGORITHM = env.JWT_ALGORITHM ?? "HS256";
  runtimeEnvironment.JWT_ACCESS_TOKEN_EXPIRE_MINUTES =
    env.JWT_ACCESS_TOKEN_EXPIRE_MINUTES ?? "60";
  runtimeEnvironment.JWT_ADMIN_TOKEN_EXPIRE_MINUTES =
    env.JWT_ADMIN_TOKEN_EXPIRE_MINUTES ?? "30";
  runtimeEnvironment.SECURE_STORAGE_PATH =
    env.SECURE_STORAGE_PATH ?? "/tmp/secure_storage";
  runtimeEnvironment.STORAGE_BACKEND = env.STORAGE_BACKEND ?? "r2";
  runtimeEnvironment.TWO_FACTOR_API_KEY = env.TWO_FACTOR_API_KEY ?? "";

  if (runtimeEnvironment.STORAGE_BACKEND !== "r2") {
    throw new Error("The Cloudflare deployment requires STORAGE_BACKEND=r2");
  }
  return runtimeEnvironment;
}

export class ProvenanceApiContainer extends DurableObject {
  starting;

  async fetch(request) {
    if (!this.starting) {
      this.starting = this.startAndWaitForPort().finally(() => {
        this.starting = undefined;
      });
    }

    try {
      await this.starting;
    } catch (error) {
      const message = error instanceof Error ? error.message : "Backend startup failed";
      return Response.json({ detail: message }, { status: 503 });
    }

    const url = new URL(request.url);
    url.protocol = "http:";
    url.host = "container";
    const forwardedRequest = new Request(url, request);
    forwardedRequest.headers.delete("host");
    return this.ctx.container.getTcpPort(PORT).fetch(forwardedRequest);
  }

  async startAndWaitForPort() {
    const container = this.ctx.container;
    if (!container.running) {
      container.start({
        image: container.images.base,
        instance: "basic",
        enableInternet: true,
        env: getContainerEnvironment(this.env),
      });
    }
    await container.setInactivityTimeout(INACTIVITY_TIMEOUT_MS);

    const port = container.getTcpPort(PORT);
    let lastError;
    for (let attempt = 0; attempt < 30; attempt += 1) {
      try {
        const response = await port.fetch(`http://container${HEALTH_PATH}`, {
          signal: AbortSignal.timeout(500),
        });
        await response.body?.cancel();
        if (!response.ok) {
          throw new Error(`Backend health check returned ${response.status}`);
        }
        return;
      } catch (error) {
        lastError = error;
        await scheduler.wait(200);
      }
    }
    throw new Error("Backend did not become ready on port 8000", {
      cause: lastError,
    });
  }
}

export default {
  fetch(request, _env, ctx) {
    return ctx.exports.ProvenanceApiContainer
      .getByName("provenance-api")
      .fetch(request);
  },
};
