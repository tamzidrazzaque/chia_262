# Original portable TSVC s31111 standalone extraction

This extraction contains the original `test(float *A)` four-element sum and
the original s31111 sequence of eight adjacent calls for 2,000*10 outer
iterations. Only the original `s311 ` initialization of `a[i]=1/(i+1)` is
retained. No TSVC runtime selector, unrelated kernel, or explicit RVV
reference is linked. The external no-op `dummy` call remains in the loop as in
the suite's separate compilation model.

The timed result is checked after the stop counter against an independently
computed scalar sum of the 32 input elements with a documented floating-point
tolerance; the input array also has a full-array hash. The extracted
translation unit allows GCC's normal loop and SLP vectorizers to decide how to
implement the four-element helper. `build_roles.sh` builds scalar-only,
stock-tuned, and Saturn-tuned roles. The current local compiler screen shows
stock and Saturn are byte-identical, so the duplicate is omitted from any
hardware run. This bounded extraction is diagnostic, not a standardized
whole-suite TSVC result.

Guest progress writes directly to inherited stderr; the benchmark never opens
`/dev/console` and cannot fail before `main` because a progress path is
unavailable.
