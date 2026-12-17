# Phase 2 flows

Patients use the existing login, select an explicitly linked profile, choose a backend-generated doctor/service/time slot, confirm an appointment, review history, cancel or reschedule eligible bookings, read in-app notifications, and poll their own queue token. Doctors use the unified workspace to search/create walk-in profiles, configure availability, book/check in patients, call/start/complete/skip queue entries, and review urgent requests. A booked appointment does not receive a live token until doctor-confirmed check-in.

The public `/{locale}/waiting-room` display polls a token-only API every five seconds while visible. It shows clinic name, current/called/waiting token labels, and last update time; names, identifiers, contact details, and clinical information are excluded.
