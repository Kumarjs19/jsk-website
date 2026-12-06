// Cloudflare Pages Function: POST /api/contact
// Sends the enquiry to info@jskt.in and a copy to the sender, through Resend.
// Needs the RESEND_API_KEY environment variable in Cloudflare Pages settings.
const TO = 'info@jskt.in';
const FROM = 'JSK Technologies <info@jskt.in>';
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const clip = (s, n) => String(s ?? '').trim().slice(0, n);

export async function onRequestPost({ request, env }) {
  let d;
  try { d = await request.json(); } catch { return json({ success: false, error: 'bad request' }, 400); }
  if (d.website) return json({ success: true }); // honeypot filled: quietly ignore bots
  const f = { name: clip(d.name, 120), email: clip(d.email, 200), company: clip(d.company, 160), type: clip(d.type, 80), message: clip(d.message, 5000) };
  if (!f.name || !f.message || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(f.email)) return json({ success: false, error: 'missing fields' }, 400);

  const rows = `<p><b>Name:</b> ${esc(f.name)}<br><b>Email:</b> ${esc(f.email)}<br><b>Company:</b> ${esc(f.company)}<br><b>I am a:</b> ${esc(f.type)}</p><p style="white-space:pre-wrap">${esc(f.message)}</p>`;
  const send = (body) => fetch('https://api.resend.com/emails', {
    method: 'POST',
    headers: { Authorization: `Bearer ${env.RESEND_API_KEY}`, 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });

  const toUs = await send({ from: FROM, to: [TO], reply_to: f.email, subject: `Website enquiry from ${f.name}`, html: rows });
  if (!toUs.ok) return json({ success: false, error: 'send failed' }, 502);

  await send({
    from: FROM, to: [f.email], reply_to: TO,
    subject: 'We received your message - JSK Technologies',
    html: `<p>Dear ${esc(f.name)},</p><p>Thank you for contacting JSK Technologies. We have received your message and will reply within two working days.</p><p>A copy of what you sent:</p>${rows}<p>JSK Technologies<br>Precision diamond tooling and reconditioning, Bengaluru<br>info@jskt.in · jskt.in</p>`,
  });
  return json({ success: true });
}

const json = (o, status = 200) => new Response(JSON.stringify(o), { status, headers: { 'Content-Type': 'application/json' } });
