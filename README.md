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

## Photography

Production opens in Masonry Mix 01. Shuffle and numbered mix links are only
available on localhost and `zoeadams.dev`. The website code lives in Git; the
public WebP files and their ordered `gallery.json` live in Azure Blob Storage.

### Prepare and preview

1. Put one Google Photos **individual photo** share link or local image path
   per line in `photos.txt` in the repo root. Keep originals outside the repo.
   If a Google share preview isn't available, use a local copy instead.
2. Run `python3 tools/photos.py` with Pillow (WebP support) installed. This
   creates 900 px and 2400 px maximum-edge images, without EXIF metadata or
   upscaling. It reuses previously prepared photos and appends new ones.
3. In `photography/gallery/gallery.json`, review `title` and `alt` and move
   whole entries to reorder Editorial and Gallery. In Editorial, `chapter` starts
   a section and `pair: true` starts a two-photo spread. Set `masonryLead: true`
   on one entry to put it first in every Masonry mix. The script adds `rgb`
   automatically so Masonry can choose contrasting neighbors.
4. Serve the repo with `python3 -m http.server 8765 --bind 127.0.0.1` and open
   [the local gallery](http://127.0.0.1:8765/photography/). It uses local files
   by default, even after publishing. No Azure access or CORS rule is needed.
   In Masonry, use **Shuffle** to compare arrangements. Bookmark the URL
   (e.g. `#masonry-2`) to revisit a mix with the same collection and screen size.

Back up `photos.txt` and your edited `photography/gallery/gallery.json` outside
Git. The former contains private share links and the latter holds the curation.

### Connect Azure once

1. In the [Azure portal](https://portal.azure.com/), create a dedicated
   general-purpose v2 storage account for public images (Standard, LRS, Hot,
   standard endpoint). In **Settings > Configuration**, enable **Allow Blob
   anonymous access**.
2. Under **Data storage > Containers**, create `gallery` with access level
   **Blob** (anonymous read for blobs only, not container listing). Anyone with
   the URL can read these files, including the manifest. Don't put originals,
   access keys or `photos.txt` here.
3. On that container, use **Access control (IAM) > Add role assignment** to
   give your Azure user **Storage Blob Data Contributor**. It can take a few
   minutes to take effect.
4. On the storage account, open **Resource sharing (CORS) > Blob service**.
   Allow `https://zoeadams.net` and `https://zoeadams.dev` (no trailing slashes),
   allow `GET`, set max age to `3600`, and save.

To test the uploaded photos with local site changes before pushing, optionally
allow `http://127.0.0.1:8765` in Blob CORS and open the
[local Azure preview](http://127.0.0.1:8765/photography/?source=azure) after
publishing. `http://localhost:8765` is a different origin; only add it if you
use that address. Both hosted sites read the same published gallery.

### Publish

Sign in with the Azure CLI using the account with the container role. Replace
`ACCOUNT_NAME` with the storage account name, not a URL or key.

```sh
az login
python3 tools/photos.py --publish ACCOUNT_NAME
```

This overwrites the gallery WebPs and then the manifest. It checks public
manifest access and CORS before writing the public container URL to
`photography/source.json`. Include that file with the first site deployment
through `prod`. Subsequent photo updates only need preparation, review and
publication to the same account, not a website deployment.

Removing a link from `photos.txt` removes its entry on the next preparation.
Move the corresponding two unused WebPs out of `photography/gallery/` before
publishing. To revoke access, also delete those blobs in Azure; unlisting a
photo does not remove its public files.
