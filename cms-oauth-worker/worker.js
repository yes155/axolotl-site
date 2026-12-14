// Minimal GitHub OAuth proxy for Decap CMS, run as its own Cloudflare Worker.
// Endpoints: GET /auth (starts login) and GET /callback (finishes login).
// Secrets required: GITHUB_CLIENT_ID, GITHUB_CLIENT_SECRET.
// Variable required: SITE_ORIGIN (e.g. https://myaxolotl.us).

function popupPage(origin, status, payload) {
  const message = `authorization:github:${status}:${JSON.stringify(payload)}`;
  return new Response(
    `<!doctype html><html><body><script>
      (function () {
        function receive(e) {
          window.opener.postMessage(${JSON.stringify(message)}, e.origin);
          window.removeEventListener("message", receive, false);
        }
        window.addEventListener("message", receive, false);
        window.opener.postMessage("authorizing:github", ${JSON.stringify(origin)});
      })();
    </script></body></html>`,
    { headers: { "content-type": "text/html;charset=UTF-8" } }
  );
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);

    if (url.pathname === "/auth") {
      const state = crypto.randomUUID();
      const redirect = new URL("https://github.com/login/oauth/authorize");
      redirect.searchParams.set("client_id", env.GITHUB_CLIENT_ID);
      redirect.searchParams.set("redirect_uri", `${url.origin}/callback`);
      redirect.searchParams.set("scope", "repo,user");
      redirect.searchParams.set("state", state);
      return new Response(null, {
        status: 302,
        headers: {
          location: redirect.toString(),
          "set-cookie": `oauth_state=${state}; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=600`,
        },
      });
    }

    if (url.pathname === "/callback") {
      const code = url.searchParams.get("code");
      const state = url.searchParams.get("state");
      const cookie = request.headers.get("cookie") || "";
      const saved = (cookie.match(/(?:^|;\s*)oauth_state=([^;]+)/) || [])[1];
      if (!code || !state || state !== saved) {
        return popupPage(env.SITE_ORIGIN, "error", { message: "Login check failed. Please try again." });
      }
      const res = await fetch("https://github.com/login/oauth/access_token", {
        method: "POST",
        headers: { "content-type": "application/json", accept: "application/json" },
        body: JSON.stringify({
          client_id: env.GITHUB_CLIENT_ID,
          client_secret: env.GITHUB_CLIENT_SECRET,
          code,
        }),
      });
      const data = await res.json();
      if (data.error || !data.access_token) {
        return popupPage(env.SITE_ORIGIN, "error", { message: data.error_description || "GitHub login failed." });
      }
      return popupPage(env.SITE_ORIGIN, "success", { token: data.access_token, provider: "github" });
    }

    return new Response("MyAxolotl editor login service.", { status: 200 });
  },
};
