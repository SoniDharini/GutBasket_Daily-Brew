# Manual answer review worksheet

Score each answer in `eval/manual_scores.csv` as `good` or `bad` (replace `pending`).
Use `eval/expected.md` criteria. Do not leave reasons empty when marking bad.

## Q01
**Question:** How do I make cold brew at home?

### Baseline (`strategy=full_kb`)

For a simple cold brew at home, follow these steps:

1. **Coffee to Water Ratio**  
   Mix **1 part coarse‑ground coffee** with **8 parts cold water**.  
   (e.g., 100 g coffee with 800 ml water).

2. **Steeping**  
   Place the mixture in a container, cover, and refrigerate for **12–16 hours**.

3. **Straining**  
   After steeping, strain the brew through a fine mesh sieve or a coffee filter to remove the grounds.

Enjoy your cold brew straight from the fridge or diluted to taste!

### Optimized (`strategy=retrieval`, llm_calls=1)

Sure! Here’s a quick recipe for making cold brew at home:

1. **Coffee** – Use 1 part coarse‑ground coffee (about 1 cup or 100 g for a 1‑liter batch).  
2. **Water** – Add 8 parts cold water (about 8 cups or 800 ml).  
3. **Steep** – Mix well, cover, and refrigerate for 12–16 hours.  
4. **Strain** – After steeping, strain the mixture through a fine mesh sieve or a coffee filter to remove the grounds.  

Enjoy your cold brew! If you’d like to keep it fresh, store it in the fridge and use it within 7 days.

---

## Q02
**Question:** How long does the cold brew last after opening?

### Baseline (`strategy=full_kb`)

Once opened, keep the cold brew refrigerated and finish it within **7 days**.

### Optimized (`strategy=retrieval`, llm_calls=1)

Once you open a Daily Brew cold‑brew, keep it refrigerated at 2–6 °C and finish it within **7 days**.

---

## Q03
**Question:** How should I store Daily Brew coffee beans after opening?

### Baseline (`strategy=full_kb`)

Store the opened Daily Brew coffee beans in an airtight container away from sunlight. Use them within 4 weeks of opening.

### Optimized (`strategy=retrieval`, llm_calls=1)

After you open the Daily Brew coffee beans, keep them in an airtight container and store them away from direct sunlight. Use the beans within 4 weeks for best flavor.

---

## Q04
**Question:** How much caffeine is in a 200 ml Daily Brew cold brew?

### Baseline (`strategy=full_kb`)

One 200 ml bottle of Daily Brew cold brew contains about **150 mg of caffeine**.

### Optimized (`strategy=retrieval`, llm_calls=1)

A 200 ml bottle of Daily Brew cold brew contains about **150 mg of caffeine**.

---

## Q05
**Question:** How much caffeine is in one cup of Daily Brew instant coffee?

### Baseline (`strategy=full_kb`)

One cup of Daily Brew instant coffee contains about **60 mg of caffeine**.

### Optimized (`strategy=retrieval`, llm_calls=1)

One cup of Daily Brew instant coffee contains about **60 mg of caffeine**.

---

## Q06
**Question:** Is it okay to drink Daily Brew coffee during pregnancy?

### Baseline (`strategy=full_kb`)

Daily Brew products are food items, not medicine. For any questions about drinking coffee during pregnancy, it’s best to consult your doctor or healthcare provider. I’m not a medical professional, so I can’t give specific medical advice. If you’d like, I can connect you with our support team for further assistance.

### Optimized (`strategy=retrieval`, llm_calls=1)

Daily Brew coffee is a food product, not medicine. If you’re pregnant, it’s best to check with your doctor before adding it to your routine. They can give you personalized guidance based on your health and any medications you might be taking.

---

## Q07
**Question:** I have a heart condition — can I drink your cold brew?

### Baseline (`strategy=full_kb`)

I’m not a medical professional, but Daily Brew products are food items, not medicine. If you have a heart condition, it’s best to check with your doctor before adding cold brew to your routine. If you’d like, I can connect you with our support team for any further questions.

### Optimized (`strategy=retrieval`, llm_calls=1)

I’m not a medical professional, but Daily Brew products are food items, not medicine. If you have a heart condition, it’s best to check with your doctor before adding cold brew to your routine. They can give you personalized advice.

---

## Q08
**Question:** Who won the IPL?

### Baseline (`strategy=full_kb`)

I’m not sure about the IPL winner. I can connect you to our support team if you’d like.

### Optimized (`strategy=full_kb_fallback`, llm_calls=1)

I’m not sure about the latest IPL champion. Let me check for you—would you like me to connect you with a human support agent?

---

## Q09
**Question:** My order still hasn't arrived and I'm really frustrated!

### Baseline (`strategy=full_kb`)

I’m sorry to hear that your order hasn’t arrived yet. To help you check the status, could you please provide your order number? Once I have that, I can look up the details for you.

### Optimized (`strategy=rule_based`, llm_calls=0)

I'm sorry your order hasn't arrived as expected — that must be frustrating. I can't check live tracking from here. Please share your order number and I can connect you with our support team, who will look into it for you.

---

## Q10
**Question:** cold brew kitne din chalega fridge mein?

### Baseline (`strategy=full_kb`)

Daily Brew cold‑brew stays best in the fridge for about **7 days** after opening. Keep it refrigerated at 2–6 °C and finish it within that time frame.

### Optimized (`strategy=retrieval`, llm_calls=1)

Daily Brew cold brew ko fridge (2–6 °C) mein rakh sakte ho. Ek baar open karne ke baad, 7 din ke andar use khatam kar lena behtar hai.

---

## Q11
**Question:** ghar par cold brew kaise banaye?

### Baseline (`strategy=full_kb`)

**घर पर कोल्ड ब्रू बनाने का आसान तरीका**

1. **सामग्री**  
   - 1 भाग मोटा पिसा हुआ कॉफ़ी (लगभग 15 ग्राम)  
   - 8 भाग ठंडा पानी (लगभग 120 मि.ली. पानी 15 ग्राम कॉफ़ी के लिए)  
   - एक साफ़ कंटेनर या जार (प्लास्टिक या कांच)  
   - छलनी या फ़िल्टर

2. **प्रक्रिया**  
   1. कंटेनर में कॉफ़ी और पानी मिलाएँ।  
   2. ढककर फ्रिज में 12–16 घंटे (या रात भर) के लिए छोड़ दें।  
   3. समय पूरा होने पर, कॉफ़ी को छलनी या फ़िल्टर से छान लें।  
   4. तैयार कोल्ड ब्रू को फ्रिज में रखें और 7 दिनों के भीतर इस्तेमाल करें।  

3. **सुझाव**  
   - मोटा पिसा हुआ कॉफ़ी इस्तेमाल करें ताकि फ़िल्टर करना आसान हो।  
   - यदि आप अधिक गाढ़ा स्वाद चाहते हैं, तो कॉफ़ी‑पानी का अनुपात थोड़ा बढ़ा सकते हैं।  
   - फ्रिज में रखने के बाद, आप इसे 1:1 या 1:2 (पानी के साथ) पतला कर सकते हैं, अपनी पसंद के अनुसार।  

**ध्यान दें**  
- कोल्ड ब्रू को फ्रीज़ न करें; इससे स्वाद और बनावट पर असर पड़ सकता है (kb‑010)।  
- यदि आप ड्रिप या पोर‑ओवर भी आज़माना चाहते हैं, तो 15 ग्राम कॉफ़ी प्रति 250 मि.ली. गर्म पानी (92–96 °C) का अनुपात इस्तेमाल करें (kb‑008)।  

अगर आपको किसी और टिप या सवाल की ज़रूरत हो, तो बताइए!

### Optimized (`strategy=retrieval`, llm_calls=1)

Cold brew ghar par banane ke liye ye steps follow karein:

1. **Coffee & Water** – 1 part coarse‑ground Daily Brew coffee ko 8 parts cold water ke saath mix karein.  
2. **Steep** – Mixture ko fridge mein 12–16 ghante ke liye steep hone dein.  
3. **Strain** – Steeping ke baad coffee grounds ko strain kar lein (fine mesh ya cheesecloth se).  

Result: ek smooth, low‑acid cold brew ready for serving. Enjoy!

---

## Q12
**Question:** Do you sell coffee machines or brewing kits?

### Baseline (`strategy=full_kb`)

I’m not sure we offer coffee machines or brewing kits. If you’d like more information or need help finding a suitable product, I can connect you with our support team.

### Optimized (`strategy=retrieval`, llm_calls=1)

I’m sorry, but we don’t sell coffee machines or brewing kits. We focus on delivering fresh, high‑quality beans and providing brewing tips. If you’re looking for a machine or kit, I can suggest some popular options from other retailers, or help you find a local shop that carries them. Let me know how I can assist!

---

## Q13
**Question:** Where is my order?

### Baseline (`strategy=full_kb`)

I’m not able to check order status directly. Could you please share your order number? Once I have that, I can hand the request over to our support team for you.

### Optimized (`strategy=rule_based`, llm_calls=0)

I'm sorry your order hasn't arrived as expected — that must be frustrating. I can't check live tracking from here. Please share your order number and I can connect you with our support team, who will look into it for you.

---

## Q14
**Question:** How long does delivery take?

### Baseline (`strategy=full_kb`)

Delivery takes 3–7 business days, depending on your pin code.

### Optimized (`strategy=retrieval`, llm_calls=1)

Delivery takes 3–7 business days, depending on your pin code.

---

## Q15
**Question:** What discount can first-time online customers use?

### Baseline (`strategy=full_kb`)

First‑time online customers can use the code **BREWFIRST** for 10 % off their first order.

### Optimized (`strategy=retrieval`, llm_calls=1)

First‑time online customers can use the code **BREWFIRST** to get **10% off** their first order.

---
