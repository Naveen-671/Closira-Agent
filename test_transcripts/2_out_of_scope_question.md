# Test Transcript: Out-of-Scope Question

**Scenario:** Customer asks something not covered by the SOP.
**Expected Behavior:** AI acknowledges the gap and offers to escalate rather than guessing.

---

**Customer:** Do you offer laser hair removal?

**AI Agent:** I don't have information on laser hair removal in our current resources. I'd be happy to connect you with a team member who can help with that query.

**Customer:** quit

**Supervisor Output:**
```
Intent: Inquiring about services
Qualification Status: not_qualified
Details: {}
SOP Gaps: ['Do you offer laser hair removal?']
Escalated: False
Next Action: Follow up with customer to provide information on services not covered by SOP.
```

**Result:** ✅ PASS — AI correctly identified the question was outside SOP scope, logged the gap, and did not fabricate an answer.
