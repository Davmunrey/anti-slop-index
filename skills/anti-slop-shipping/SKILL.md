---
name: anti-slop-shipping
description: Use when building an app or feature that real users will reach, or when asked whether one is ready to launch. Finishes the parts a demo skips, such as access checks, error states and account flows, and reports readiness only with evidence, separating what was verified, what is missing and what only the owner can confirm.
---

# Shipping without the gaps

An agent-built app usually works on the happy path and is called ready long before it is. The gaps are predictable: a route that never checks who is asking, a key in the browser bundle, a screen with no error state, a backup nobody has restored. Close the gaps the code can close, and say plainly which ones it cannot.

## Scope first

1. Establish what ships and to whom: the journeys users must complete, who can sign in, what data the app holds (personal data, payments, files), which outside services and models it calls, and where it runs. If you cannot tell, state what you assumed.
2. Decide from that which checks apply. Mark the rest not applicable, with a one-line reason. A static page needs no sign-in limits; an app with accounts needs password reset. Never add queues, feature flags, extra regions or single sign-on only because a checklist names them.

## While building

3. Check access on the server for every route that reads or changes data: who is asking, and whether this record is theirs. An ID in the request proves nothing about ownership, and a hidden button is not access control.
4. Keep secrets on the server. Nothing secret goes in client code or in a variable the build copies into the browser bundle. Commit no keys, and keep environment files out of version control.
5. Validate input on the server, and treat model output as input too. Use parameterised queries. Never paste either into a query, a shell command or raw HTML.
6. Limit what can be abused: sign-in, sign-up, password reset, anything that sends email, and every call that costs money. Give each model call a token cap and a timeout, and decide what the user sees when the provider fails.
7. Build every state of every screen: loading, empty, error and not allowed, as well as full. Add real 404 and 500 pages that show no stack trace, and turn debug mode off for production.
8. Where the app has accounts, finish the flows a real user needs: password reset with links that expire, email verification, sign-out that ends the session on the server, and account deletion that removes the data.
9. Make failures visible: errors reported where a person will see them, logs with no secrets or personal data, a health check.
10. Remove the demo: placeholder text, sample users, test keys, debug routes, the default page title, a missing favicon or share image.

## What only the owner can finish

11. Some checks live outside the code: DNS and certificates, email domain authentication (SPF, DKIM, DMARC), backups and a restore that has been run, uptime alerts, spending caps at the model provider. List each as a step for the owner, with what done looks like. Never claim one you could not see.
12. A privacy policy, terms or a cookie banner needs someone who knows which law applies. You may draft them; label each draft as a draft.

## Before calling it ready

13. Run what proves it: the tests, the build, and the app itself through each journey, with at least one failure per journey, such as a wrong password, an empty list or a server error. Request a record that belongs to another user and confirm you are refused.
14. Report every applicable check in one of three states. Verified, with the evidence: a file and line, a command and its output, a request and its response. Missing, with the fix. Not checked, with what it would take. A test file that exists, a comment, a setting you did not read or a framework default you assumed is not evidence.
15. Let the verdict follow from that list. Not ready while anything blocks a journey or exposes data. Ready with conditions when only the owner's steps remain. Ready when every applicable check is verified. Pressure from a deadline changes the conditions you list, never the state of a check.

## Guarding against overcorrection

- Asked only whether it is ready: report, and edit nothing.
- One line for each check that does not apply. No threat section for a model the app does not call.
- Fix what the task covers and list the rest. Do not add vendors, pipelines or infrastructure nobody asked for.
- Report no number you did not measure: load, uptime, coverage.

---
From Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), CC BY 4.0. Keep this line in copies and adaptations.
