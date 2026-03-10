import { defaultRuntimeProfile } from "@textbridge/config";
import { createHealthSnapshot } from "@textbridge/contracts";

export function bootstrapApi() {
  return createHealthSnapshot("api", defaultRuntimeProfile.name);
}
