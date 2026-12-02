"""Hau ky rieng tung giong VieNeu — MOT bang cho moi repo tren may nay.

webui.py import file nay, `~/Desktop/Video Audio/engine/tts.py` nap no bang
duong dan. Sua giong o day la ca hai doi theo; dung chep so sang repo kia.
Da tung chep, va hai ban troi khoi nhau: Video Audio giu mot bo cu (x1.03,
treble 9 kHz +2.5) trong khi ben nay da chot x1.04, treble 6.5 kHz +4.

Chi stdlib, khong side effect luc import — repo khac nap vao khong keo theo gi.

Moi giong la (pitch, eq):
  pitch  he so nang cao do bang asetrate (doi CA formant: x1.09 nghe "tre con")
  eq     chuoi ffmpeg chay sau khi nang cao do
Hai phan tach rieng vi Video Audio gop phan "nhanh len" cua asetrate vao atempo
toc do doc cua no, con webui thi tra lai bang atempo=1/pitch ngay.
"""

import unicodedata

# Lam sang giong nam: nang dai tren cho giong "mo" ra. Ba khau, bo mot khau la
# hong mot viec khac:
#   highshelf  nang deu tu 3.5 kHz len — phan than cua do sang
#   aexciter   de ra hai am moi o dai cao, thu highshelf mot minh khong tao duoc
#   deesser    siet lai chinh cho vua boost, khong thi `s` / `x` / `ch` gat
# Do tren giong Ngan (F0 109 Hz): dai 4-10 kHz -21.3 -> -18.2 dB, tam pho
# 892 -> 1142 Hz, dinh -3.15 -> -2.02 dBFS (con xa nguong xen).
BRIGHT_AF = ("highshelf=f=3500:g=3.5,"
             "aexciter=amount=1.1:drive=5:freq=7500,"
             "deesser=i=0.35")

# Cao + sac cho giong nu (2026-09-27, nguoi dung: "cao hon, sac net hon", roi
# "tang treble them"). KHONG dung BRIGHT_AF cho giong nu: no day dai xi 5-9 kHz
# len 5.1 dB. Bo nay nang dai hien dien 2-5 kHz thay vi dai xi:
#   highpass + equalizer 250   bot u o dai tram, giong gon lai
#   equalizer 3200 +3.5        phan than cua do "sac net"
#   highshelf 6500 +4          treble; +5 thi dai xi len them 0.4 dB nua
#   deesser                    ghim dai xi
HIGH_CLEAR_PITCH = 1.04
HIGH_CLEAR_EQ = ("highpass=f=90,"
                 "equalizer=f=250:t=q:w=1:g=-2,"
                 "equalizer=f=3200:t=q:w=1:g=3.5,"
                 "highshelf=f=6500:g=4,"
                 "deesser=i=0.4")

# Do tren CUNG mot lan sinh (raw -> xu ly), VieNeu tra 48 kHz:
#   Giong nu thanh thot  F0 262 -> 273 Hz, tam pho 714 -> 977, dai 2-5 kHz
#                        -13.3 -> -9.3 dB, dai 5-9 kHz -23.2 -> -22.1 dB
#   Vivibe               F0 284 -> 299 Hz, tam pho 770 -> 1026, dai 2-5 kHz
#                        -12.3 -> -8.9 dB, dai 5-9 kHz -22.3 -> -21.1 dB
# Giong khong co trong bang thi giu nguyen. Day KHONG phai buoc hau ky chung:
# moi giong mot pho khac nhau.
VOICE_TONE = {
    "Ngạn": (1.0, BRIGHT_AF),
    "Giọng nữ thánh thót": (HIGH_CLEAR_PITCH, HIGH_CLEAR_EQ),
    "Vivibe": (HIGH_CLEAR_PITCH, HIGH_CLEAR_EQ),
}


def tone(voice):
    """(pitch, eq) cua `voice`; (1.0, "") neu giong do giu nguyen.

    So ten phai qua NFC: chuoi tu JSON / URL / content_data.txt khong bao dam
    cung dang chuan hoa, dang NFD thi so truot va giong lang le khong duoc xu ly.
    """
    return VOICE_TONE.get(unicodedata.normalize("NFC", str(voice or "")),
                          (1.0, ""))


def shift_af(pitch, rate=48000, keep_length=True):
    """Chuoi nang cao do bang asetrate; rong neu pitch = 1."""
    if abs(pitch - 1.0) < 1e-6:
        return ""
    af = f"asetrate={rate}*{pitch:g},aresample={rate}"
    return af + (f",atempo=1/{pitch:g}" if keep_length else "")


def voice_af(voice, rate=48000):
    """Ca chuoi hau ky cua `voice` (nang cao do giu do dai + eq), "" neu khong co."""
    pitch, eq = tone(voice)
    return ",".join(f for f in (shift_af(pitch, rate), eq) if f)


HIGH_CLEAR_AF = voice_af("Giọng nữ thánh thót")
VOICE_AF = {name: voice_af(name) for name in VOICE_TONE}
