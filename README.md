# homepage
content for my personal homepage

## Contact form

The contact form uses [FormSubmit](https://formsubmit.co/) to email
`zoe.adams+from-website@gmail.com`. No Gmail password, API key, or backend is needed.
The visitor's email becomes the Reply-To address. CAPTCHA is enabled by default,
and a hidden honeypot field provides additional spam filtering.
The hidden `_url` field identifies the production contact page because Azure's
`Referrer-Policy: same-origin` header suppresses the referrer on cross-origin
submissions. Keep this URL current if the site's domain changes.

After deploying, submit a test message from the site's Contact section and click
the activation link FormSubmit sends to that inbox (check spam if necessary).
Then submit another test message and confirm it arrives and can be replied to.
Do not assume the initial activation submission was delivered.

Visitors are redirected to FormSubmit for verification and confirmation. Test
from an HTTP-served site, not by opening `index.html` as a local file.
The recipient address is public in the HTML; FormSubmit's activation email
provides an opaque endpoint that can replace it if desired.
