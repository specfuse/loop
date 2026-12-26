---
class: fixed
trace: #3862
---
memory-regression measures a previous release deployed up to 30 days earlier (working-set samples were read over the 7-day version lookback only), and a matched pod with no sample at its compared age no longer turns into a skip line saying no pod matched
