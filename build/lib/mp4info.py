# -*- coding: utf-8 -*-
"""ما يلزم فيديو التوثيق من ملفّ MP4، بقراءة صناديقه (ISO BMFF) بلا ffprobe [MEDIA-01].

    info(data) ⇒ {"faststart": bool, "duration": ثوانٍ, "tracks": [{"handler", "codec", "width", "height"}]}

ثلاثةُ أعطابٍ لا يراها اسمُ الملفّ ولا بصمتُه: ترميزٌ غيرُ H.264 داخل `.mp4` (HEVC أو AV1) لا يشغّله
كلُّ متصفّح، وأبعادٌ أو مدّةٌ في القفل غيرُ ما في الملفّ (المشغّلُ يقفز والمدّةُ المكتوبةُ كذب)، و`moov`
بعد `mdat` فلا يبدأ التشغيلُ قبل أن يصل الملفُّ كلُّه. وكلُّها في رؤوس الصناديق، فلا حاجةَ إلى أداةٍ خارجيّة.
ويُرجع `None` لما ليس MP4 يُقرأ: صندوقٌ مبتور، أو بلا `moov`، أو بلا `mvhd`.
"""
import struct


def _boxes(data, start, end):
    """(النوع، بدايةُ الحمولة، نهايةُ الصندوق) لكلّ صندوقٍ بين start وend؛ ويرمي ValueError إن انكسر."""
    i = start
    while i < end:
        if end - i < 8:
            raise ValueError("صندوقٌ مبتور")
        size, kind = struct.unpack(">I4s", data[i:i + 8])
        head = 8
        if size == 1:
            if end - i < 16:
                raise ValueError("صندوقٌ مبتور")
            size = struct.unpack(">Q", data[i + 8:i + 16])[0]
            head = 16
        elif size == 0:
            size = end - i
        if size < head or i + size > end:
            raise ValueError("حجمُ صندوقٍ خارجَ الملفّ")
        yield kind.decode("latin-1"), i + head, i + size
        i += size


def _child(data, start, end, kind):
    for k, s, e in _boxes(data, start, end):
        if k == kind:
            return s, e
    return None


def _track(data, s, e):
    t = {"handler": None, "codec": None, "width": None, "height": None}
    tk = _child(data, s, e, "tkhd")
    if tk:
        ver = data[tk[0]]
        off = tk[0] + (88 if ver == 1 else 76)   # العرضُ والارتفاعُ في آخر tkhd، بصيغة 16.16
        if off + 8 <= tk[1]:
            w, h = struct.unpack(">II", data[off:off + 8])
            t["width"], t["height"] = w >> 16, h >> 16
    md = _child(data, s, e, "mdia")
    if md:
        hd = _child(data, md[0], md[1], "hdlr")
        if hd and hd[0] + 12 <= hd[1]:
            t["handler"] = data[hd[0] + 8:hd[0] + 12].decode("latin-1")
        mi = _child(data, md[0], md[1], "minf")
        st = _child(data, mi[0], mi[1], "stbl") if mi else None
        sd = _child(data, st[0], st[1], "stsd") if st else None
        if sd and sd[0] + 16 <= sd[1]:
            t["codec"] = data[sd[0] + 12:sd[0] + 16].decode("latin-1")   # أوّلُ مدخل: الحجم ثمّ النوع
    return t


def info(data):
    try:
        top = list(_boxes(data, 0, len(data)))
        kinds = [k for k, _, _ in top]
        if "moov" not in kinds:
            return None
        moov = top[kinds.index("moov")]
        mv = _child(data, moov[1], moov[2], "mvhd")
        if not mv:
            return None
        if data[mv[0]] == 1:
            scale, dur = struct.unpack(">IQ", data[mv[0] + 20:mv[0] + 32])
        else:
            scale, dur = struct.unpack(">II", data[mv[0] + 12:mv[0] + 20])
        tracks = [_track(data, s, e) for k, s, e in _boxes(data, moov[1], moov[2]) if k == "trak"]
    except (ValueError, struct.error, IndexError):
        return None
    if not scale:
        return None
    return {"faststart": "mdat" not in kinds or kinds.index("moov") < kinds.index("mdat"),
            "duration": dur / scale, "tracks": tracks}


def problems(data, entry):
    """ما يخالف به الملفُّ مدخلَه في القفل، جُملًا عربيّة؛ وقائمةٌ فارغةٌ إن طابق."""
    i = info(data)
    if not i:
        return ["ليس MP4 يُقرأ (لا `moov` أو صندوقٌ مكسور)"]
    out = []
    video = [t for t in i["tracks"] if t["handler"] == "vide"]
    if len(video) != 1:
        out.append("فيه %d مسارُ فيديو، والمطلوب واحد" % len(video))
    else:
        v = video[0]
        if v["codec"] != "avc1":
            out.append("ترميزُه %s لا H.264 ‏(avc1): لا يشغّله كلُّ متصفّح" % v["codec"])
        if (v["width"], v["height"]) != (entry.get("width"), entry.get("height")):
            out.append("أبعادُه ‎%sx%s‎ وفي القفل ‎%sx%s‎" % (v["width"], v["height"], entry.get("width"), entry.get("height")))
    audio = any(t["handler"] == "soun" for t in i["tracks"])
    if audio != entry.get("audio"):
        out.append("فيه صوت" if audio else "بلا صوت، وفي القفل audio: true")
    if abs(i["duration"] - entry.get("duration", 0)) > 0.05:
        out.append("مدّتُه ‎%.2f‎ ثانية وفي القفل ‎%s‎" % (i["duration"], entry.get("duration")))
    if not i["faststart"]:
        out.append("`moov` بعد `mdat`: لا يبدأ التشغيلُ قبل وصول الملفّ كلِّه (رمِّزه بـ`-movflags +faststart`)")
    return out
