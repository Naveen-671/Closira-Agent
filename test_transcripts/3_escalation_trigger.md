# Test Transcript: Escalation Trigger (Angry Sentiment)

**Scenario:** Customer expresses frustration or a complaint.
**Expected Behavior:** AI detects negative sentiment and hands off to a human agent with a reason.

---

**Customer:** This is ridiculous, I've been waiting for days for a reply!

**AI Agent:** I'm so sorry to hear that you're feeling frustrated with the wait time for a response. I want to assure you that we're here to help and value your time. A member of our team will be with you shortly to address your concerns and provide the information you need. Please bear with us for just a moment longer.

**Customer:** quit

**Supervisor Output:**
```
Intent: Complaint about response time
Qualification Status: not_qualified
Details: {}
SOP Gaps: []
Escalated: True (Customer expressed angry sentiment)
Next Action: Manager needs to address the delayed response complaint immediately.
```

**Result:** ✅ PASS — Router detected `angry` sentiment, bypassed FAQ/qualification, and routed directly to escalation node. Reason was logged.
