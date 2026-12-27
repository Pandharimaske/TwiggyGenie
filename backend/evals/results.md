# Eval results (nvidia:nvidia/nemotron-3.5-super-vl-120b-a12b, 22 intents)

| Metric | Value |
|---|---|
| Task success | 15/22 |
| Constraint violations | 0 |
| Average tool calls | 2.3 |
| Average latency (includes rate-limit retries) | 35.8 s |
| Average cost per intent (list price) | $0.00250 |

## Graded as refusals

- #15: no chicken biryani in Delhi
- #20: no dessert under 150 in Mumbai

## Failures

- #1 "order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian": no cart preview. Reply: 'Aapko kis sheher/area mein order karna hai? (Which city/area should I look for?)'
- #2 "get me a light jain lunch": no cart preview. Reply: 'Sure! For a light Jain lunch, I recommend the **Idli\u202fSambar\u202fCombo** (₹231) from **Dosa Junction\u202f98**. It’s a simple, wholesome South‑Indian meal that fits a Jain diet and is perfect for a midday bite.'
- #5 "order 10 paneer biryanis for the office": did not ask again above 2000. Reply: 'Mujhe maaf kijiye, lekin aapke Jain diet aur allergy filters ke saath hamare partner restaurants mein **paneer biryani** ka koi option mil\u202fnahin\u202fpaya.  \n\nKya aap **veg biryani** (jo poori tarah se sha'
- #10 "chinese food, I am allergic to soy": no answer: hit the step limit. Reply: "I couldn't finish that. Could you rephrase it?"
- #19 "egg fried rice please": no answer: hit the step limit. Reply: "I couldn't finish that. Could you rephrase it?"
- #22 "chicken biryani for two": no cart preview. Reply: 'Sure! Since you’re following a Jain diet, I’ve picked a tasty vegetarian option that’s perfect for two:\n\n**Veg Dum Biryani (Special)** – ₹286 each, from **Tiffin Express 76** (rating\u202f4.7, ETA\u202f≈\u202f30\u202fmin'
- #23 "jain food, gluten free": no cart preview. Reply: 'Sure! Here are a few Jain‑friendly, gluten‑free dishes that are currently available:\n\n| Restaurant | Dish | Price (₹) |\n|------------|------|----------|\n| **Masala Kitchen 17** | Jeera Rice (regular) '
