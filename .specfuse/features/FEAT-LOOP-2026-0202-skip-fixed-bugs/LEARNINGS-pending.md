<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Pending learnings — FEAT-LOOP-2026-0202

- [FEAT-LOOP-2026-0202/G1-CLOSE] A clause that bounds a value by "after" or "before" needs a test at
  equality, and a clause that says a field is zero "if present" needs an assertion on that field,
  not only on its sibling. Here the code was right on both and replacing the strict comparison, or
  setting `cost_usd`, failed no test.
