#!/usr/bin/env python3
"""OMANI VINES daily Short builder (free tools only; approval required)."""
import os, json, random, re, subprocess, urllib.parse, urllib.request, html
from datetime import datetime, timezone

SUPABASE_URL = os.environ['SUPABASE_URL'].rstrip('/')
SUPABASE_KEY = os.environ['SUPABASE_SERVICE_ROLE_KEY']
BUCKET = 'ov-ai-media'
OUT = '/tmp/omani-vines'
W, H, DURATION = 1080, 1920, 18
os.makedirs(OUT, exist_ok=True)
UA = 'OMANI-VINES-DailyShort/1.1 (rights-checked free workflow)'

TOPICS = [
    ('Oman ki khoobsurat wadiyan', 'Oman ki qudrati khoobsurti aur pur-sukoon wadiyon ka ek khoobsurat manzar.'),
    ('Discover Oman', 'Discover the natural beauty, mountains and peaceful landscapes of Oman.'),
    ('Oman ke dilkash pahaar', 'Oman ke paharon aur qudrati manazir ka khoobsurat nazara.'),
    ('Explore Muscat', 'Muscat ke rang, khoobsurti aur yaadgar manazir — Oman.'),
    ('Oman ka sukoon', 'A short glimpse of the beautiful landscapes and calm atmosphere of Oman.'),
]


def run(args):
    subprocess.run(args, check=True)


def get_json(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=45) as r:
        return json.loads(r.read().decode('utf-8'))


def clean_meta(value):
    return html.unescape(re.sub('<[^>]+>', '', value or '')).strip()


def commons_file(search_term, allowed_exts):
    params = urllib.parse.urlencode({
        'action': 'query', 'format': 'json', 'generator': 'search',
        'gsrsearch': search_term, 'gsrnamespace': 6, 'gsrlimit': 25,
        'prop': 'imageinfo', 'iiprop': 'url|extmetadata', 'iiurlwidth': 1600
    })
    data = get_json('https://commons.wikimedia.org/w/api.php?' + params)
    pages = list(data.get('query', {}).get('pages', {}).values())
    random.shuffle(pages)
    for page in pages:
        info = (page.get('imageinfo') or [{}])[0]
        meta = info.get('extmetadata') or {}
        lic = clean_meta((meta.get('LicenseShortName') or {}).get('value')).lower()
        # Restrict to public-domain / CC0 only; no unclear or attribution-only licences.
        if 'public domain' not in lic and 'cc0' not in lic:
            continue
        url = info.get('thumburl') or info.get('url')
        if not url:
            continue
        ext = os.path.splitext(urllib.parse.urlparse(url).path)[1].lower()
        if ext not in allowed_exts:
            continue
        local = os.path.join(OUT, 'source' + ext)
        req = urllib.request.Request(url, headers={'User-Agent': UA})
        with urllib.request.urlopen(req, timeout=90) as r, open(local, 'wb') as f:
            f.write(r.read())
        return local, page.get('title', 'Wikimedia Commons'), info.get('descriptionurl', ''), lic
    return None


def supa(method, path, body=None, prefer=None):
    headers = {'apikey': SUPABASE_KEY, 'Authorization': 'Bearer ' + SUPABASE_KEY,
               'Content-Type': 'application/json'}
    if prefer:
        headers['Prefer'] = prefer
    raw = None if body is None else json.dumps(body).encode('utf-8')
    req = urllib.request.Request(SUPABASE_URL + '/rest/v1/' + path, data=raw,
                                 headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=60) as r:
        result = r.read()
        return json.loads(result.decode('utf-8')) if result else None


def storage_upload(local_path, remote_path, mime):
    url = SUPABASE_URL + '/storage/v1/object/' + BUCKET + '/' + remote_path
    with open(local_path, 'rb') as f:
        data = f.read()
    req = urllib.request.Request(url, data=data, method='POST', headers={
        'apikey': SUPABASE_KEY, 'Authorization': 'Bearer ' + SUPABASE_KEY,
        'Content-Type': mime, 'x-upsert': 'true'
    })
    with urllib.request.urlopen(req, timeout=180) as r:
        r.read()


def ffmpeg_music():
    """Use a verified PD/CC0 Commons instrumental when found; otherwise make an original tone bed."""
    music = commons_file('instrumental music filetype:audio', {'.ogg', '.mp3', '.wav', '.flac'})
    out = os.path.join(OUT, 'music.m4a')
    if music:
        src, title, url, licence = music
        run(['ffmpeg', '-y', '-i', src, '-t', str(DURATION), '-af',
             'volume=0.18,afade=t=in:st=0:d=1,afade=t=out:st=15:d=3',
             '-c:a', 'aac', '-b:a', '128k', out])
        return out, f'Public-domain/CC0 instrumental: {title} ({url}); licence: {licence}'
    # Fallback is original generated instrumental audio, not a commercial song.
    run(['ffmpeg', '-y', '-f', 'lavfi', '-i',
         f'sine=frequency=220:duration={DURATION}:sample_rate=44100',
         '-filter_complex',
         '[0:a]volume=0.07,tremolo=f=2.8:d=0.25,aecho=0.8:0.6:90:0.2,afade=t=in:st=0:d=1,afade=t=out:st=15:d=3[a]',
         '-map', '[a]', '-ac', '2', '-c:a', 'aac', '-b:a', '128k', out])
    return out, 'Original instrumental tone bed generated locally; no third-party song used.'


def main():
    # Respect the database master switch and free/approval-only settings.
    settings = supa('GET', 'channel_settings?select=enabled,free_mode,allow_auto_publish,publish_mode&limit=1')
    if not settings:
        raise RuntimeError('channel_settings mein settings row nahi mili.')
    cfg = settings[0]
    if not cfg.get('enabled'):
        print('Worker paused: channel_settings.enabled abhi false hai. Koi video create nahi hui.')
        return
    if not cfg.get('free_mode') or cfg.get('allow_auto_publish') or cfg.get('publish_mode') != 'approval_required':
        raise RuntimeError('Safety stop: free mode aur approval_required settings expected hain.')

    topic, script = random.choice(TOPICS)
    image = commons_file('Oman mountains wadi landscape', {'.jpg', '.jpeg', '.png', '.webp'})
    if not image:
        image = commons_file('Oman coast landscape', {'.jpg', '.jpeg', '.png', '.webp'})
    if not image:
        raise RuntimeError('Verified Public Domain/CC0 Oman image nahi mili; rights-safe mode ne job rok di.')
    image_path, source_title, source_url, image_licence = image

    video_path = os.path.join(OUT, 'short.mp4')
    thumb_path = os.path.join(OUT, 'thumbnail.jpg')
    logo_path = os.path.join(os.path.dirname(__file__), '..', 'assets', 'omani-vines-logo.png')
    if not os.path.exists(logo_path):
        logo_path = os.path.join('assets', 'omani-vines-logo.png')
    if not os.path.exists(logo_path):
        raise RuntimeError('assets/omani-vines-logo.png missing. Add the channel logo asset.')
    safe = topic.replace("'", "\\\\'").replace(':', '\\\\:')
    # Compose a silent Short so the owner can choose a licensed sound in YouTube Shorts.
    vf = (
        'scale=1200:2134:force_original_aspect_ratio=increase,crop=1080:1920,'
        "zoompan=z='min(zoom+0.0007,1.08)':d=540:s=1080x1920:fps=30,"
        'drawbox=x=0:y=0:w=iw:h=350:color=0x071426@0.78:t=fill,'
        f"drawtext=text='{safe}':fontcolor=yellow:fontsize=66:x=(w-text_w)/2:y=115:borderw=3:bordercolor=black"
    )
    run(['ffmpeg', '-y', '-loop', '1', '-i', image_path, '-i', logo_path,
         '-filter_complex',
         f"[0:v]{vf}[base];[1:v]scale=430:-1,format=rgba,colorchannelmixer=aa=0.30[logo];"
         "[base][logo]overlay=(W-w)/2:H-h-90:format=auto[v]",
         '-map', '[v]', '-t', str(DURATION), '-r', '30', '-c:v', 'libx264',
         '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-an', video_path])
    # Thumbnail is a frame from the rendered video, not an unrelated stock image.
    run(['ffmpeg', '-y', '-ss', '00:00:03', '-i', video_path,
         '-frames:v', '1', '-q:v', '2', thumb_path])

    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    base = 'daily/' + stamp
    storage_upload(video_path, base + '/short.mp4', 'video/mp4')
    storage_upload(thumb_path, base + '/thumbnail.jpg', 'image/jpeg')

    title = topic + ' | Oman 🇴🇲 #Shorts'
    hashtags = ['#Oman', '#OmanVlogs', '#OmaniVines', '#Muscat', '#Shorts']
    description = (script + '\\n\\n' +
                   'Visual source: ' + source_title + ' — ' + source_url + '\\n' +
                   'Image licence: ' + image_licence + '\\n\\n' +
                   'Follow OMANI VINES for more Oman views.\\n\\n' + ' '.join(hashtags) +
                   '\\n\\nSound: Add your chosen track using YouTube Shorts “Add sound”.')
    row = {
        'topic': topic,
        'source_type': 'ai_generated',
        'script': script,
        'status': 'awaiting_approval',
        'title': title,
        'description': description,
        'hashtags': hashtags,
        'content_language': 'ur',
        'source_url': source_url,
        'rights_basis': 'public_domain',
        'source_verified': True,
        'trend_source': 'evergreen_topic_rotation',
        'reuse_rights_status': 'public_domain_verified',
        'transformation_plan': 'Vertical 9:16 motion crop, branded title overlay and 30% full channel logo watermark; silent export so owner can select a track using YouTube Shorts Add sound.'
    }
    inserted = supa('POST', 'content_queue?select=id', row, 'return=representation')
    if not inserted:
        raise RuntimeError('content_queue insert ne content ID return nahi ki.')
    content_id = inserted[0]['id']
    assets = [
        {'content_id': content_id, 'asset_type': 'final_video', 'storage_path': base + '/short.mp4',
         'metadata': {'format': 'mp4', 'width': W, 'height': H, 'duration_seconds': DURATION}},
        {'content_id': content_id, 'asset_type': 'thumbnail', 'storage_path': base + '/thumbnail.jpg',
         'metadata': {'format': 'jpg', 'width': W, 'height': H}}
    ]
    supa('POST', 'media_assets', assets, 'return=minimal')
    print('Created and queued for manual approval:', content_id)
    print('No YouTube upload was attempted.')


if __name__ == '__main__':
    main()
