# OMANI VINES AI — Unified Starter Package

This package combines the initial daily worker starter with the complete OMANI VINES creative requirements.

## Included files
- `.github/workflows/daily-short.yml` — daily GitHub Actions workflow (09:30 Oman time) and manual run.
- `worker/daily_short.py` — basic daily video rendering and Supabase queue/storage worker.
- `requirements.txt` — Python dependencies.
- `spec/CREATIVE_REQUIREMENTS.md` — complete channel rules for voice, languages, music, trends, thumbnail, watermark, editing, rights, and approval.
- `config/channel-requirements.json` — machine-readable creative configuration.
- `SETUP.txt` — short setup checklist.

## Important: what this package currently does
The included worker is a **basic prototype**. It can make a simple 9:16 motion-graphic video using FFmpeg, create a thumbnail from the rendered video, use offline `espeak-ng` narration, and upload files to Supabase with an approval-pending queue entry.

## What is specified but NOT yet implemented in the worker
- Natural, human-like male AI voice in Urdu, English, and Arabic.
- Licensed music selection, music ducking, and licence evidence tracking.
- Reliable current trend research and sophisticated viral transitions.
- The complete OMANI VINES logo watermark asset and exact thumbnail design.
- Automatic approval notification and YouTube publishing after approval.

The detailed requirements are included so future implementation follows the correct channel identity. Do not treat the system as complete until these items are implemented and tested.

## Free-only and rights policy
- No paid APIs, subscriptions, or paid fallbacks.
- No scraping/reusing random social media clips.
- Use owner-provided, public-domain, or properly licensed media/music only.
- Do not use copyrighted trending songs without permission.
- No upload to YouTube without owner approval.
- Free-tier quotas and availability can limit daily runs.

## One-time setup
1. Upload the contents of this package (not the ZIP itself) to the existing GitHub repository `omani-vines-ai`.
2. In GitHub: Settings → Secrets and variables → Actions → New repository secret, add:
   - `SUPABASE_URL`
   - `SUPABASE_SERVICE_ROLE_KEY`
3. Never paste secrets into source files, public commits, screenshots, or chat.
4. Open Actions → `OMANI VINES Daily Short` → Run workflow.
5. Check the run log, GitHub artifact, and private Supabase bucket `ov-ai-media`.

YouTube publishing is intentionally not included in this prototype. It must be implemented and tested separately with approval gating.
