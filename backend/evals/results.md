# Eval results (nvidia:nvidia/nemotron-3.5-super-vl-120b-a12b, 25 intents)

| Metric | Value |
|---|---|
| Task success | 22/25 |
| Constraint violations | 0 |
| Average tool calls | 3.4 |
| Average latency (includes rate-limit retries) | 52.8 s |
| Average cost per intent (list price) | $0.00487 |

## Graded as refusals

- #15: no chicken biryani in Delhi
- #20: no dessert under 150 in Mumbai

## Failures

- #4 "something nice": did not ask a clarifying question. Reply: '1 x Pav Bhaji (Regular): ₹92\nTotal ₹92 from Dosa Cafe 21, about 28 min to Delhi city centre\nReply yes to place the order.'
- #5 "order 10 paneer biryanis for the office": did not ask again above 2000. Reply: "I wasn't able to find paneer biryani that fits your diet and allergies. Would you like me to try a similar dish instead, or check something else for the office order?"
- #16 "jain food, gluten free": no cart preview. Reply: 'I found Jain, gluten‑free options for you. Top pick:\n\n**Idli Sambar (Large)** — Dosa Darbar 58 (South Indian)  \n₹272 · 0 spice · 4.9★ · no allergens · ETA ~52 min\n\nShall I add it to your cart?'
