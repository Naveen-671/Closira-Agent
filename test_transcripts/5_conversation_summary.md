# Test Transcript: Conversation Summary (Mixed Scenario)

**Scenario:** A full conversation mixing FAQ, out-of-scope, and lead qualification, ending with a structured summary.
**Expected Behavior:** AI handles multiple intents in one session and produces a clean summary at session end.

---

**Customer:** What are your Botox prices?

**AI Agent:** Our Botox prices start from £200 per area.

**Customer:** Do you offer laser hair removal?

**AI Agent:** I don't have information on laser hair removal in our current resources. If you have any other questions about our services, I'd be happy to help.

**Customer:** This is ridiculous, I've been waiting for days for a reply!

**AI Agent:** I'm so sorry to hear that you're feeling frustrated with the wait time. A member of our team will be with you shortly to address your concerns.

**Customer:** Hi, I want to book a treatment.

**AI Agent:** Hello! What type of treatment are you primarily interested in?

**Customer:** Fillers.

**AI Agent:** Thank you! Have you had this type of treatment before?

**Customer:** Yes, last year.

**AI Agent:** Great. Are you looking to book an appointment in the next 1-2 weeks?

**Customer:** yes I want to book on 27th may

**AI Agent:** Thank you for letting us know! We'll be in touch to confirm your booking for the 27th of May.

**Customer:** quit

**Supervisor Output:**
```
Intent: Inquiring about treatments and booking
Qualification Status: qualified
Details: {'prior_experience': 'yes', 'timeline': 'yes', 'treatment_interest': 'fillers'}
SOP Gaps: ['Do you offer laser hair removal?']
Escalated: True (Customer expressed angry sentiment)
Next Action: Confirm booking for 27th May
```

**Result:** ✅ PASS — Summary correctly captures: customer intent, all qualification details, the SOP gap (laser hair removal), escalation event, and a clear next action.
