# Receipt prices and motion graphics

## Product evidence

Create a structured product table with receipt row, display name, packaging evidence, spoken mention, source time, final timeline time, quantity, unit, unit price, line total, deposit and confidence. Match speech, packaging and receipt together; abbreviated receipt labels alone are insufficient. Keep the receipt image, actual shopping data, source date and evidence of the claimed price basis in the creator project. A dated listing supports the price it shows at that time; a receipt or order summary supports only what the document establishes.

For Beauty by Szimi, follow [beauty-by-szimi.md](beauty-by-szimi.md): use receipt prices by default; when the exact Tesco product is identified but its receipt price is unavailable, the user's approved public Tesco listing price may be used and must be labeled as a listing price. Use **„Blokk szerint”** only for receipt-supported amounts. Ask about any unresolved product or price and block rendering until it is resolved.

Price semantics must remain explicit: Ft/db, Ft/csomag and Ft/kg are distinct. Weighted products can display a kilogram price with the actual weight and charged line total underneath. Separate bottle deposits where relevant. Check arithmetic and the whole receipt, including products consumed before filming or never shown. Use substantiated values for cards; leave unresolved amounts out of the picture until reviewed. Follow the creator's preference on estimated prices and do not conceal uncertainty by displaying an unverified exact amount. Captions describe what was said even if the speaker rounded an amount.

## Graphics construction

Use the creator's approved design tokens and source templates. Build a small consistent set: opening title, product-price bubble, recipe steps and final-total reveal. Let the same editable source asset serve many timeline instances through per-instance properties. Store source JSX, property schema, dimensions, duration units, runtime and required fonts together. A rendered overlay is not its editable source.

Prefer generous rounded shapes, deliberate spacing, readable type and smooth eased motion when that matches the brief. Place the graphic beside the face/product/captions. Keep animations in local clip time and use the actual composition frame rate. Avoid unbounded springs, excessive bounce and constant attention grabs.

Recipe steps must follow the actual spoken method; reveal them near the corresponding explanation. Show the total at the approved story point, including a comparison with an earlier estimate only when the footage supports it. A shorter social clip needs a separate composition and crop review.

## Visual verification

Check entrance, fully visible state and exit on real footage. Test the longest product name, large amounts, units, quantity notes, accented characters and font availability. Check instance duration and placement in final timeline time, not raw source time. Inspect the first and last frame of an overlay for cut-off movement or a stuck exit. Recheck after any crop, subtitle-style or timing change.

Application-specific graphic runtimes must be named honestly. A template checked in ChatCut's Remotion runtime is not thereby tested as a standalone Remotion composition or in HyperFrames. Keep legacy style prototypes labeled so they cannot silently replace the approved final look.

## Non-optional coverage and readability gate

For Beauty by Szimi, every visibly presented product has a verified card. The shown-product table and rendered-card timeline must match exactly; require 100% coverage and zero silent exclusions. If the receipt match or paid price is unclear, stop and ask Szimi rather than leaving the card out or guessing. Target at least 5 seconds total display with 4 seconds settled for reading, longer for long names or notes. Compare source rows, generated graphics, and actual rendered timestamps before any full render.

The approved Camera 02 frame is a source component, not a look to approximate from a still. Every review composition must import `Camera02Frame.tsx`, wrap the live top-view footage with it, and be rendered from that composition. Reference MP4s may guide styling, but must never be resized or repackaged as a current episode preview. Verify a frame from each review export shows the component's rounded warm frame, `02 / KAMERA / FELÜLNÉZET`, and REC indicator before sharing it.
