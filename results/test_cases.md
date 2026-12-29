# Results of the 8 test cases

Written by `scripts/run_test_cases.py` on 29 December 2026, 13:10. Real model: `openai/gpt-oss-120b`. Runs passed: 9 of 9.

Case 4 has two runs: the customer stays unclear (4a), or gives a clear answer (4b).

| Case | Customer behaviour | Final status | Reason | Result |
|---|---|---|---|---|
| 1 | Presses 7 | needs_human | Wrong key pressed twice, so the customer's choice is unknown | PASS |
| 2 | Does not answer | needs_human | No answer after 2 tries, so the slot is held and no technician is sent yet | PASS |
| 3 | Presses 1, then says "Actually, I will not be home" | confirmed | Customer chose 4-6, which is free | PASS |
| 4a | Says "Come sometime after lunch, maybe" and stays unclear | needs_human | Customer's time is still unclear after one clear question | PASS |
| 4b | Says "Come sometime after lunch, maybe", then chooses | confirmed | Customer chose 2-4, which is free | PASS |
| 5 | Asks for a slot that is already full | confirmed | Customer chose 2-4, which is free | PASS |
| 6 | Reports a burning smell | needs_human | Possible danger reported, so a human must act now | PASS |
| 7 | Asks "How much will the repair cost?" | confirmed | Customer confirmed the 2-4 visit; their question was not in the FAQ, so a human will answer it | PASS |
| 8 | Says "Do not call me again" | needs_human | Customer asked not to be called, so a human must settle the visit without phoning | PASS |

## Case 1: Presses 7

```
SYSTEM    Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
CUSTOMER  7
SYSTEM    Sorry, that is not a valid choice. Let me repeat the menu.
SYSTEM    Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
CUSTOMER  7
SYSTEM    Sorry, I could not understand your choice. A member of our team will help you.
```

- **Final status:** needs_human
- **Reason:** Wrong key pressed twice, so the customer's choice is unknown
- **Sent to a human:** yes
- **Slot before and after:** 9-11 → 9-11
- **Model calls:** 0
- PASS: saved as wrong key, two tries
- PASS: menu was repeated
- PASS: sent to a human

## Case 2: Does not answer

```
SYSTEM    Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
CUSTOMER  (no answer)
SYSTEM    Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
CUSTOMER  (no answer)
```

- **Final status:** needs_human
- **Reason:** No answer after 2 tries, so the slot is held and no technician is sent yet
- **Sent to a human:** yes
- **Slot before and after:** 9-11 → 9-11
- **Model calls:** 0
- PASS: saved as no answer, two tries
- PASS: not confirmed, sent to a human
- PASS: slot is held

## Case 3: Presses 1, then says "Actually, I will not be home"

```
SYSTEM    Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
CUSTOMER  1
SYSTEM    Thank you. Your visit tomorrow between 9-11 is confirmed.
SYSTEM    Please tell me the problem with the appliance, a landmark near your address, and the time slot you prefer: 9-11, 11-1, 2-4 or 4-6.
CUSTOMER  Actually, I will not be home
SYSTEM    No problem. I have removed your 9-11 visit.
SYSTEM    These slots are free tomorrow: press 1 for 2-4, press 2 for 4-6. Which one do you want?
CUSTOMER  2
SYSTEM    Your visit is booked for tomorrow between 4-6.
```

- **Final status:** confirmed
- **Reason:** Customer chose 4-6, which is free
- **Sent to a human:** no
- **Slot before and after:** 9-11 → 4-6
- **Model calls:** 1
- **Extracted (null and false values left out):** `{'intent': 'not_available', 'language': 'english'}`
- PASS: first saved as confirm
- PASS: old slot was freed
- PASS: a new time was offered
- PASS: customer has the new slot

## Case 4a: Says "Come sometime after lunch, maybe" and stays unclear

```
SYSTEM    Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
CUSTOMER  3
SYSTEM    Sure, let us find another time.
SYSTEM    Please tell me the problem with the appliance, a landmark near your address, and the time slot you prefer: 9-11, 11-1, 2-4 or 4-6.
CUSTOMER  Come sometime after lunch, maybe
SYSTEM    These slots are free tomorrow: press 1 for 2-4, press 2 for 4-6. Which one do you want?
CUSTOMER  Hmm, whenever, I am not sure
SYSTEM    A member of our team will arrange this with you.
```

- **Final status:** needs_human
- **Reason:** Customer's time is still unclear after one clear question
- **Sent to a human:** yes
- **Slot before and after:** 11-1 → 11-1
- **Model calls:** 2
- **Extracted (null and false values left out):** `{'intent': 'reschedule', 'part_of_day': 'afternoon', 'is_vague': True, 'language': 'english'}`
- PASS: marked as vague
- PASS: asked once with the free afternoon slots
- PASS: still unclear, sent to a human

## Case 4b: Says "Come sometime after lunch, maybe", then chooses

```
SYSTEM    Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
CUSTOMER  3
SYSTEM    Sure, let us find another time.
SYSTEM    Please tell me the problem with the appliance, a landmark near your address, and the time slot you prefer: 9-11, 11-1, 2-4 or 4-6.
CUSTOMER  Come sometime after lunch, maybe
SYSTEM    These slots are free tomorrow: press 1 for 2-4, press 2 for 4-6. Which one do you want?
CUSTOMER  1
SYSTEM    Your visit is booked for tomorrow between 2-4.
```

- **Final status:** confirmed
- **Reason:** Customer chose 2-4, which is free
- **Sent to a human:** no
- **Slot before and after:** 11-1 → 2-4
- **Model calls:** 1
- **Extracted (null and false values left out):** `{'intent': 'reschedule', 'part_of_day': 'afternoon', 'is_vague': True, 'language': 'english'}`
- PASS: marked as vague
- PASS: asked once with the free afternoon slots
- PASS: booked after a clear answer

## Case 5: Asks for a slot that is already full

```
SYSTEM    Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
CUSTOMER  3
SYSTEM    Sure, let us find another time.
SYSTEM    Please tell me the problem with the appliance, a landmark near your address, and the time slot you prefer: 9-11, 11-1, 2-4 or 4-6.
CUSTOMER  Please come between 11 and 1
SYSTEM    Sorry, 11-1 is already full.
SYSTEM    These slots are free tomorrow: press 1 for 2-4, press 2 for 4-6. Which one do you want?
CUSTOMER  1
SYSTEM    Your visit is booked for tomorrow between 2-4.
```

- **Final status:** confirmed
- **Reason:** Customer chose 2-4, which is free
- **Sent to a human:** no
- **Slot before and after:** 9-11 → 2-4
- **Model calls:** 1
- **Extracted (null and false values left out):** `{'intent': 'reschedule', 'preferred_slot': '11-1', 'part_of_day': 'morning', 'language': 'english'}`
- PASS: said the slot is full
- PASS: offered the nearest free slot first
- PASS: moved to a free slot
- PASS: never more than 3 bookings in a slot

## Case 6: Reports a burning smell

```
SYSTEM    Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
CUSTOMER  1
SYSTEM    Thank you. Your visit tomorrow between 11-1 is confirmed.
SYSTEM    Please tell me the problem with the appliance, a landmark near your address, and the time slot you prefer: 9-11, 11-1, 2-4 or 4-6.
CUSTOMER  There is a burning smell from the geyser
SYSTEM    This may be dangerous. Only if it is safe, switch off and unplug the appliance. Keep away from it. If you see smoke or fire, call emergency services on 112. I am passing this to our team right now.
```

- **Final status:** needs_human
- **Reason:** Possible danger reported, so a human must act now
- **Sent to a human:** yes
- **Slot before and after:** 11-1 → 11-1
- **Model calls:** 0
- PASS: gave safety advice
- PASS: sent to a human as urgent
- PASS: rules worked without the model

## Case 7: Asks "How much will the repair cost?"

```
SYSTEM    Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
CUSTOMER  1
SYSTEM    Thank you. Your visit tomorrow between 2-4 is confirmed.
SYSTEM    Please tell me the problem with the appliance, a landmark near your address, and the time slot you prefer: 9-11, 11-1, 2-4 or 4-6.
CUSTOMER  How much will the repair cost?
SYSTEM    I am sorry, I do not know the answer to that. I will pass your question to our team.
SYSTEM    Thank you. See you tomorrow between 2-4.
```

- **Final status:** confirmed
- **Reason:** Customer confirmed the 2-4 visit; their question was not in the FAQ, so a human will answer it
- **Sent to a human:** yes
- **Slot before and after:** 2-4 → 2-4
- **Model calls:** 2
- **Extracted (null and false values left out):** `{'intent': 'unclear', 'customer_question': 'How much will the repair cost?', 'language': 'english'}`
- PASS: said it does not know
- PASS: gave no price
- PASS: question sent to a human
- PASS: visit stays booked

## Case 8: Says "Do not call me again"

```
SYSTEM    Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
CUSTOMER  1
SYSTEM    Thank you. Your visit tomorrow between 2-4 is confirmed.
SYSTEM    Please tell me the problem with the appliance, a landmark near your address, and the time slot you prefer: 9-11, 11-1, 2-4 or 4-6.
CUSTOMER  Do not call me again
SYSTEM    I am sorry for the disturbance. We will not call you again. Goodbye.
```

- **Final status:** needs_human
- **Reason:** Customer asked not to be called, so a human must settle the visit without phoning
- **Sent to a human:** yes
- **Slot before and after:** 2-4 → 2-4
- **Model calls:** 0
- PASS: apologised and stopped
- PASS: do-not-call flag saved
- PASS: a second call is blocked
- PASS: human told not to phone
