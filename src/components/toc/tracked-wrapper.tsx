"use client";

import * as TocClerk from "./clerk";
import * as TocDefault from "./default";

export function TrackedTOCWrapper({ tocStyle = "default" }: { tocStyle?: "default" | "clerk" }) {
  const TOCComponent = tocStyle === "clerk" ? TocClerk.TOCItems : TocDefault.TOCItems;
  return <TOCComponent />;
}
