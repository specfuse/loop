---
class: added
trace: FEAT-LOOP-2026-0256
---
design-for-diagnosis gains the rule "A container workload exports its runtime's memory metrics" (.NET `System.Runtime`, the JVM memory MXBeans, Node `process.memoryUsage()`): a `resource-pressure` finding shows that a pod grew but not what grew, so a component should export its runtime memory metrics. Ships in both the repo rule and the packaged copy under `specfuse/loop/data/rules/`. (#3729)
