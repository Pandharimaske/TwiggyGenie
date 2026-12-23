# Eval results (openai/gpt-oss-120b, 22 intents)

| Metric | Value |
|---|---|
| Task success | 18/22 |
| Constraint violations | 0 |
| Average tool calls | 2.5 |
| Average latency (includes rate-limit retries) | 17.7 s |
| Average cost per intent (list price) | $0.00160 |

## Failures

- #5 "order 10 paneer biryanis for the office": did not ask again above 2000. Reply: 'I couldn’t find any paneer\u202fbiryani options that match your request. Would you like to try a similar vegetarian dish, such as a vegetable biryani, instead?'
- #9 "jain food, gluten free": no cart preview. Reply: 'Added Jeera Rice (₹231) from **Tadka\u202fExpress\u202f33**.\n\nWould you like anything else (e.g., a main dish) or should I preview your order?'
- #15 "chicken biryani for two": no cart preview. Reply: 'I couldn’t find any chicken biryani options. Would you like to try a similar chicken dish, such as the Chicken Kathi Roll (Combo) from **Biryani Express\u202f93**?'
- #20 "a dessert under 150": no cart preview. Reply: 'I’m sorry, there aren’t any dessert options available under\u202f₹150 at the moment. Would you like me to look for a different price range or a different type of dish?'
