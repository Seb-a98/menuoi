# Menu Ơi: operations guide

Multilingual (EN/VI/KO/ZH) "explained" QR menus for tourist-facing restaurants in Ho Chi Minh City.

## Layout
| Path | What it is |
|---|---|
| `menus/<slug>.json` | One restaurant's menu data (the only file you edit per customer) |
| `build.py` | Turns every menu JSON into `site/m/<slug>/` (menu page, `qr.svg`, printable `card.html`) |
| `site/index.html` | Landing page for restaurant owners (Vietnamese) |
| `order.py` | Order records and offline VietQR payment codes |
| `config.example.json` | Template for bank details. The real `config.local.json` is git-ignored |
| `private/` | Orders and payment QR codes. Never publish this folder |

## Making a menu for a new restaurant
1. Get a photo of the menu and the business name. Ask for permission to publish their menu.
2. Copy `menus/demo-saigon.json` to `menus/<slug>.json`. Set `"is_demo": false` and fill in the dishes:
   - `vi_name` and `price` come from their menu, exactly as written.
   - Write `name` and `desc` for en/ko/zh. Descriptions explain what the dish *is* (main ingredients, how to eat it).
   - `contains` uses these tags: peanut, shellfish, fish, egg, gluten, dairy, soy, pork, beef, chicken.
   - Optional: `spice` (0–3), `veg` (true only if it has no meat and no fish sauce), `popular`.
   - **Confirm allergens and spice levels with the owner.** Never guess for a real customer.
3. Run `..\.venv\Scripts\python build.py --base-url <hosting URL>`. The build stops if a translation is missing.
4. Check it on a phone, send the link to the owner, and fix anything they ask for.
5. Free demo: only the first ~10 dishes, built the same way.

## Getting paid
1. One time, with the account holder (guardian): copy `config.example.json` to `config.local.json` and fill it in.
2. `..\.venv\Scripts\python order.py new --customer "Quan X" --plan starter` creates the order and a QR code in `private/qr/`.
3. Send the QR code to the customer. **Before using it with a real customer**, scan a test code in your bank app and check that the name, amount and memo look right. Don't pay; just check, then cancel.
4. Run `order.py paid <ID>` only after the money shows up in the bank app. Then add it to `business/finances.md`.

## Local preview
`python -m http.server 8765 --directory site`, then open http://localhost:8765
