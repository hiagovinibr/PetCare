import assert from "node:assert/strict";
import { test } from "node:test";
import middleware, { config } from "../middleware.ts";

const origin = "https://pet.test";

function request(path, { method = "POST", headers = {} } = {}) {
  return new Request(origin + path, {
    method,
    headers: { "content-type": "application/json; charset=utf-8", ...headers },
  });
}

test("accepts the normal browser and server-side login requests", () => {
  assert.equal(middleware(request("/api/auth/login", { headers: { origin } })), undefined);
  assert.equal(middleware(request("/api/auth/register")), undefined);
});

test("rejects cross-site writes, invalid media types and large authentication requests", () => {
  const login = "/api/auth/login";
  assert.equal(middleware(request(login, { headers: { origin: "https://other.test" } })).status, 403);
  assert.equal(middleware(request(login, { headers: { "sec-fetch-site": "cross-site" } })).status, 403);
  assert.equal(middleware(request(login, { headers: { "content-type": "text/plain" } })).status, 415);
  assert.equal(middleware(request(login, { headers: { "content-length": "-1" } })).status, 400);
  const oversized = middleware(request(login, { headers: { "content-length": "32769" } }));
  assert.equal(oversized.status, 413);
  assert.equal(oversized.headers.get("cache-control"), "no-store");
});

test("requires a session on protected paths and forwards it to the backend", () => {
  for (const path of ["/api/ai/tutor", "/api/auth/mfa/setup", "/api/admin/requests"]) {
    assert.equal(middleware(request(path)).status, 401);
    assert.equal(middleware(request(path, { headers: { cookie: "pref=dark; petcare_session=" } })).status, 401);
    assert.equal(middleware(request(path, { headers: { cookie: "pref=dark; petcare_session=example" } })), undefined);
  }
  assert.equal(middleware(request("/api/admin/metrics", { method: "GET" })).status, 401);
});

test("leaves PDF uploads outside the edge matchers", () => {
  assert.deepEqual(config.matcher, ["/api/auth/:path*", "/api/ai/:path*", "/api/admin/:path*"]);
  assert.equal(middleware(request("/api/pro/patients/pet/documents", { headers: { "content-length": "4200000" } })), undefined);
});
