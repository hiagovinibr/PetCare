type Match = { type: "header" | "cookie"; key: string; value?: string };
type FirewallRule = {
  src: string;
  methods: string[];
  has?: Match[];
  missing?: Match[];
  mitigate: { action: "deny" };
};

const writeMethods = ["POST", "PUT", "PATCH", "DELETE"];

export const config = {
  routes: [
    {
      src: "/api/(auth|ai|admin)(/.*)?",
      methods: writeMethods,
      has: [{ type: "header", key: "sec-fetch-site", value: "cross-site" }],
      mitigate: { action: "deny" },
    },
    {
      src: "/api/(ai(/.*)?|admin(/.*)?|auth/(logout|professional-profile|mfa(/.*)?))/?",
      methods: ["GET", "HEAD", ...writeMethods],
      missing: [{ type: "cookie", key: "petcare_session" }],
      mitigate: { action: "deny" },
    },
  ] satisfies FirewallRule[],
};
