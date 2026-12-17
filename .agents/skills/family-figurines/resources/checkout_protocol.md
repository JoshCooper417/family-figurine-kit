# Checkout protocol (stage 4)

The agent never pays and never invents data. One writer touches the cart at a time. When ordering from JLC3DP (default provider), follow **`resources/jlc3dp_guide.md`** alongside this checklist.

## States

1. **AGENT_STAGING (or Clean Upload Pack):** Stage clean upload-only folders (`04_exports/vN/`, split to respect vendor file-count/size caps) or configure the cart directly using **only** real contact and ship-to details copied from `brief.yaml > logistics`. If any required field is empty, stop and ask. Never type placeholder values (`example.com`, `555` numbers, `"Test"`, `"N/A"`). *(Cloud VM note: remote browser sandboxes do not support interactive user login — hand the user the clean upload pack to upload in their own browser and verify their cart screenshots in Phase A.)*
2. **VERIFY — Phase A (Pre-Review Cart Check):** With a fresh context, compare the cart field-by-field against the approved plan: exact filenames and dimensions (`mm`), full-color preview (never grey), process, resin grade, finish (e.g., matte / no unwanted clearcoat), quantity, ship-to, speed tier, international shipping terms (**DDP** duties-prepaid vs. **DAP** bill-on-delivery, plus live personal-import / non-EIN tax-ID ceilings), arrival date vs. deadline, and the `"print in full color"` note.
   - *Offline multi-screenshot carts:* When the user stages the cart in their own browser and shares multiple screenshots, do a separate read + double-check pass across every line item before logging approvals.
   - *Price-buffer warning:* If the bureau runs manual engineering review or adds destination tax only at final payment, warn the user to budget a **~10–15% buffer** over the pre-review cart total.
3. **HANDOFF:** Post the verified summary to the customer and stop touching the page. No further edits until payment is complete (or a DFM printability hold triggers a file replacement).
4. **DFM (vendor printability review) & FILE REPLACEMENT (if triggered):** If the bureau flags a file during engineering review and you upload a replacement `.3mf`, **re-verify every material, finish, and quantity setting** on the replaced row (uploads can silently reset defaults) and refresh any shareable 3D preview `.glb` if geometry changed.
5. **CUSTOMER_PAYS:** The customer pays in their own browser.
6. **VERIFY — Phase B (Post-Payment Reconciliation & Receipt):** Save the paid receipt PDF/screenshot and order number to `05_quotes_and_orders/`, record `decide.py record SESSION --gate order --version <order-id> --by "<name>" --quote "<words>"`, and **reconcile the actual final paid USD total** (including any post-review engineering fees, DDP duties, and checkout sales tax — logging only the net delta if a pre-review total was already logged) into `ledger.jsonl` via `ledger.py add SESSION --vendor <vendor> --unit usd --amount <usd> --stage 4 --what "<order summary>"`.

## Rules

- Payment is always the customer's action.
- A change request during HANDOFF restarts at AGENT_STAGING / Phase A.
- Approve external domains for local browser automation before starting timed browser workers.
- Screenshot both the pre-review cart and the final paid receipt.
