---
name: archive-superseded-package-mails
description: "Use when the user wants to clean up/archive Gmail messages about incoming packages once newer status updates make older ones redundant, or once a package has been delivered."
---

# Archive superseded (and delivered) package/shipment emails

Goal: keep the inbox free of package-tracking clutter, without ever losing information — every email stays in Gmail (searchable in All Mail), this only removes the INBOX label (archives it).

## Scope: which emails this covers

Order- and shipment-related emails from webshops (e.g. bol.com, AliExpress, CNC Kitchen, Sautershop, and similar) and carriers/postal services (PostNL, DHL, DPD, bpost, etc.): order confirmations, shipping confirmations, "package handed to carrier", "picked up", "left origin region", "customs", "out for delivery", and "delivered" notices.

Do NOT touch: payment receipts (PayPal, credit card), account/sign-up emails, review requests, marketing, or anything not about tracking a specific shipment's status.

## The archiving rules (from the user, keep exactly this logic)

1. **Webshop confirmation → archived once a carrier tracking email exists.** If you have an order/shipping confirmation from the webshop itself, and the carrier (PostNL, DHL, DPD, bpost, AliExpress logistics, etc.) has since sent an actual tracking email for that same order/package, the webshop confirmation can be archived.
2. **Older carrier update → archived once a newer one arrives.** If the carrier sends a new status update (with the tracking link again) for the same package, the previous status update(s) for that same package can be archived.
3. **Delivered package → archive the WHOLE chain, including the delivery confirmation itself.** Once a package's status has reached "delivered"/"bezorgd"/"afgeleverd", there's nothing left to track, so archive every email in that chain — the order confirmation, every intermediate carrier update, AND the final "delivered" email too. A delivered package should leave no trace in the inbox.

For a package that is NOT yet delivered, keep exactly one email in the inbox: the single latest status update (this is the one the user still needs, to know what to expect and when). Once it's delivered, that last email gets archived too per rule 3.

## How to execute

1. Run TWO kinds of search, not just one — they catch different things:
   a. The broad order/shipment sweep: by known merchant senders (e.g. `from:verkopen.bol.com`, `from:automail@bol.com`, `from:*aliexpress.com`, plus any other webshop domains the user mentions) and by carrier senders (PostNL, DHL, DPD, bpost) and generic subject keywords ("onderweg", "tracking", "shipped", "pakket").
   b. A DEDICATED delivered-mail sweep, sender-agnostic: search subjects/content for delivery-confirmation phrasing regardless of who sent it — "bezorgd", "afgeleverd", "delivered", "in de brievenbus bezorgd", "we hebben je pakket (van X) afgeleverd", "has been delivered", etc. Do this explicitly every run, even if (a) already turned up plenty — delivery notices sometimes come from a carrier or one-off webshop that isn't in the known-sender list (e.g. a marketplace seller's own courier, a local postal service), so relying only on the known-sender list can miss them. Use `mcp__Gmail__search_threads` with a reasonable time window (e.g. `newer_than:30d`, or ask the user for the range if unclear) for both sweeps.
2. For each thread found by either sweep, read enough of it (`mcp__Gmail__get_thread` with `PLAIN_TEXT`) to extract: order number, item(s), and — critically — the carrier tracking/track-and-trace code. The tracking code is the reliable key for grouping emails into the same physical package: emails that share a tracking code belong to the same chain, whichever sweep found them.
3. Watch for orders that split into MULTIPLE packages (common on bol.com marketplace orders with several sellers, or AliExpress orders shipped separately) — each distinct tracking code is its own chain with its own status; don't collapse different packages together just because they share an order number.
4. Whenever the delivered-mail sweep (step 1b) surfaces a "delivered" email, treat it as the trigger to close out that whole chain: pull its tracking code, then search once more for every other email carrying that same code or order number (even ones the broad sweep in step 1a didn't surface, e.g. an older order confirmation from a sender not on the known list) so nothing from a completed delivery is left behind.
5. Within each chain (same tracking code / same package), sort by date and check the latest status:
   - **If delivered** ("bezorgd", "delivered", "afgeleverd", etc.): archive every email in the chain, including that delivery confirmation itself — nothing about a delivered package needs to stay in the inbox.
   - **If not yet delivered**: archive every email except the single latest status update; leave that one in the inbox so the user can still see what's coming and when.
6. Never archive a message you cannot confidently place in a chain (e.g. ambiguous item-to-package mapping) — when unsure, leave it and flag it to the user instead of guessing.
7. Archive by removing the INBOX label: `mcp__Gmail__unlabel_thread` with `labelIds: ["INBOX"]`. This is non-destructive (reversible via Gmail's "Move to Inbox").
8. Report back concisely: how many threads were archived, grouped by merchant/order — note which chains were fully cleared because they're delivered, versus which chains just had their older updates trimmed — and call out anything left alone due to ambiguity, plus which packages are still open in the inbox awaiting delivery.

## Notes

- If the Gmail MCP tools are deferred, load `mcp__Gmail__search_threads`, `mcp__Gmail__get_thread`, and `mcp__Gmail__unlabel_thread` via ToolSearch first.
- This is safe to re-run periodically (e.g. daily/weekly) since it only ever archives strictly superseded or fully-delivered chains and skips anything ambiguous.
- Don't skip the dedicated delivered-mail sweep (step 1b) just because the broad sweep (step 1a) already ran — they are complementary, and a delivered notice is exactly the signal that lets a whole chain be closed out.
