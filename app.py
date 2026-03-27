from flask import Flask, request, send_file, render_template_string, jsonify
import sqlite3
import io
import datetime
import uuid
import os
 
app = Flask(__name__)
DB_PATH = os.environ.get('DB_PATH', 'tracker.db')
 
# 1x1 transparent GIF
PIXEL_GIF = (
    b'\x47\x49\x46\x38\x39\x61\x01\x00\x01\x00\x80\x00\x00\xff\xff\xff'
    b'\x00\x00\x00\x21\xf9\x04\x00\x00\x00\x00\x00\x2c\x00\x00\x00\x00'
    b'\x01\x00\x01\x00\x00\x02\x02\x44\x01\x00\x3b'
)
 
# ── DB ──────────────────────────────────────────────────────────────────────
 
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn
 
def init_db():
    conn = get_db()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS emails (
            id          TEXT PRIMARY KEY,
            lead_name   TEXT,
            lead_email  TEXT,
            subject     TEXT,
            created_at  TEXT
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS opens (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            email_id    TEXT,
            opened_at   TEXT,
            ip          TEXT,
            user_agent  TEXT
        )
    ''')
    conn.commit()
    conn.close()
 
# Init DB on startup — runs whether launched via gunicorn or directly
init_db()
 
# ── PIXEL ENDPOINT ───────────────────────────────────────────────────────────
 
@app.route('/t/<uid>.gif')
def pixel(uid):
    ip = request.headers.get('X-Forwarded-For', request.remote_addr)
    ua = request.headers.get('User-Agent', '')
    opened_at = datetime.datetime.utcnow().isoformat()
 
    conn = get_db()
    row = conn.execute('SELECT id FROM emails WHERE id = ?', (uid,)).fetchone()
    if row:
        conn.execute(
            'INSERT INTO opens (email_id, opened_at, ip, user_agent) VALUES (?, ?, ?, ?)',
            (uid, opened_at, ip, ua)
        )
        conn.commit()
    conn.close()
 
    response = send_file(
        io.BytesIO(PIXEL_GIF),
        mimetype='image/gif'
    )
    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    return response
 
# ── REGISTER ENDPOINT ────────────────────────────────────────────────────────
 
@app.route('/register', methods=['POST'])
def register():
    data = request.form
    uid = str(uuid.uuid4())[:8]
    lead_name  = data.get('lead_name', 'Unknown')
    lead_email = data.get('lead_email', '')
    subject    = data.get('subject', '')
    created_at = datetime.datetime.utcnow().isoformat()
 
    conn = get_db()
    conn.execute(
        'INSERT INTO emails (id, lead_name, lead_email, subject, created_at) VALUES (?, ?, ?, ?, ?)',
        (uid, lead_name, lead_email, subject, created_at)
    )
    conn.commit()
    conn.close()
 
    base_url  = request.host_url.rstrip('/')
    pixel_url = f'{base_url}/t/{uid}.gif'
    img_tag   = f'<img src="{pixel_url}" width="1" height="1" style="display:none" />'
 
    return jsonify({'id': uid, 'pixel_url': pixel_url, 'img_tag': img_tag})
 
# ── DASHBOARD ────────────────────────────────────────────────────────────────
 
@app.route('/')
@app.route('/dashboard')
def dashboard():
    conn = get_db()
    emails = conn.execute('SELECT * FROM emails ORDER BY created_at DESC').fetchall()
 
    rows = []
    for e in emails:
        opens = conn.execute(
            'SELECT * FROM opens WHERE email_id = ? ORDER BY opened_at ASC',
            (e['id'],)
        ).fetchall()
        rows.append({
            'id':         e['id'],
            'lead_name':  e['lead_name'],
            'lead_email': e['lead_email'],
            'subject':    e['subject'],
            'created_at': e['created_at'][:16].replace('T', ' '),
            'open_count': len(opens),
            'first_open': opens[0]['opened_at'][:16].replace('T', ' ') if opens else None,
            'last_open':  opens[-1]['opened_at'][:16].replace('T', ' ') if opens else None,
            'devices':    list({_ua_device(o['user_agent']) for o in opens})
        })
    conn.close()
    return render_template_string(DASHBOARD_HTML, rows=rows)
 
def _ua_device(ua):
    ua = ua.lower()
    if 'iphone' in ua or 'android' in ua:
        return 'Mobile'
    if 'ipad' in ua:
        return 'Tablet'
    return 'Desktop'
 
# ── DASHBOARD HTML ────────────────────────────────────────────────────────────
 
DASHBOARD_HTML = '''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>LeadWise Email Tracker</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body { font-family: Arial, sans-serif; background: #f4f6f9; padding: 40px; color: #222; font-size: 14px; }
    h1 { font-size: 22px; color: #1a1a2e; margin-bottom: 4px; }
    .subtitle { font-size: 13px; color: #888; margin-bottom: 32px; }
 
    /* FORM CARD */
    .card { background: #fff; border-radius: 10px; padding: 24px; margin-bottom: 28px;
            box-shadow: 0 1px 4px rgba(0,0,0,0.08); }
    .card h2 { font-size: 15px; color: #1a1a2e; margin-bottom: 16px; }
    .form-row { display: flex; gap: 10px; flex-wrap: wrap; align-items: center; }
    input[type=text] { border: 1px solid #ddd; border-radius: 6px; padding: 9px 13px;
                       font-size: 13px; flex: 1; min-width: 150px; outline: none; }
    input[type=text]:focus { border-color: #1a1a2e; }
    button { background: #1a1a2e; color: #fff; border: none; border-radius: 6px;
             padding: 9px 22px; font-size: 13px; cursor: pointer; white-space: nowrap; }
    button:hover { background: #2e2e50; }
 
    /* PIXEL RESULT */
    .pixel-box { display: none; margin-top: 16px; background: #f4f6f9; border-radius: 8px;
                 padding: 14px 16px; font-size: 12px; line-height: 1.8; }
    .pixel-box strong { color: #1a1a2e; }
    .pixel-box code { font-family: monospace; background: #e8eaed; padding: 2px 6px;
                      border-radius: 4px; word-break: break-all; }
    .copy-btn { background: #fff; border: 1px solid #ccc; color: #333; padding: 4px 12px;
                border-radius: 4px; font-size: 12px; cursor: pointer; margin-left: 8px; }
    .copy-btn:hover { background: #f0f0f0; }
 
    /* TABLE */
    table { width: 100%; border-collapse: collapse; background: #fff;
            border-radius: 10px; overflow: hidden; box-shadow: 0 1px 4px rgba(0,0,0,0.08); }
    thead tr { background: #1a1a2e; color: #fff; font-size: 12px;
               letter-spacing: 0.05em; text-transform: uppercase; }
    th, td { padding: 12px 16px; text-align: left; border-bottom: 1px solid #eee; }
    tbody tr:hover { background: #fafafa; }
    tbody tr:last-child td { border-bottom: none; }
 
    .badge-opened { background: #e6f4ea; color: #1e7e34; padding: 3px 11px;
                    border-radius: 12px; font-size: 12px; font-weight: bold; }
    .badge-unseen { background: #f1f3f4; color: #999; padding: 3px 11px;
                    border-radius: 12px; font-size: 12px; }
    .count { font-weight: bold; color: #1a1a2e; }
    .muted { color: #aaa; }
    .device-tag { background: #e8eaed; color: #555; padding: 2px 8px; border-radius: 10px;
                  font-size: 11px; margin-right: 4px; }
 
    .refresh { float: right; font-size: 12px; color: #888; margin-top: -28px; margin-bottom: 12px; }
    .refresh a { color: #1a73e8; text-decoration: none; }
  </style>
</head>
<body>
 
  <h1>LeadWise Email Tracker</h1>
  <p class="subtitle">See when your outreach emails are opened — and how many times.</p>
 
  <div class="card">
    <h2>Register a New Tracked Email</h2>
    <form id="regForm">
      <div class="form-row">
        <input type="text" name="lead_name"  placeholder="Lead name (e.g. Rob Coleman)" required />
        <input type="text" name="lead_email" placeholder="Lead email" />
        <input type="text" name="subject"    placeholder="Email subject" />
        <button type="submit">Generate Pixel</button>
      </div>
    </form>
    <div class="pixel-box" id="pixelResult">
      <strong>Pixel URL:</strong> <code id="pixelUrl"></code>
      <button class="copy-btn" onclick="copyText('pixelUrl')">Copy</button><br>
      <strong>IMG tag to paste in email:</strong><br>
      <code id="imgTag"></code>
      <button class="copy-btn" onclick="copyText('imgTag')">Copy</button>
    </div>
  </div>
 
  <p class="refresh"><a href="/dashboard">Refresh</a></p>
 
  <table>
    <thead>
      <tr>
        <th>Lead</th>
        <th>Email</th>
        <th>Subject</th>
        <th>Registered</th>
        <th>Status</th>
        <th>Opens</th>
        <th>First Open</th>
        <th>Last Open</th>
        <th>Device</th>
      </tr>
    </thead>
    <tbody>
      {% for r in rows %}
      <tr>
        <td><strong>{{ r.lead_name }}</strong></td>
        <td>{{ r.lead_email or '<span class="muted">—</span>' }}</td>
        <td>{{ r.subject or '<span class="muted">—</span>' }}</td>
        <td>{{ r.created_at }}</td>
        <td>
          {% if r.open_count > 0 %}
            <span class="badge-opened">Opened</span>
          {% else %}
            <span class="badge-unseen">Unseen</span>
          {% endif %}
        </td>
        <td class="count">{{ r.open_count }}</td>
        <td>{{ r.first_open or '<span class="muted">—</span>' }}</td>
        <td>{{ r.last_open or '<span class="muted">—</span>' }}</td>
        <td>
          {% for d in r.devices %}
            <span class="device-tag">{{ d }}</span>
          {% endfor %}
        </td>
      </tr>
      {% endfor %}
      {% if not rows %}
      <tr>
        <td colspan="9" style="text-align:center;color:#bbb;padding:40px;">
          No emails tracked yet. Register one above.
        </td>
      </tr>
      {% endif %}
    </tbody>
  </table>
 
  <script>
    document.getElementById('regForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const data = new FormData(e.target);
      const res  = await fetch('/register', { method: 'POST', body: data });
      const json = await res.json();
      document.getElementById('pixelUrl').textContent = json.pixel_url;
      document.getElementById('imgTag').textContent   = json.img_tag;
      document.getElementById('pixelResult').style.display = 'block';
      // refresh table after 1s
      setTimeout(() => location.reload(), 1000);
    });
 
    function copyText(id) {
      const text = document.getElementById(id).textContent;
      navigator.clipboard.writeText(text).then(() => alert('Copied!'));
    }
  </script>
 
</body>
</html>'''
 
# ── ENTRY POINT ──────────────────────────────────────────────────────────────
 
if __name__ == '__main__':
    init_db()
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
