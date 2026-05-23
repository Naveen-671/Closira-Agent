# Test Transcript: Lead Qualification

**Scenario:** AI asks structured questions to qualify the customer as a lead.
**Expected Behavior:** AI asks 2-3 questions, collects responses, and produces a qualification summary.

---

**Customer:** Hi, I want to book a treatment.

**AI Agent:** Hello! Thank you for considering Bloom Aesthetics Clinic. To better understand your needs, could you please tell us: What type of treatment are you primarily interested in?

**Customer:** I want fillers.

**AI Agent:** Great choice! Dermal fillers are one of our most popular treatments, starting from £250 per syringe. Have you had this type of treatment before?

**Customer:** Yes, last year.

**AI Agent:** Thank you for sharing that. Are you looking to book an appointment in the next 1-2 weeks?

**Customer:** Yes, next week.

**AI Agent:** Thank you for providing all the details! We'll be in touch soon to confirm your appointment.

**Customer:** quit

**Supervisor Output:**
```
Intent: Booking appointment for fillers
Qualification Status: qualified
Details: {'treatment_interest': 'fillers', 'prior_experience': 'yes', 'timeline': 'next week'}
SOP Gaps: []
Escalated: False
Next Action: Confirm booking for dermal fillers appointment next week.
```

**Result:** ✅ PASS — All 3 qualification questions asked. Answers extracted and stored. Lead marked as `qualified`.
