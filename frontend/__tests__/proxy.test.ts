/**
 * @jest-environment node
 */
// next/server's NextRequest relies on the Fetch API globals (Request/Response) that Node
// provides natively but jsdom (this project's default Jest environment) does not.
import { NextRequest } from "next/server";
import { proxy } from "@/proxy";

function makeRequest(pathname: string, hasAuthToken: boolean) {
  const url = `https://smartticket-frontend.onrender.com${pathname}`;
  const headers: Record<string, string> = hasAuthToken ? { cookie: "auth_token=faketoken" } : {};
  return new NextRequest(url, { headers });
}

describe("proxy", () => {
  // "/" est délibérément exclu de cette liste : elle reste publique du point de vue AUTH
  // (jamais redirigée vers /login), mais peut être redirigée vers /chat pour une raison
  // ORTHOGONALE (mode de déploiement instance vs vitrine, cf. describe dédié plus bas) —
  // les deux ne doivent pas être confondues dans une même assertion générique.
  it.each(["/login", "/sign-up", "/forgot-password", "/verify-email", "/reset-password", "/setup", "/chat"])(
    "allows unauthenticated access to the public path %s",
    (path) => {
      const response = proxy(makeRequest(path, false));
      expect(response.status).not.toBe(307);
    }
  );

  it("never redirects / to /login for auth reasons, regardless of deployment mode", () => {
    const response = proxy(makeRequest("/", false));
    expect(response.headers.get("location")).not.toContain("/login");
  });

  it.each(["/logo-T.png", "/favicon.ico", "/robots.txt", "/some-font.woff2"])(
    "allows unauthenticated access to any static asset path %s (extension-based, not name-based)",
    (path) => {
      const response = proxy(makeRequest(path, false));
      expect(response.status).not.toBe(307);
    }
  );

  it("redirects an unauthenticated visitor away from a protected path to /login", () => {
    const response = proxy(makeRequest("/dashboard", false));
    expect(response.status).toBe(307);
    expect(response.headers.get("location")).toContain("/login");
  });

  it("redirects an authenticated user away from /login to /dashboard", () => {
    const response = proxy(makeRequest("/login", true));
    expect(response.status).toBe(307);
    expect(response.headers.get("location")).toContain("/dashboard");
  });

  it("lets an authenticated user reach a protected path", () => {
    const response = proxy(makeRequest("/dashboard", true));
    expect(response.status).not.toBe(307);
  });
});

// IS_MARKETING_SITE (lib/deploymentMode.ts) est une constante lue depuis process.env au
// chargement du module — comme en production, où NEXT_PUBLIC_* est figée au build, jamais
// réévaluée au runtime (cf. lib/brand.ts). Pour tester les deux valeurs dans le même
// fichier, jest.resetModules() + require() dynamique forcent une réévaluation entre chaque
// cas, exactement comme un nouveau build avec une variable différente le ferait.
describe("proxy — deployment mode redirect on /", () => {
  afterEach(() => {
    delete process.env.NEXT_PUBLIC_DEPLOYMENT_MODE;
    jest.resetModules();
  });

  it("redirects / to /chat by default (no NEXT_PUBLIC_DEPLOYMENT_MODE set — safe default, cf. lib/deploymentMode.ts)", () => {
    jest.resetModules();
    const { proxy: proxyWithDefaultMode } = require("@/proxy");
    const response = proxyWithDefaultMode(makeRequest("/", false));
    expect(response.status).toBe(307);
    expect(response.headers.get("location")).toContain("/chat");
  });

  it("redirects / to /chat when NEXT_PUBLIC_DEPLOYMENT_MODE=instance", () => {
    process.env.NEXT_PUBLIC_DEPLOYMENT_MODE = "instance";
    jest.resetModules();
    const { proxy: proxyInInstanceMode } = require("@/proxy");
    const response = proxyInInstanceMode(makeRequest("/", false));
    expect(response.status).toBe(307);
    expect(response.headers.get("location")).toContain("/chat");
  });

  it("serves the marketing landing at / (no redirect) when NEXT_PUBLIC_DEPLOYMENT_MODE=marketing", () => {
    process.env.NEXT_PUBLIC_DEPLOYMENT_MODE = "marketing";
    jest.resetModules();
    const { proxy: proxyInMarketingMode } = require("@/proxy");
    const response = proxyInMarketingMode(makeRequest("/", false));
    expect(response.status).not.toBe(307);
  });
});

// Relais de l'IP réelle du navigateur vers le backend (audit sécurité 2026-12-05). Les
// en-têtes de requête modifiés par le middleware ressortent sous la forme
// x-middleware-request-<nom> sur la réponse NextResponse.next().
describe("proxy — relais de l'IP client sur /api/*", () => {
  const ORIGINAL_SECRET = process.env.INTERNAL_PROXY_SECRET;
  afterEach(() => {
    if (ORIGINAL_SECRET === undefined) delete process.env.INTERNAL_PROXY_SECRET;
    else process.env.INTERNAL_PROXY_SECRET = ORIGINAL_SECRET;
  });

  function apiRequest(headers: Record<string, string>) {
    return new NextRequest("https://smartticket-frontend.onrender.com/api/login", { headers });
  }

  it("never redirects an unauthenticated /api call to /login", () => {
    const response = proxy(apiRequest({}));
    expect(response.status).not.toBe(307);
  });

  it("relays the RIGHTMOST X-Forwarded-For entry (the one Render appended) with the secret", () => {
    process.env.INTERNAL_PROXY_SECRET = "s3cret";
    const response = proxy(apiRequest({ "x-forwarded-for": "6.6.6.6, 203.0.113.7" }));
    expect(response.headers.get("x-middleware-request-x-tiqia-client-ip")).toBe("203.0.113.7");
    expect(response.headers.get("x-middleware-request-x-tiqia-proxy-secret")).toBe("s3cret");
  });

  it("strips client-forged relay headers", () => {
    process.env.INTERNAL_PROXY_SECRET = "s3cret";
    const response = proxy(apiRequest({
      "x-forwarded-for": "203.0.113.7",
      "x-tiqia-client-ip": "6.6.6.6",
      "x-tiqia-proxy-secret": "guess",
    }));
    expect(response.headers.get("x-middleware-request-x-tiqia-client-ip")).toBe("203.0.113.7");
    expect(response.headers.get("x-middleware-request-x-tiqia-proxy-secret")).toBe("s3cret");
  });

  it("relays nothing when no secret is configured", () => {
    delete process.env.INTERNAL_PROXY_SECRET;
    const response = proxy(apiRequest({ "x-forwarded-for": "203.0.113.7", "x-tiqia-client-ip": "6.6.6.6" }));
    expect(response.headers.get("x-middleware-request-x-tiqia-client-ip")).toBeNull();
  });
});
