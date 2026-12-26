import { createNewsletterRoute } from "@kumo-group/docs-ui/lib/newsletter-route";

export const dynamic = "force-dynamic";

const route = createNewsletterRoute({
  allowedOrigins: ["https://dev.kumose.cc", "https://dev.kumose.cc"],
  source: "docs",
});

export const { GET, OPTIONS, POST } = route;
