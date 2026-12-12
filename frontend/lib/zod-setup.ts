import { z } from "zod";

// Zod 4 probes `new Function("")` to decide whether it may compile fast-path
// validators. Our Content-Security-Policy forbids eval, so the browser logs a
// violation for that probe even though Zod catches it. `jitless` skips the probe
// and uses the plain validators (no practical difference for form-sized data).
z.config({ jitless: true });
