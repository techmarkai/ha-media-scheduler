"""Built-in internet radio stations (Jordan + worldwide 24/7 lounge).

Streams and logos are the stations' own public URLs; logos are linked, not
bundled. Stream URLs go to the player, never to the browser.
"""
JORDAN = "Jordan"
LOUNGE = "Lounge 24/7"
JRTV_LOGO = "https://www.jrtv.gov.jo/favicon.png"

# (id, name, Arabic name, group, stream, logo)
_S = [
    ("jo_radio", "Jordan Radio", "الإذاعة الأردنية", JORDAN, "https://jrtv-live.ercdn.net/jrradio/jordanradiovideo.m3u8", "https://static.jrtv.gov.jo/resize-width/380/content/7/Mv/3/Thumbnail.png"),
    ("jo_amman_fm", "Amman FM", "إذاعة عمّان", JORDAN, "https://jrtv-live.ercdn.net/jrradio/ammanradiovideo.m3u8", JRTV_LOGO),
    ("jo_radio_english", "Radio Jordan (English)", "راديو الأردن", JORDAN, "https://jrtv-live.ercdn.net/jrradio/englishradiovideo.m3u8", JRTV_LOGO),
    ("jo_quran", "Holy Quran Radio", "إذاعة القرآن الكريم", JORDAN, "https://jrtv-live.ercdn.net/jrradio/quranradio.m3u8", "https://static.jrtv.gov.jo/resize-width/380/content/7/Mv/3/Thumbnail.png"),
    ("jo_mazaj", "Mazaj FM", "مزاج إف إم", JORDAN, "https://mazajfm.ice.infomaniak.ch/mazajfm-192.mp3", "https://cdn.onlineradiobox.com/img/l/6/43386.v10.png"),
    ("jo_hayat", "Hayat FM", "حياة إف إم", JORDAN, "https://dc1.serverse.com/proxy/kjxwtpdt/stream", "https://hayat.fm/apple-touch-icon.png"),
    ("jo_husna", "Husna FM", "حسنى إف إم", JORDAN, "https://s10.voscast.com:10441/stream", "https://www.husna.fm/themes/custom/husna/logo.svg"),
    ("jo_hala", "Radio Hala", "راديو هلا", JORDAN, "https://hala-alrayamedia.radioca.st/;", "https://cdn-profiles.tunein.com/s183411/images/logog.jpg"),
    ("jo_rotana", "Rotana Radio Jordan", "روتانا راديو", JORDAN, "http://45.63.116.205:8000/stream", "https://graph.facebook.com/RotanaRadioJo/picture?width=256&height=256"),
    ("jo_fann", "Radio Fann FM", "راديو فن", JORDAN, "http://45.63.116.205:8000/stream2", "https://graph.facebook.com/RadioFann/picture?width=256&height=256"),
    ("jo_yaqeen", "Yaqeen FM", "يقين إف إم", JORDAN, "http://45.63.116.205:8000/stream4", "https://cdn-profiles.tunein.com/s199080/images/logog.png"),
    ("jo_mood", "Mood FM", "مود إف إم", JORDAN, "https://securestreams2.autopo.st:1241/live", "https://www.mood.fm/favicon-32x32.png"),
    ("jo_watar", "Watar FM", "وتر إف إم", JORDAN, "https://securestreams2.autopo.st:1243/live", "https://is1-ssl.mzstatic.com/image/thumb/Purple211/v4/ec/74/d7/ec74d75d-a75c-4030-cd3d-0ded42396288/AppIcon-0-0-1x_U007epad-0-1-85-220.png/256x256bb.jpg"),
    ("jo_nai", "Nai FM", "ناي إف إم", JORDAN, "https://naifm.radioca.st/;", "https://graph.facebook.com/radionaifm/picture?width=256&height=256"),
    ("jo_bliss", "Bliss FM", "بليس إف إم", JORDAN, "https://bliss1-alrayamedia.radioca.st/;", "https://is1-ssl.mzstatic.com/image/thumb/Purple211/v4/e7/02/b6/e702b643-a4e5-e225-5117-47d0343fbf4c/AppIcon-0-0-1x_U007emarketing-0-10-0-0-85-220.png/256x256bb.jpg"),
    ("jo_jeish", "Jeish FM", "إذاعة الجيش", JORDAN, "https://jeishfm-alrayamedia.radioca.st/;", "https://graph.facebook.com/JeishFM/picture?width=256&height=256"),
    ("jo_noon", "Noon FM", "نون إف إم", JORDAN, "https://radionoon.radioca.st/;", "https://is1-ssl.mzstatic.com/image/thumb/Purple221/v4/b7/c2/e4/b7c2e43c-1a09-c998-898d-f446b6d0ff24/AppIcon-0-0-1x_U007emarketing-0-11-0-85-220.png/256x256bb.png"),
    ("jo_play", "Play 99.5", "بلاي 99.5", JORDAN, "https://play995.radioca.st/stream", "https://graph.facebook.com/play995/picture?width=256&height=256"),
    ("jo_dahab", "Radio Dahab", "راديو ذهب", JORDAN, "https://dahab.ice.infomaniak.ch/dahab-192.mp3", ""),
    ("jo_ain", "Ain FM", "عين إف إم", JORDAN, "https://radio.ainfm.site/ainfm", "https://ainfm.com/apple-touch-icon.png"),
    ("jo_balad", "Radio Al-Balad", "راديو البلد", JORDAN, "http://s3.voscast.com:8964/stream", "https://qaribmedia.com/wp-content/uploads/2025/12/Radio-Albalad-1.png"),
    ("jo_fusha", "Fusha FM", "إذاعة مجمع اللغة العربية", JORDAN, "https://eu9.fastcast4u.com/proxy/arabicla?mp=/1", "https://graph.facebook.com/arabicjofm/picture?width=256&height=256"),
    ("jo_yufm", "Yarmouk FM", "إذاعة اليرموك", JORDAN, "https://yufm.yu.edu.jo/broadwave.mp3", "https://www.yu.edu.jo/images/favicon.ico"),
    ("lo_groove_salad", "SomaFM Groove Salad", "", LOUNGE, "https://ice4.somafm.com/groovesalad-128-mp3", "https://somafm.com/img3/groovesalad-400.jpg"),
    ("lo_secret_agent", "SomaFM Secret Agent", "", LOUNGE, "https://ice4.somafm.com/secretagent-128-mp3", "https://somafm.com/img3/secretagent-400.jpg"),
    ("lo_lush", "SomaFM Lush", "", LOUNGE, "https://ice4.somafm.com/lush-128-mp3", "https://somafm.com/img3/lush-400.jpg"),
    ("lo_jazz_radio_lounge", "Jazz Radio Lounge", "", LOUNGE, "https://jazzlounge.ice.infomaniak.ch/jazzlounge-high.mp3", "https://www.jazzradio.fr/apple-touch-icon-120x120.png"),
    ("lo_klassik_lounge", "Klassik Radio Lounge", "", LOUNGE, "http://stream.klassikradio.de/lounge/mp3-128/www.klassikradio.de/", "https://cdn-radiotime-logos.tunein.com/s25028q.png"),
]

STATIONS = [dict(zip(("id", "name", "name_ar", "group", "url", "logo"), s)) for s in _S]
BY_ID = {s["id"]: s for s in STATIONS}


def label(s: dict) -> str:
    return f"{s['name']} · {s['name_ar']}" if s["name_ar"] else s["name"]
