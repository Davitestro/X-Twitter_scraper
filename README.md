# Twitter/X Scraper — Official + Unofficial

⚠️ **Before doing anything else: rotate every credential you pasted in chat.**
- Change the Gmail password.
- Regenerate the API key/secret, access token/secret, and bearer token at
  https://developer.twitter.com/en/portal/dashboard

Never put real secrets directly in code or commit them to git — always load
from `.env` (see `.env.example`).

## Setup

```bash
pip install -r requirements.txt
playwright install chromium   # only needed for the unofficial scraper
cp .env.example .env
# edit .env with your NEW, rotated credentials
```

## Usage

Uses Playwright to log in with your account and read the rendered page
directly, so it can grab actual reply text regardless of API tier or
tweet age.

```bash
python main.py https://x.com/someuser/status/1234567890123456789 --replies 10
```

Returns the same fields as above, plus a list of `first_replies` with
each reply's text, timestamp, and like count.

**Important limitations:**
- Violates X's Terms of Service — automated, non-API access to the site.
  Use only for personal/educational purposes, at your own risk.
- Expect CAPTCHAs / "unusual activity" checks, especially from server IPs.
- Selectors rely on `data-testid` attributes, the most stable hooks X
  currently exposes, but X does change these — expect occasional breakage
  and the need to update selectors.
- Session cookies are cached in `session_state.json` after first login to
  reduce how often you trigger login flows (delete this file to force a
  fresh login).
