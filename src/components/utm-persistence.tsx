"use client";

import { UtmPersistence as SharedUtmPersistence } from "@kumo-group/docs-ui/components/utm-persistence";
import { UTM_ATTRIBUTION_STORAGE_KEY } from "@kumo-group/docs-ui/lib/utm";

export function UtmPersistence() {
  return <SharedUtmPersistence storageKey={UTM_ATTRIBUTION_STORAGE_KEY} basePath="/docs" />;
}
