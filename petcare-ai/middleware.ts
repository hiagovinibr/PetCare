const safeMethods = new Set(["GET", "HEAD", "OPTIONS"]);
const publicAuthPaths = new Set(["/api/auth/login", "/api/auth/register", "/api/auth/demo"]);
const sessionCookie = "petcare_session=";
const kibibyte = 1024;

declare const process: { env: { PETCARE_ORIGIN?: string } };

function reject(status: number, detail: string): Response {
  return Response.json({ detail }, {
    status,
    headers: { "cache-control": "no-store", "x-content-type-options": "nosniff" },
  });
}

function hasSessionCookie(request: Request): boolean {
  return (request.headers.get("cookie") ?? "").split(";").some(part => {
    const cookie = part.trim();
    return cookie.startsWith(sessionCookie) && cookie.length > sessionCookie.length;
  });
}

export const config = {
  matcher: ["/api/auth/:path*", "/api/ai/:path*", "/api/admin/:path*"],
};

export default function middleware(request: Request): Response | undefined {
  const url = new URL(request.url);
  const path = url.pathname.replace(/\/+$/, "");
  const [, api, family] = path.split("/", 3);
  if (api !== "api" || (family !== "auth" && family !== "ai" && family !== "admin")) return;

  if (!safeMethods.has(request.method)) {
    const origin = request.headers.get("origin");
    const allowedOrigin = process.env.PETCARE_ORIGIN?.trim().replace(/\/+$/, "") || url.origin;
    if (request.headers.get("sec-fetch-site") === "cross-site" || (origin && origin !== allowedOrigin)) {
      return reject(403, "Origem não autorizada.");
    }

    const mediaType = request.headers.get("content-type")?.split(";", 1)[0].trim().toLowerCase();
    if (mediaType !== "application/json") return reject(415, "Envie JSON.");

    const length = request.headers.get("content-length");
    const maxLength = (family === "ai" ? 512 : 32) * kibibyte;
    if (length !== null) {
      if (!/^[0-9]+$/.test(length)) return reject(400, "Tamanho inválido.");
      if (Number(length) > maxLength) return reject(413, "Solicitação muito grande.");
    }
  }

  // FastAPI still validates the session, CSRF token and access permissions.
  if (request.method !== "OPTIONS" && !publicAuthPaths.has(path) && !hasSessionCookie(request)) {
    return reject(401, "Entre na sua conta.");
  }
}
