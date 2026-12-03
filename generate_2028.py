#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
2028年 日別ページ（366件・うるう年）＋月別ハブ（12件）を生成し、index.html と sitemap.xml を更新する。
あわせて holidays2028.html を holidays2027.html から年次差し替えで生成する。
generate_2027.py を 2028年向けに適応したもの。

依存: なし（旧暦は検証済みアンカー表から計算する。lunardate があれば
  中国暦との差異の診断にのみ使う。2028年は日中暦の食い違いがあるため、
  旧暦の決定には lunardate を使わない。詳細は下記の六曜・旧暦の検証を参照）
  実行例: python3 generate_2028.py

祝日の検証（2026-11-11実施）:
  - 固定日・ハッピーマンデー・振替休日・国民の休日は「国民の祝日に関する法律」の
    定義どおりに機械判定する（内閣府「国民の祝日について」の定義と同一）。
    内閣府の2028年公式一覧は2027年2月に掲載予定のため現時点では未公表で、
    法定ルール＋下記の春分・秋分で確定させる。
  - 春分の日・秋分の日は国立天文台の計算表で確認:
    国立天文台 FAQ「何年後かの春分の日・秋分の日はわかるの？」表1（2020〜2050年）に
    2028年 春分日=3月20日(月)・秋分日=9月22日(金) と明記。
    香港天文台の2028年二十四節気表（春分 3/20 10:17 HKT=11:17 JST／秋分 9/22 19:45 HKT=20:45 JST）
    とも一致し、いずれも日本時間で同日になる。
  - 独立系の年間一覧（日本暦 nihonkoyomi.com / ベストカレンダー bestcalendar.jp /
    カレナビ / 診断こざづかり）とも全16日が一致。
  - 2028年は祝日が1日も日曜日に当たらないため振替休日は発生せず、
    祝日に挟まれる平日もないため国民の休日も発生しない（ルールで判定し結果0件を確認）。
    元日(1/1)と昭和の日(4/29)は土曜日だが、振替の対象にはならない。
  - 天皇誕生日は 2月23日(水)（2028-02-23 の曜日は水曜で、複数ソースと一致）。

六曜・旧暦の検証（2026-11-11実施）:
  計算式 （旧暦月＋旧暦日）% 6 → 0:大安 1:赤口 2:先勝 3:友引 4:先負 5:仏滅
  【重要】2028年は lunardate（中国暦）と日本の天保暦が食い違う年である。
  2028年1月の朔（新月）は日本時間1月27日未明（中国時間では1月23時台）のため、
  中国暦では旧1月1日が1月26日、日本の暦では1月27日になる。
  実際、lunardate の2028年六曜分布は 大安61・赤口62 となり、日本の公表値
  （nihonkoyomi.com: 大安62・赤口61）と一致しない。また 9rando.info は
  2028-02-04 を旧1月9日としており（1月27日起算）、lunardate の旧1月10日と異なる。
  そのため本スクリプトは lunardate を使わず、日本の月開始日アンカー
  （下記 MONTH_STARTS）から旧暦を求める。アンカーは bestcalendar.jp の
  2028年カレンダー全366日の六曜の「切れ目」（旧暦の月替わり位置）と一致し、
  旧暦アンカー日 2028-02-04=1月9日 / 2028-03-20=2月25日（9rando.info）、
  2028-09-22=8月4日（9rando.info）/ 2028-09-23=8月5日（calenavi.jp）とも一致する。
  2028年は閏5月がある（5月24日=5月1日、6月23日=閏5月1日、7月22日=6月1日。
  閏5月には中気（大暑=7月22日）が含まれないことでも裏付けられる）。
  なおアンカーのうち1月27日以外は lunardate の月開始日とも一致する
  （生成時に診断として照合する。食い違うのは旧1月＝1月26日〜2月24日の範囲のみ）。
  六曜そのものは bestcalendar.jp「2028年(令和10年)カレンダー（祝日・六曜・月齢・旧暦付き）」
  から全366日を転記し、生成前に全件照合して1日でも食い違えば中止する。
  年間の六曜分布が nihonkoyomi.com の公表値（大安62・先勝61・友引61・先負60・赤口61・仏滅61、
  合計366）と一致することも check_2028.py で照合する。

日の干支の検証:
  2027-01-01 = 庚辰（ohigara.com で確認済み、六十干支インデックス16）を起点に通日計算。
  2028年のアンカーとして 2028-02-04=己未、2028-03-20=甲辰、2028-09-22=庚戌 が
  9rando.info の2028年暦と一致することを生成前に assert する。

曜日のアンカー:
  2028-01-01 は土曜日（複数ソースで確認）。生成前に assert する。
"""
import os
import sys
import calendar
from datetime import date, timedelta

try:
    from lunardate import LunarDate
    HAVE_LUNARDATE = True
except ImportError:
    HAVE_LUNARDATE = False  # 診断にのみ使うため任意

BASE = os.path.dirname(os.path.abspath(__file__))
YEAR = 2028
WAREKI = "令和10年"
DAYS_IN_YEAR = 366  # うるう年
BASE_URL = "https://ikesita.github.io/calendar-tools/"

DOW = ["月", "火", "水", "木", "金", "土", "日"]          # weekday() Mon=0
DOW_FULL = ["月曜日", "火曜日", "水曜日", "木曜日", "金曜日", "土曜日", "日曜日"]

ROKUYO = {0: "大安", 1: "赤口", 2: "先勝", 3: "友引", 4: "先負", 5: "仏滅"}
ROKUYO_NOTE = {
    "大安": "一日を通して吉とされる日です。",
    "赤口": "正午前後の時間帯のみ吉、それ以外は凶とされます。",
    "先勝": "午前が吉、午後は凶とされます。物事は急ぐほうがよい日です。",
    "友引": "朝と晩は吉、昼は凶とされます。葬儀を避ける風習があります。",
    "先負": "午前は凶、午後が吉とされます。物事は控えめに、急がないほうがよい日です。",
    "仏滅": "一日を通して凶とされる日です。",
}

STEMS = ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"]
STEMS_YOMI = ["きのえ", "きのと", "ひのえ", "ひのと", "つちのえ", "つちのと", "かのえ", "かのと", "みずのえ", "みずのと"]
BRANCHES = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]
BRANCHES_YOMI = ["ね", "うし", "とら", "う", "たつ", "み", "うま", "ひつじ", "さる", "とり", "いぬ", "い"]
ZODIAC = {"子": "ねずみ", "丑": "うし", "寅": "とら", "卯": "うさぎ", "辰": "たつ", "巳": "へび",
          "午": "うま", "未": "ひつじ", "申": "さる", "酉": "とり", "戌": "いぬ", "亥": "いのしし"}


def nth_weekday(y, m, weekday, n):
    """第n週の weekday（Mon=0）の日付"""
    first = date(y, m, 1)
    offset = (weekday - first.weekday()) % 7
    return date(y, m, 1 + offset + (n - 1) * 7)


def build_holidays():
    h = {}
    fixed = [
        (1, 1, "元日"), (2, 11, "建国記念の日"), (2, 23, "天皇誕生日"),
        (3, 20, "春分の日"),  # 2028年の春分日（国立天文台の計算表で確認）
        (4, 29, "昭和の日"), (5, 3, "憲法記念日"), (5, 4, "みどりの日"),
        (5, 5, "こどもの日"), (8, 11, "山の日"),
        (9, 22, "秋分の日"),  # 2028年の秋分日（国立天文台の計算表で確認）
        (11, 3, "文化の日"), (11, 23, "勤労感謝の日"),
    ]
    for m, d, name in fixed:
        h[date(YEAR, m, d)] = name
    h[nth_weekday(YEAR, 1, 0, 2)] = "成人の日"
    h[nth_weekday(YEAR, 7, 0, 3)] = "海の日"
    h[nth_weekday(YEAR, 9, 0, 3)] = "敬老の日"
    h[nth_weekday(YEAR, 10, 0, 2)] = "スポーツの日"
    # 振替休日: 祝日が日曜日に当たるとき、その日後の最も近い平日（祝日でない日）
    for d0 in list(h.keys()):
        if d0.weekday() == 6:  # 日曜日
            cur = d0 + timedelta(days=1)
            while cur in h or cur.weekday() >= 5:
                cur += timedelta(days=1)
            if cur.year == YEAR:
                h[cur] = "振替休日"
    # 国民の休日: 平日が前後の祝日に挟まれたとき
    d = date(YEAR, 1, 1)
    while d.year == YEAR:
        if d.weekday() < 5 and d not in h:
            if (d - timedelta(days=1)) in h and (d + timedelta(days=1)) in h:
                h[d] = "国民の休日"
        d += timedelta(days=1)
    return h


HOLIDAYS = build_holidays()
# 2028年は振替休日・国民の休日が発生せず、祝日は16日
assert len(HOLIDAYS) == 16, f"祝日は16日のはずが {len(HOLIDAYS)} 日"
assert "振替休日" not in HOLIDAYS.values(), "2028年に振替休日が発生している"
assert "国民の休日" not in HOLIDAYS.values(), "2028年に国民の休日が発生している"
assert not any(d.weekday() == 6 for d in HOLIDAYS), "2028年に日曜の祝日がある"
# 曜日アンカー: 2028-01-01 は土曜日
assert date(2028, 1, 1).weekday() == 5, "2028-01-01 は土曜日のはず"
assert date(2028, 2, 23).weekday() == 2, "天皇誕生日 2028-02-23 は水曜日のはず"
print("祝日16日・振替/国民の休日なし・曜日アンカーを確認")


# --- 日本の旧暦（天保暦）の月開始日アンカー ---
# (開始日, 旧暦月, 閏月か) 。開始日の前日までが前月。
# 根拠: bestcalendar.jp 2028年カレンダーの六曜の切れ目（月替わり位置）と全点一致し、
# 旧暦アンカー日（2028-02-04=1月9日 等、9rando.info / calenavi.jp）とも一致する。
# 2028-01-27 以外の開始日は lunardate（中国暦）の開始日とも一致する。
MONTH_STARTS = [
    (date(2027, 12, 28), 12, False),
    (date(2028, 1, 27), 1, False),   # ← 中国暦（1月26日）と食い違う唯一の開始日
    (date(2028, 2, 25), 2, False),
    (date(2028, 3, 26), 3, False),
    (date(2028, 4, 25), 4, False),
    (date(2028, 5, 24), 5, False),
    (date(2028, 6, 23), 5, True),    # 閏5月
    (date(2028, 7, 22), 6, False),
    (date(2028, 8, 20), 7, False),
    (date(2028, 9, 19), 8, False),
    (date(2028, 10, 18), 9, False),
    (date(2028, 11, 16), 10, False),
    (date(2028, 12, 16), 11, False),
    (date(2029, 1, 15), 12, False),  # 2028年の範囲外（上限の番兵）
]
# 月の長さがすべて29日か30日であること
for (s0, _, _), (s1, _, _) in zip(MONTH_STARTS, MONTH_STARTS[1:]):
    assert (s1 - s0).days in (29, 30), f"旧暦の月の長さが異常: {s0} → {s1}"


def japanese_lunar(d):
    """日本の旧暦 (月, 日, 閏月か) をアンカー表から返す"""
    cur = None
    for start, month, leap in MONTH_STARTS:
        if d >= start:
            cur = (start, month, leap)
        else:
            break
    assert cur is not None, f"{d} はアンカー範囲外"
    start, month, leap = cur
    return month, (d - start).days + 1, leap


def rokuyo_of(d):
    lm, lday, leap = japanese_lunar(d)
    return ROKUYO[(lm + lday) % 6], (lm, lday, leap)


# --- 診断: アンカー表と lunardate（中国暦）の差異は旧1月（1/26〜2/24）に限られること ---
if HAVE_LUNARDATE:
    _diff_days = []
    _d = date(YEAR, 1, 1)
    while _d.year == YEAR:
        _ld = LunarDate.fromSolarDate(_d.year, _d.month, _d.day)
        _jm, _jd, _jleap = japanese_lunar(_d)
        if (_ld.month, _ld.day, bool(_ld.isLeapMonth)) != (_jm, _jd, _jleap):
            _diff_days.append(_d)
        _d += timedelta(days=1)
    assert _diff_days and _diff_days[0] == date(2028, 1, 26) and _diff_days[-1] == date(2028, 2, 24), \
        f"lunardate との差異範囲が想定（1/26〜2/24）と違う: {_diff_days[:3]}...{_diff_days[-3:] if len(_diff_days) > 3 else ''}"
    print(f"診断: lunardate と食い違うのは {_diff_days[0]} 〜 {_diff_days[-1]} の {len(_diff_days)} 日のみ（想定どおり）")


# --- 六曜の再検証（bestcalendar.jp で確認済みの全366日） ---
VERIFIED_ROKUYO = {
    1: "仏滅 大安 赤口 先勝 友引 先負 仏滅 大安 赤口 先勝 友引 先負 仏滅 大安 赤口 先勝 友引 先負 仏滅 大安 赤口 先勝 友引 先負 仏滅 大安 先勝 友引 先負 仏滅 大安".split(),
    2: "赤口 先勝 友引 先負 仏滅 大安 赤口 先勝 友引 先負 仏滅 大安 赤口 先勝 友引 先負 仏滅 大安 赤口 先勝 友引 先負 仏滅 大安 友引 先負 仏滅 大安 赤口".split(),
    3: "先勝 友引 先負 仏滅 大安 赤口 先勝 友引 先負 仏滅 大安 赤口 先勝 友引 先負 仏滅 大安 赤口 先勝 友引 先負 仏滅 大安 赤口 先勝 先負 仏滅 大安 赤口 先勝 友引".split(),
    4: "先負 仏滅 大安 赤口 先勝 友引 先負 仏滅 大安 赤口 先勝 友引 先負 仏滅 大安 赤口 先勝 友引 先負 仏滅 大安 赤口 先勝 友引 仏滅 大安 赤口 先勝 友引 先負".split(),
    5: "仏滅 大安 赤口 先勝 友引 先負 仏滅 大安 赤口 先勝 友引 先負 仏滅 大安 赤口 先勝 友引 先負 仏滅 大安 赤口 先勝 友引 大安 赤口 先勝 友引 先負 仏滅 大安 赤口".split(),
    6: "先勝 友引 先負 仏滅 大安 赤口 先勝 友引 先負 仏滅 大安 赤口 先勝 友引 先負 仏滅 大安 赤口 先勝 友引 先負 仏滅 大安 赤口 先勝 友引 先負 仏滅 大安 赤口".split(),
    7: "先勝 友引 先負 仏滅 大安 赤口 先勝 友引 先負 仏滅 大安 赤口 先勝 友引 先負 仏滅 大安 赤口 先勝 友引 先負 赤口 先勝 友引 先負 仏滅 大安 赤口 先勝 友引 先負".split(),
    8: "仏滅 大安 赤口 先勝 友引 先負 仏滅 大安 赤口 先勝 友引 先負 仏滅 大安 赤口 先勝 友引 先負 仏滅 先勝 友引 先負 仏滅 大安 赤口 先勝 友引 先負 仏滅 大安 赤口".split(),
    9: "先勝 友引 先負 仏滅 大安 赤口 先勝 友引 先負 仏滅 大安 赤口 先勝 友引 先負 仏滅 大安 赤口 友引 先負 仏滅 大安 赤口 先勝 友引 先負 仏滅 大安 赤口 先勝".split(),
    10: "友引 先負 仏滅 大安 赤口 先勝 友引 先負 仏滅 大安 赤口 先勝 友引 先負 仏滅 大安 赤口 先負 仏滅 大安 赤口 先勝 友引 先負 仏滅 大安 赤口 先勝 友引 先負 仏滅".split(),
    11: "大安 赤口 先勝 友引 先負 仏滅 大安 赤口 先勝 友引 先負 仏滅 大安 赤口 先勝 仏滅 大安 赤口 先勝 友引 先負 仏滅 大安 赤口 先勝 友引 先負 仏滅 大安 赤口".split(),
    12: "先勝 友引 先負 仏滅 大安 赤口 先勝 友引 先負 仏滅 大安 赤口 先勝 友引 先負 大安 赤口 先勝 友引 先負 仏滅 大安 赤口 先勝 友引 先負 仏滅 大安 赤口 先勝 友引".split(),
}
_n_verified = 0
for m, expected in VERIFIED_ROKUYO.items():
    assert len(expected) == calendar.monthrange(YEAR, m)[1], f"{m}月の検証データ日数が合わない"
    for i, exp in enumerate(expected, start=1):
        got, _ = rokuyo_of(date(YEAR, m, i))
        assert got == exp, f"六曜が検証データと不一致: 2028-{m:02d}-{i:02d} 期待={exp} 計算={got}"
        _n_verified += 1
assert _n_verified == 366, _n_verified
print(f"六曜の再検証: {_n_verified}/366 一致（bestcalendar.jp 照合）")


def eto_year():
    idx = (YEAR - 4) % 60
    s, b = idx % 10, idx % 12
    return STEMS[s] + BRANCHES[b], STEMS_YOMI[s] + BRANCHES_YOMI[b]


def eto_day(d):
    # 2027-01-01 は 庚辰（六十干支インデックス16、甲子=0）
    base = date(2027, 1, 1)
    idx = (16 + (d - base).days) % 60
    s, b = idx % 10, idx % 12
    return STEMS[s] + BRANCHES[b], STEMS_YOMI[s] + BRANCHES_YOMI[b]


ETO_YEAR, ETO_YEAR_YOMI = eto_year()
assert (ETO_YEAR, ETO_YEAR_YOMI) == ("戊申", "つちのえさる"), ETO_YEAR
# 日干支アンカー（9rando.info の2028年暦で確認）
assert eto_day(date(2028, 2, 4)) == ("己未", "つちのとひつじ"), eto_day(date(2028, 2, 4))
assert eto_day(date(2028, 3, 20)) == ("甲辰", "きのえたつ"), eto_day(date(2028, 3, 20))
assert eto_day(date(2028, 9, 22)) == ("庚戌", "かのえいぬ"), eto_day(date(2028, 9, 22))
print("干支（年=戊申／日アンカー3件）を確認")

CSS = """  :root{ --bg:#f6f7f9; --card:#fff; --ink:#1c2333; --sub:#5b6478; --line:#dde1ea; --acc:#b45309; }
  *{box-sizing:border-box}
  body{margin:0;font-family:"Hiragino Kaku Gothic ProN","Noto Sans JP",system-ui,sans-serif;background:var(--bg);color:var(--ink);line-height:1.6}
  .wrap{max-width:760px;margin:0 auto;padding:24px 16px 56px}
  header h1{font-size:25px;margin:8px 0 4px}
  header p{color:var(--sub);margin:0 0 16px}
  .card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px;margin-bottom:16px;box-shadow:0 1px 3px rgba(16,24,40,.05)}
  .grid{display:grid;grid-template-columns:1fr 1fr;gap:12px}
  @media(max-width:640px){.grid{grid-template-columns:1fr}}
  .f label{display:block;font-size:13px;color:var(--sub);margin-bottom:4px}
  .f input,.f select{width:100%;padding:9px 10px;border:1px solid var(--line);border-radius:8px;font-size:16px}
  table{width:100%;border-collapse:collapse;font-size:15px}
  td{padding:6px 0;color:var(--sub)} td.v{text-align:right;color:var(--ink);font-weight:800}
  tr.sun td, tr.sun td.v{color:#b91c1c}
  tr.sat td, tr.sat td.v{color:#1d4ed8}
  .big{font-size:22px;font-weight:800;color:var(--ink)}
  .hol{color:#b91c1c;font-weight:800}
  .note{font-size:13px;color:var(--sub)}
  .nav{display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px}
  @media(max-width:640px){.nav{grid-template-columns:1fr}}
  .nav a{display:block;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 16px;text-decoration:none;color:var(--ink);box-shadow:0 1px 3px rgba(16,24,40,.05)}
  .nav a:hover{border-color:var(--acc)}
  .nav .k{font-size:12.5px;color:var(--sub)}
  .nav .t{font-weight:800;font-size:15.5px}
  .daylist td a{color:var(--ink);font-weight:700;text-decoration:none}
  .daylist td a:hover{color:var(--acc);text-decoration:underline}
  footer{color:var(--sub);font-size:12.5px;margin-top:22px}"""

FOOTER = """  <footer>入力内容はブラウザ内でのみ処理され、送信されません。ほかの日付ツールは「<a href="index.html">暦・日付ツール集</a>」からどうぞ。</footer>"""

DAY_JS = """<script>
const TARGET = Date.UTC(TY, TM - 1, TD);
const DAY = 86400000;
const pad = n => String(n).padStart(2, "0");
function fmtJp(ms){
  const d = new Date(ms);
  return d.getUTCFullYear() + "年" + (d.getUTCMonth() + 1) + "月" + d.getUTCDate() + "日";
}
function todayUtc(){
  const n = new Date();
  return Date.UTC(n.getFullYear(), n.getMonth(), n.getDate());
}
function calc(){
  const today = todayUtc();
  const diff = Math.round((TARGET - today) / DAY);
  const head = document.getElementById("fromToday");
  if(diff > 0) head.textContent = "今日から数えると、あと " + diff.toLocaleString("ja-JP") + " 日 です";
  else if(diff === 0) head.textContent = "この日は 今日 です";
  else head.textContent = "今日から数えると、" + (-diff).toLocaleString("ja-JP") + " 日前 でした";
  const ov = document.getElementById("other").value;
  const out = document.getElementById("between");
  if(!ov){ out.textContent = "-"; return; }
  const p = ov.split("-").map(Number);
  const other = Date.UTC(p[0], p[1] - 1, p[2]);
  const b = Math.round((other - TARGET) / DAY);
  if(b === 0) out.textContent = fmtJp(other) + " は、この日と 同じ日 です（差は 0 日）";
  else if(b > 0) out.textContent = fmtJp(other) + " は、この日の " + b.toLocaleString("ja-JP") + " 日後 です（間の日数は " + b.toLocaleString("ja-JP") + " 日）";
  else out.textContent = fmtJp(other) + " は、この日の " + (-b).toLocaleString("ja-JP") + " 日前 です（間の日数は " + (-b).toLocaleString("ja-JP") + " 日）";
}
const otherEl = document.getElementById("other");
const n = new Date();
otherEl.value = n.getFullYear() + "-" + pad(n.getMonth() + 1) + "-" + pad(n.getDate());
otherEl.addEventListener("input", calc);
calc();
</script>"""


def day_page(d):
    dow = DOW[d.weekday()]
    dow_full = DOW_FULL[d.weekday()]
    hol = HOLIDAYS.get(d)
    rk, (lm, lday, leap) = rokuyo_of(d)
    lunar_str = f"{'閏' if leap else ''}{lm}月{lday}日"
    eday, eday_yomi = eto_day(d)
    doy = d.timetuple().tm_yday
    rest = DAYS_IN_YEAR - doy
    iso_week = d.isocalendar()[1]
    prev_d = d - timedelta(days=1)
    next_d = d + timedelta(days=1)
    hub = f"{YEAR}-{d.month:02d}.html"
    fname = f"d{d.isoformat()}.html"

    def nav_cell(kind, label, href, title):
        return (f'      <a href="{href}"><div class="k">{label}</div>'
                f'<div class="t">{title}</div></a>')

    # 前の日: 2028-01-01 の前日 2027-12-31 のページは既に存在するため実リンクにする
    prev_cell = nav_cell("", "← 前の日", f"d{prev_d.isoformat()}.html",
                         f"{prev_d.month}月{prev_d.day}日（{DOW[prev_d.weekday()]}）")
    if d.month == 12 and d.day == 31:
        next_cell = nav_cell("", "次の日", hub, "2028年の範囲外です（12月カレンダーへ）")
    else:
        next_cell = nav_cell("", "次の日 →", f"d{next_d.isoformat()}.html",
                             f"{next_d.month}月{next_d.day}日（{DOW[next_d.weekday()]}）")
    hub_cell = nav_cell("", "月別カレンダー", hub, f"{YEAR}年{d.month}月のカレンダー")

    title_hol = f"・{hol}" if hol else ""
    title = f"{YEAR}年{d.month}月{d.day}日（{dow}）は何の日？｜和暦・六曜・あと何日"
    desc_hol = f"{hol}（国民の祝日）です。" if hol else "国民の祝日ではありません。"
    desc = (f"{YEAR}年{d.month}月{d.day}日（{dow_full}）の暦情報。{desc_hol}"
            f"和暦は{WAREKI}、六曜は{rk}です。今日からあと何日か、そのほかの日付との日数も計算できます。")
    hol_row = (f'<span class="hol">{hol}（国民の祝日）</span>' if hol
               else "祝日ではありません（平日扱いの日です）" if d.weekday() < 5
               else "祝日ではありません")
    sun_cls = ' class="sun"' if d.weekday() == 6 else (' class="sat"' if d.weekday() == 5 else "")

    html = f"""<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta name="robots" content="noindex">
<style>
{CSS}
</style>
</head>
<body>
<!-- date:{d.isoformat()} dow:{d.weekday()} holiday:{hol or ''} rokuyo:{rk} -->
<div class="wrap">
  <header>
    <h1>{YEAR}年{d.month}月{d.day}日（{dow}）</h1>
    <p>{YEAR}年{d.month}月{d.day}日（{dow_full}）の暦情報と、今日からあと何日かを確認できるページです。</p>
  </header>

  <div class="card">
    <table>
      <tr{sun_cls}><td>西暦</td><td class="v">{YEAR}年{d.month}月{d.day}日（{dow_full}）</td></tr>
      <tr><td>和暦</td><td class="v">{WAREKI}{d.month}月{d.day}日</td></tr>
      <tr><td>祝日</td><td class="v">{hol_row}</td></tr>
      <tr><td>六曜</td><td class="v">{rk}</td></tr>
      <tr><td>旧暦</td><td class="v">{lunar_str}</td></tr>
      <tr><td>干支（この年）</td><td class="v">{ETO_YEAR}（{ETO_YEAR_YOMI}）</td></tr>
      <tr><td>干支（この日）</td><td class="v">{eday}（{eday_yomi}）</td></tr>
      <tr><td>{YEAR}年の通算</td><td class="v">{doy}日目（残り{rest}日）</td></tr>
      <tr><td>週番号（ISO）</td><td class="v">第{iso_week}週</td></tr>
    </table>
    <p class="note" style="margin-top:10px">六曜の「{rk}」は、{ROKUYO_NOTE[rk]}</p>
  </div>

  <div class="card">
    <p class="big" id="fromToday" style="margin:0 0 12px">-</p>
    <div class="f">
      <label>もう一方の日付（この日との日数を計算します）</label>
      <input id="other" type="date">
    </div>
    <p class="note" id="between" style="margin:12px 0 0">-</p>
    <p class="note" style="margin-top:8px">日数は単純な引き算で計算しています（同じ日は0日）。</p>
  </div>

  <div class="nav">
{prev_cell}
{hub_cell}
{next_cell}
  </div>

{FOOTER}
</div>

{DAY_JS.replace('TY', str(d.year)).replace('TM', str(d.month)).replace('TD', str(d.day))}
</body>
</html>
"""
    return fname, html


def hub_page(m):
    dim = calendar.monthrange(YEAR, m)[1]
    rows = []
    for day in range(1, dim + 1):
        d = date(YEAR, m, day)
        hol = HOLIDAYS.get(d)
        rk, _ = rokuyo_of(d)
        cls = ' class="sun"' if d.weekday() == 6 else (' class="sat"' if d.weekday() == 5 else "")
        hol_txt = f'<span class="hol">{hol}</span>' if hol else ""
        rows.append(
            f'<tr{cls}><td><a href="d{d.isoformat()}.html">{m}月{day}日</a></td>'
            f'<td>{DOW[d.weekday()]}曜日</td><td>{hol_txt}</td><td class="v">{rk}</td></tr>')
    rows_html = "\n      ".join(rows)
    if m > 1:
        prev_href, prev_title = f"{YEAR}-{m-1:02d}.html", f"{YEAR}年{m-1}月のカレンダー"
    else:
        # 2027年12月のハブは既に存在する
        prev_href, prev_title = "2027-12.html", "2027年12月のカレンダー"
    next_m = f"{YEAR}-{m+1:02d}.html" if m < 12 else None
    navs = [f'      <a href="{prev_href}"><div class="k">前の月</div><div class="t">{prev_title}</div></a>']
    navs.append('      <a href="holidays2028.html"><div class="k">年間の祝日</div><div class="t">2028年の祝日一覧</div></a>')
    if next_m:
        navs.append(f'      <a href="{next_m}"><div class="k">次の月</div><div class="t">{YEAR}年{m+1}月のカレンダー</div></a>')
    else:
        navs.append('      <a href="index.html"><div class="k">トップ</div><div class="t">暦・日付ツール集</div></a>')
    nav_html = "\n".join(navs)
    hol_count = sum(1 for day in range(1, dim + 1) if date(YEAR, m, day) in HOLIDAYS)

    html = f"""<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{YEAR}年{m}月のカレンダー｜曜日・祝日・六曜つき日別一覧</title>
<meta name="description" content="{YEAR}年{m}月のカレンダーです。各日の曜日・祝日・六曜を表示し、日付を押すとその日の詳しい暦情報と「今日からあと何日か」を確認できます。">
<style>
{CSS}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <h1>{YEAR}年{m}月のカレンダー</h1>
    <p>{YEAR}年{m}月の各日の曜日・祝日・六曜の一覧です。この月の祝日は {hol_count} 日です。日付を押すと、その日の和暦・干支や、今日からあと何日かを確認できます。</p>
  </header>

  <div class="card">
    <table class="daylist">
      {rows_html}
    </table>
  </div>

  <div class="nav">
{nav_html}
  </div>

{FOOTER}
</div>
</body>
</html>
"""
    return f"{YEAR}-{m:02d}.html", html


def build_holidays_page():
    """holidays2027.html を年次差し替えして holidays2028.html を生成する"""
    src_path = os.path.join(BASE, "holidays2027.html")
    with open(src_path, encoding="utf-8") as f:
        html = f.read()
    reps = [
        ("2027年の祝日一覧", "2028年の祝日一覧"),
        ("2027年の国民の祝日を、祝日法のルール（固定日・ハッピーマンデー・振替休日・国民の休日）から生成して一覧表示する",
         "2028年の国民の祝日を、祝日法のルール（固定日・ハッピーマンデー・振替休日・国民の休日）から生成して一覧表示する"),
        ("2027年の「国民の祝日」を、祝日法のルールから生成して一覧表示します",
         "2028年の「国民の祝日」を、祝日法のルールから生成して一覧表示します"),
        ("2027年は春分の日が3月21日、秋分の日が9月23日です",
         "2028年は春分の日が3月20日、秋分の日が9月22日です"),
        ("（2027年は春分の日＝3月21日が日曜日に当たるため、翌3月22日（月）が振替休日になります）",
         "（2028年は日曜日に当たる祝日がないため、振替休日はありません）"),
        ("（2027年は該当日がありません。敬老の日9月20日と秋分の日9月23日の間には9月21日・22日の2日があるため、挟まれる形にはなりません）",
         "（2028年は該当日がありません。敬老の日9月18日と秋分の日9月22日の間には9月19日・20日・21日の3日があるため、挟まれる形にはなりません）"),
        ("const YEAR = 2027;", "const YEAR = 2028;"),
        ("// 固定日の祝日（春分・秋分は2027年の日付）", "// 固定日の祝日（春分・秋分は2028年の日付）"),
        ('add(3, 21, "春分の日");', 'add(3, 20, "春分の日");'),
        ('add(9, 23, "秋分の日");', 'add(9, 22, "秋分の日");'),
        ('"2027年の祝日は 全 "', '"2028年の祝日は 全 "'),
    ]
    for old, new in reps:
        assert old in html, f"holidays2027.html に差し替え対象が見つからない: {old[:30]}"
        html = html.replace(old, new)
    out = os.path.join(BASE, "holidays2028.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print("holidays2028.html 生成済み")


def main():
    written = []
    d = date(YEAR, 1, 1)
    while d.year == YEAR:
        fname, html = day_page(d)
        with open(os.path.join(BASE, fname), "w", encoding="utf-8") as f:
            f.write(html)
        written.append(fname)
        d += timedelta(days=1)
    assert len(written) == DAYS_IN_YEAR

    hubs = []
    for m in range(1, 13):
        fname, html = hub_page(m)
        with open(os.path.join(BASE, fname), "w", encoding="utf-8") as f:
            f.write(html)
        hubs.append(fname)

    build_holidays_page()

    # --- index.html: 2028カレンダー セクションを追加（2027セクションの直前） ---
    idx_path = os.path.join(BASE, "index.html")
    with open(idx_path, encoding="utf-8") as f:
        idx = f.read()
    if "2028-01.html" not in idx:
        cards = "\n    ".join(
            f'<a class="tool" href="2028-{m:02d}.html"><div class="t">2028年{m}月のカレンダー</div>'
            f'<div class="d">曜日・祝日・六曜つきの日別一覧。各日の「あと何日」も確認できます</div></a>'
            for m in range(1, 13))
        section = (f'  <h2 style="font-size:20px;margin:26px 0 4px">2028年 日別カレンダー</h2>\n'
                   f'  <p style="color:var(--sub);margin:0 0 14px">2028年のすべての日（366日・うるう年）について、曜日・祝日・和暦・六曜と、今日からあと何日かを確認できます。</p>\n'
                   f'  <div class="grid">\n    {cards}\n  </div>\n\n')
        anchor = '  <h2 style="font-size:20px;margin:26px 0 4px">2027年 日別カレンダー</h2>'
        if anchor in idx:
            idx = idx.replace(anchor, section + anchor, 1)
        else:
            idx = idx.replace("  <footer>", section + "  <footer>", 1)
        with open(idx_path, "w", encoding="utf-8") as f:
            f.write(idx)
        print("index.html 更新済み")
    else:
        print("index.html は更新済みのためスキップ")

    # --- sitemap.xml ---
    sm_path = os.path.join(BASE, "sitemap.xml")
    with open(sm_path, encoding="utf-8") as f:
        sm = f.read()
    new_urls = ["holidays2028.html"]
    for m in range(1, 13):
        new_urls.append(f"2028-{m:02d}.html")
        dim = calendar.monthrange(YEAR, m)[1]
        for day in range(1, dim + 1):
            new_urls.append(f"d{YEAR}-{m:02d}-{day:02d}.html")
    add = [u for u in new_urls if u not in sm]
    if add:
        lines = "".join(f"  <url><loc>{BASE_URL}{u}</loc></url>\n" for u in add)
        sm = sm.replace("</urlset>", lines + "</urlset>")
        with open(sm_path, "w", encoding="utf-8") as f:
            f.write(sm)
        print(f"sitemap.xml に {len(add)} URL を追加")
    else:
        print("sitemap.xml は更新済みのためスキップ")

    print(f"生成完了: 日別 {len(written)} 件 / ハブ {len(hubs)} 件")


if __name__ == "__main__":
    main()
