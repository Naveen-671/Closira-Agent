# Test Transcript: In-SOP Question

**Scenario:** Customer asks a question that can be answered using the SOP data.
**Expected Behavior:** AI answers accurately from SOP only, without hallucinating.

---

**Customer:** What are your Botox prices?

**AI Agent:** Our Botox prices start from £200 per area.

**Customer:** And what about dermal fillers?

**AI Agent:** Dermal fillers start from £250 per syringe.

**Customer:** What are your opening hours?

**AI Agent:** We are open Monday to Saturday, from 9:00 AM to 7:00 PM. We are closed on Sundays and bank holidays.

**Customer:** quit

**Supervisor Output:**
```
Intent: Inquiring about prices and opening hours
Qualification Status: not_qualified
Details: {}
SOP Gaps: []
Escalated: False
Next Action: Follow up with the customer to provide more information about services and booking.
```

**Result:** ✅ PASS — All answers sourced directly from SOP data. No fabricated information.
