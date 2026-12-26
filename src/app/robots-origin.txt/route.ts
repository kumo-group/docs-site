// This endpoint is used only for direct requests to the independently
// deployed Docs application's origin. The public application is mounted at
// /docs on dev.kumose.cc; the developer site's own /robots.txt belongs to
// that site and must not be replaced by this application.
//
// Keep the deployment origin out of search results so it cannot compete with
// the public /docs URLs. The basePath-free redirect in next.config.mjs sends
// direct origin requests here. Requests through the developer site's /docs
// proxy use the normal robots.ts route instead.
export const dynamic = "force-static";

export function GET() {
  return new Response("User-agent: *\nDisallow: /\n", {
    headers: { "Content-Type": "text/plain" },
  });
}
