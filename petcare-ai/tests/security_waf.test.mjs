import assert from "node:assert/strict";
import { test } from "node:test";
import { config } from "../vercel.ts";

function isDenied(path, { method = "POST", headers = {}, cookies = {} } = {}) {
  const matches = ({ type, key, value }) => {
    const actual = (type === "header" ? headers : cookies)[key];
    return actual !== undefined && (value === undefined || actual === value);
  };
  return config.routes.some(({ src, methods, has = [], missing = [], mitigate }) =>
    new RegExp(`^(?:${src})$`).test(path) && methods.includes(method) &&
    has.every(matches) && !missing.some(matches) && mitigate.action === "deny"
  );
}

test("allows normal requests to public auth routes without a session", () => {
  for (const action of ["login", "register", "demo"]) {
    assert.equal(isDenied(`/api/auth/${action}`), false);
  }
});

test("denies cross-site writes even when a session cookie is present", () => {
  const headers = { "sec-fetch-site": "cross-site" };
  const cookies = { petcare_session: "example" };
  for (const path of ["/api/auth/login", "/api/admin/requests/123", "/api/ai/tutor"]) {
    assert.equal(isDenied(path, { headers, cookies }), true);
  }
  assert.equal(isDenied("/api/auth/login", { method: "OPTIONS", headers }), false);
});

test("requires a cookie on protected routes and forwards sessions for backend validation", () => {
  for (const path of ["/api/ai/tutor", "/api/auth/mfa/setup", "/api/auth/logout/", "/api/auth/professional-profile"]) {
    assert.equal(isDenied(path), true);
    assert.equal(isDenied(path, { cookies: { petcare_session: "example" } }), false);
  }
  assert.equal(isDenied("/api/admin/metrics", { method: "GET" }), true);
});

test("leaves pages and document uploads outside the firewall rules", () => {
  assert.equal(isDenied("/", { method: "GET" }), false);
  assert.equal(isDenied("/api/pro/patients/pet/documents"), false);
});
