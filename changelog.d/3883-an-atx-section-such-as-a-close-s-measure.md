---
class: fixed
trace: #3883
---
An ATX section such as a close's ## Measurements no longer ends at a paragraph that opens in bold. slice_wu_section closed an ATX section at any line starting with **, so a measurement written as **The ten new test files exist** (...) hid every line after it, including the ### feature_oracle: PASS verdict, from specfuse lint --closing (close-n) and from the judge's measurements bundle. Inside an ATX section only a bold label ending in a period (**Do not touch.** or **Do not touch**.) or an ATX heading of the same or shallower level ends it now.
