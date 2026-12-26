import { preload } from "react-dom";
import "@kumo-group/docs-ui/search.css";
import { Provider } from "@/components/provider";
import { buttonVariants } from "@/components/ui/button";
import { cn } from "@kumo-group/docs-ui/lib/cn";
import {
  AGENT_RETRIEVAL_NOTE_LEAD,
  AGENT_RETRIEVAL_NOTE_REST,
  AGENT_RETRIEVAL_REQUEST,
} from "@/lib/agent-retrieval";
import { getBaseUrl, withDocsBasePath } from "@/lib/urls";
import "./global.css";
import localFont from "next/font/local";
import { DM_Mono, DM_Sans } from "next/font/google";
import type { Metadata } from "next";
import type { ReactNode } from "react";
import Link from "next/link";
import Script from "next/script";
import { FontAwesomeScript as EclipseFA } from "@kumo-group/eclipse";
import { Banner } from "fumadocs-ui/components/banner";
import { ArrowRightIcon } from "lucide-react";

// Inter's shared Unicode-ranged CSS keeps one composite family, including
// non-Latin text, without preloading two full font files.
// Sora replaces Mona Sans VF as the display face. next/font/local has no
// per-source `unicode-range`, so only the latin subset is preloaded here; the
// latin-ext subset is served by the plain "Sora" @font-face in the package's
// fonts.css, which sits directly behind this variable in the family stack.
const sora = localFont({
  src: "../../node_modules/@kumo-group/eclipse/dist/static/fonts/SoraVF-latin.woff2",
  weight: "100 800",
  style: "normal",
  variable: "--font-sora",
  display: "swap",
});

// Code face — unchanged by the rebrand.
const monaSansMono = localFont({
  src: "../../node_modules/@kumo-group/eclipse/dist/static/fonts/MonaSansMonoVF.woff2",
  variable: "--font-mona-mono",
  display: "swap",
  weight: "200 900",
});

// Eclipse's text and code faces, used by the sidebar only (global.css,
// "Sidebar — Eclipse navigation"). The page keeps Inter and Mona Sans Mono.
const dmSans = DM_Sans({
  subsets: ["latin"],
  weight: ["400", "500"],
  variable: "--font-dm-sans",
  display: "swap",
});

const dmMono = DM_Mono({
  subsets: ["latin"],
  weight: ["400"],
  variable: "--font-dm-mono",
  display: "swap",
});

export const metadata: Metadata = {
  metadataBase: new URL(getBaseUrl()),
  title: {
    default: "Kumo Documentation",
    template: "%s | Kumo Documentation",
  },
  description:
    "Documentation for Kumo ORM, Kumo Postgres, Kumo Accelerate, and the Kumo ecosystem. Build type-safe database applications with ease.",
};

export default function Layout({ children }: { children: ReactNode }) {
  const docsUrl = new URL(withDocsBasePath("/"), getBaseUrl()).toString();
  const llmsTxtUrl = new URL(withDocsBasePath("/llms.txt"), getBaseUrl()).toString();

  // Preload the same URL as the Unicode-ranged CSS face, without a second
  // Next font family or duplicate binary. Body text must not swap line wraps.
  preload(
    new URL(
      "../../node_modules/@kumo-group/eclipse/dist/static/fonts/subsets/InterVariable-latin.woff2",
      import.meta.url,
    ).href,
    { as: "font", type: "font/woff2", crossOrigin: "anonymous", fetchPriority: "high" },
  );
  return (
    <html
      lang="en"
      className={`${sora.variable} ${monaSansMono.variable} ${dmSans.variable} ${dmMono.variable}`}
      suppressHydrationWarning
    >
      <head>
        <script
          type="application/ld+json"
          dangerouslySetInnerHTML={{
            // Docs is an independently deployed documentation application,
            // but its public URL is a section of the Kumo developer site.
            // Keep the parent Website and publisher relationships explicit;
            // do not declare Docs as a competing top-level Website.
            __html: JSON.stringify({
              "@context": "https://schema.org",
              "@type": "CollectionPage",
              name: "Kumo Documentation",
              url: docsUrl,
              isPartOf: {
                "@type": "WebSite",
                url: getBaseUrl(),
              },
              publisher: {
                "@type": "Organization",
                url: "https://kumose.cc",
              },
            }),
          }}
        />
        {/* CookieYes CMP — declared first so its consent hooks are in place
            before any other consent-gated script can execute */}
        <Script
          id="cookieyes"
          src="https://cdn-cookieyes.com/client_data/96980f76df67ad5235fc3f0d/script.js"
          strategy="afterInteractive"
        />
                                                {/* FontAwesome — icons are non-critical; explicit strategy avoids
            Next.js silently defaulting to afterInteractive without a source hint */}
        <Script
          src={EclipseFA}
          crossOrigin="anonymous"
          data-auto-add-css="false"
          strategy="afterInteractive"
        />
      </head>
      <body className="flex flex-col min-h-screen">
        {/* Hidden llms.txt directive for AI agents. It must be the FIRST child
            of <body>: agent-readiness audits (afdocs "llms-txt-directive-html")
            measure the directive's byte position within the body and flag it as
            "buried" when it sits past 50% — which happens if it renders inside
            the page content, after the sidebar markup. data-markdown-ignore
            keeps it out of the HTML/markdown parity comparison; aria-hidden and
            tabIndex={-1} keep it away from screen readers and the tab order
            (audits read the raw HTML, not the accessibility tree).
            The last sentence advertises the retrieval endpoint (see
            lib/agent-retrieval.ts). It is text, not a link, so crawlers do not
            follow it, and React escapes the <question> placeholder, which
            would otherwise parse as an element and vanish. data-nosnippet
            keeps the note out of search-result snippets. */}
        <div
          data-markdown-ignore
          data-nosnippet
          aria-hidden="true"
          style={{
            position: "absolute",
            width: 1,
            height: 1,
            padding: 0,
            margin: -1,
            overflow: "hidden",
            clip: "rect(0, 0, 0, 0)",
            whiteSpace: "nowrap",
            border: 0,
          }}
        >
          For the complete Kumo documentation index optimized for AI agents, see{" "}
          <a href={llmsTxtUrl} tabIndex={-1}>
            {llmsTxtUrl}
          </a>
          {". A markdown version of every docs page is available by appending "}
          <code>.md</code> to its URL. {AGENT_RETRIEVAL_NOTE_LEAD}{" "}
          <code>{AGENT_RETRIEVAL_REQUEST}</code>
          {AGENT_RETRIEVAL_NOTE_REST}
        </div>
        {/* Skip link: the first tab stop, hidden until focused, so keyboard
            readers can jump past the banner, header and sidebar (about 37
            stops) straight to the page. After the llms.txt directive, which
            must stay the first child of <body>. */}
        <a
          href="#nd-page"
          data-markdown-ignore
          className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-100 focus:rounded-full focus:bg-fd-foreground focus:px-4 focus:py-2 focus:text-sm focus:font-medium focus:text-fd-background focus:outline-none focus:ring-2 focus:ring-fd-foreground/40"
        >
          Skip to content
        </a>
        <Banner
          id="kumo-orm-8-docs"
          height="3.25rem"
          className="kumo-next-banner text-fd-foreground"
        >
          <div className="kumo-next-banner-content flex w-full items-center justify-center gap-2 pr-8 text-xs sm:text-sm">
            <span className="font-semibold">Kumo ORM 8 is here.</span>
            <span className="hidden text-fd-muted-foreground sm:inline">
              The docs now default to Kumo ORM 8. Kumo ORM 7 docs stay at /orm/v7.
            </span>
            <Link
              href="/getting-started"
              className={cn(
                buttonVariants({ variant: "secondary", size: "sm" }),
                "kumo-next-banner-cta h-7 shrink-0 whitespace-nowrap px-2 py-1 text-xs",
              )}
            >
              Read the docs
              <ArrowRightIcon className="size-3.5" aria-hidden="true" />
            </Link>
          </div>
        </Banner>
        <Provider>{children}</Provider>
      </body>
    </html>
  );
}
