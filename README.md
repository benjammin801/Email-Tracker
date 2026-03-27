# LeadWise Email Tracker

Track when your cold outreach emails are opened, how many times, and on what device.

---

## How It Works

When you register a lead, you get a unique pixel URL. Paste the IMG tag at the bottom
of your email body. When the recipient opens the email and loads images, their client
fetches the pixel from your server — which logs the open with a timestamp, IP, and device.

---

## Deploy to Railway (Free — 5 Minutes)

Railway is the easiest way to get this live. Free tier is more than enough.

**Step 1 — Create a GitHub repo**
1. Go to github.com → New repository → name it `leadwise-email-tracker`
2. Upload all files from this folder (app.py, requirements.txt, Procfile)

**Step 2 — Deploy on Railway**
1. Go to railway.app → Sign in with GitHub
2. Click "New Project" → "Deploy from GitHub repo"
3. Select your `leadwise-email-tracker` repo
4. Railway auto-detects Python and deploys — takes about 60 seconds
5. Click "Generate Domain" to get your public URL

**Step 3 — You're live**
Your tracker is now running at something like:
`https://leadwise-email-tracker.up.railway.app`

Dashboard: `https://your-url.up.railway.app/dashboard`

---

## How to Use

### Register a Lead
1. Open your dashboard URL in the browser
2. Fill in the lead name, their email, and the email subject
3. Click "Generate Pixel" — you'll get:
   - A pixel URL
   - An IMG tag ready to paste

### Add the Pixel to Your Email
Paste the IMG tag at the very bottom of your email body, just before the sign-off:

```html
<img src="https://your-url.up.railway.app/t/abc12345.gif" width="1" height="1" style="display:none" />
```

**Important:** This only works if you send HTML emails. In Gmail:
- Compose → click the three-dot menu at bottom → "Open full screen compose"
- In the email body, paste the IMG tag at the bottom before sending

Or use a tool like Mixmax or Streak that lets you insert HTML.

### Read Your Dashboard
The dashboard shows:
- **Opened / Unseen** status for each email
- **Open count** — how many times they opened it (multiple = they went back)
- **First open** — when they first read it
- **Last open** — most recent open
- **Device** — Desktop, Mobile, or Tablet

---

## Important Limitations to Know

**Image blocking:** Some email clients (especially Outlook) block images by default.
If a recipient has image loading off, the pixel won't fire and you won't see the open.
Gmail and Apple Mail (mostly) load images automatically.

**Apple Mail Privacy Protection:** Since 2021, Apple Mail pre-fetches images on Apple's
servers before delivery. This means you may see an "open" even if the person hasn't
actually read the email. Take Apple device opens with a grain of salt — treat them as
a signal, not a guarantee.

**Multiple opens:** If you see 5+ opens in quick succession, that's usually an email
security scanner checking the link, not the person. A genuine re-open is typically
hours or days later.

---

## Running Locally (for Testing)

```bash
pip install flask gunicorn
python app.py
```

Then open: http://localhost:5000/dashboard
