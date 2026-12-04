# Criticalspeed.com — CoachCal website

A redesign of [criticalspeed.com](https://criticalspeed.com) for CoachCal (Calvin Zaryski): professional endurance coaching for triathlon, Ironman, running, cycling, swimming and HYROX.

It is a static site: plain HTML, CSS and JS with no framework, so it runs on any host (GitHub Pages, Vercel, Netlify or the current web host).

## What's inside
- **Home**: hero, discipline ticker, featured programs (Learn to Cycle, Ultra Running, HYROX), animated record stats, Meet CoachCal, What We Coach, Bronze/Silver/Gold pricing, Why Criticalspeed, an athletes rail, camps, latest blog posts and a CTA
- **All original pages** (42), with the same text, prices and schedules, rebuilt in the new design: About Cal, Team, Programs, Health, Camps, Resources and Policies
- **New overview pages**: `/programs/` (compare every program) and `/camps/`
- **Blog**: all 28 original posts at `/blog/`
- **Program application form** at `/program-application/` (same questions as the original)
- **Brand kit** at `/brand-kit/` and in [BRAND.md](BRAND.md)

## Editing content
Page text lives in `content/pages.json` and `content/posts.json`, exported from the original WordPress site. The home page, programs and camps overviews, and navigation are in `build.py`.

After changing anything, rebuild:

```
python build.py
```

The build needs only Python 3 with no extra packages. It regenerates every `index.html`.

## Preview locally
```
python -m http.server 8080
```
Then open http://localhost:8080

## Before going live
- **Application form**: right now Submit opens the visitor's email app with the answers addressed to coachcal@criticalspeed.com. To receive submissions directly instead, connect a form service such as Formspree or Netlify Forms.
- A few PDFs (for example *Training Principles for Ultra-endurance Athletes*) still link to their old URLs on criticalspeed.com.
