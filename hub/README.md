# Skillr LENS simulations hub

Static site: a landing page plus a filterable gallery of LENS simulations. No build step and no backend.

```
index.html                 landing page + gallery (edit MODULES and CONFIG at the bottom)
modules/*.html             one self-contained file per simulation
assets/thumbs/*.jpg        gallery thumbnails (900px wide)
.nojekyll                  tells GitHub Pages to serve files as they are
```

## Deploy to GitHub Pages (branch deploy, no Actions needed)
1. Create a repo under the Skillr GitHub account (for example `lens-simulations`). Free GitHub Pages needs a public repo unless the account is on a paid plan.
2. From this folder:
   ```
   git init
   git add .
   git commit -m "LENS simulations hub"
   git branch -M main
   git remote add origin https://github.com/<account>/lens-simulations.git
   git push -u origin main
   ```
3. Repo -> Settings -> Pages -> Source: "Deploy from a branch", branch `main`, folder `/ (root)` -> Save.
4. Site goes live at `https://<account>.github.io/lens-simulations/` within a minute or two.

## Custom domain (company domain)
1. Choose a subdomain, for example `lens.<yourdomain>`.
2. At the DNS provider add a CNAME record: `lens` -> `<account>.github.io`.
3. Repo -> Settings -> Pages -> Custom domain: enter `lens.<yourdomain>` -> Save, then tick "Enforce HTTPS" once it is available.
   (GitHub creates a `CNAME` file in the repo; pull it before your next push.)

## Add a new simulation
1. Drop the HTML file into `modules/`.
2. Add a thumbnail to `assets/thumbs/` (any screenshot of the interactive part, about 900px wide).
3. Add one entry to the `MODULES` array in `index.html`. New domains appear as filter chips automatically.
4. In the new module's header add the back link (copy it from an existing module) so visitors can return to the hub.

## Contact button
Set `CONFIG.contactUrl` in `index.html` (for example `mailto:...` or a booking link). While it is empty, the buttons stay as "Try a simulation" and the footer has no contact button.

## Analytics (later)
Paste the snippet (for example Cloudflare Web Analytics) at the marked comment in `<head>` of `index.html` and of each module.

## Notes
- Pages carry `noindex`, so search engines are asked not to list them. That is not access control: anyone with the link can open it, and a public repo is readable by anyone.
- Module progress is stored in the visitor's own browser only.
- Videos: the insurance module plays a YouTube video; the other three show "Walkthrough video coming soon" until a video is set (see `loadVideo` and the `DEFAULT_VIDEO`/`lens_*_video` keys in each module).
