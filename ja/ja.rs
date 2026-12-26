//! Japanese, kept apart from the other languages so that it can be added to any version of Smooth.
use crate::date::Date;
use std::collections::HashMap;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::OnceLock;

static ON: AtomicBool = AtomicBool::new(false);

/// Returns whether that changed anything.
pub fn set(on: bool) -> bool {
    ON.swap(on, Ordering::Relaxed) != on
}
pub fn on() -> bool {
    ON.load(Ordering::Relaxed)
}
fn table() -> &'static HashMap<&'static str, &'static str> {
    static T: OnceLock<HashMap<&'static str, &'static str>> = OnceLock::new();
    T.get_or_init(|| include_str!("ja.txt").lines().filter_map(|l| l.split_once(" = ")).collect())
}
/// The Japanese for an English text; one that is not translated yet stays English.
pub fn text(en: &'static str) -> &'static str {
    table().get(en).copied().unwrap_or(en)
}
/// For texts the program does not translate itself.
pub fn or(en: &'static str) -> &'static str {
    if on() {
        text(en)
    } else {
        en
    }
}
/// Two parts of a phrase whose order is the other way round in Japanese.
pub fn phrase(a: &str, b: &str) -> String {
    if on() {
        format!("{b} {a}")
    } else {
        format!("{a} {b}")
    }
}
pub fn mins(n: i64) -> String {
    if on() {
        format!("{n}分")
    } else {
        format!("{n} min")
    }
}
/// Kept in the table under the English plural.
pub fn plural(n: u64, many: &str) -> Option<String> {
    on().then(|| table().get(many).map(|w| format!("{n}{w}"))).flatten()
}

const DAYS: [&str; 7] = ["月曜日", "火曜日", "水曜日", "木曜日", "金曜日", "土曜日", "日曜日"];
const SHORT: [&str; 7] = ["月", "火", "水", "木", "金", "土", "日"];
const MONTHS: [&str; 12] = ["1月", "2月", "3月", "4月", "5月", "6月", "7月", "8月", "9月", "10月", "11月", "12月"];

pub fn weekday(w: usize) -> &'static str {
    DAYS[w % 7]
}
pub fn weekday_short(w: usize) -> &'static str {
    SHORT[w % 7]
}
pub fn month(m: u8) -> &'static str {
    MONTHS[(m.max(1) as usize - 1) % 12]
}
pub fn long_date(d: Date) -> String {
    format!("{}{}日({})", month(d.m), d.d, SHORT[d.weekday() % 7])
}
pub fn short_date(d: Date) -> String {
    format!("{}日({})", d.d, SHORT[d.weekday() % 7])
}
pub fn month_year(d: Date) -> String {
    format!("{}年{}", d.y, month(d.m))
}
pub fn span(secs: i64) -> String {
    if (1..60).contains(&secs) {
        return format!("{secs}秒");
    }
    let m = (secs.max(0) + 30) / 60;
    if m >= 1440 {
        format!("{}日{}時間", m / 1440, m / 60 % 24)
    } else if m >= 60 {
        format!("{}時間{}分", m / 60, m % 60)
    } else {
        format!("{m}分")
    }
}
pub fn exact(secs: i64) -> String {
    if (61..3600).contains(&secs) && secs % 60 != 0 {
        format!("{}分{}秒", secs / 60, secs % 60)
    } else {
        span(secs)
    }
}
pub fn ago(secs: i64) -> String {
    match secs {
        ..=59 => text("now").into(),
        60..=3599 => format!("{}分前", secs / 60),
        3600..=86399 => format!("{}時間前", secs / 3600),
        _ => format!("{}日前", secs / 86400),
    }
}

/// Figures the way a Japanese keyboard writes them.
fn half(s: &str) -> String {
    s.chars().map(|c| if matches!(c, '０'..='９' | '：' | '．') { char::from_u32(c as u32 - 0xfee0).unwrap_or(c) } else { c }).collect()
}
/// `15時`, `15時半`, `午後3時20分` → `15:20`.
fn time(t: &str) -> Option<String> {
    let (t, pm) = match (t.strip_prefix("午前"), t.strip_prefix("午後")) {
        (Some(r), _) => (r, Some(false)),
        (_, Some(r)) => (r, Some(true)),
        _ => (t, None),
    };
    let (h, m) = t.split_once('時')?;
    let m: u32 = match m {
        "" => 0,
        "半" => 30,
        m => m.strip_suffix('分')?.parse().ok()?,
    };
    let h: u32 = h.parse().ok()?;
    let h = match pm {
        Some(p) if h <= 12 => h % 12 + if p { 12 } else { 0 },
        Some(_) => return None,
        None => h,
    };
    (h < 24 && m < 60).then(|| format!("{h}:{m:02}"))
}
fn day(t: &str) -> Option<&'static str> {
    Some(match t {
        "今日" => "today",
        "明日" => "tomorrow",
        "明後日" | "あさって" => "pojutrze",
        "月曜" | "月曜日" => "monday",
        "火曜" | "火曜日" => "tuesday",
        "水曜" | "水曜日" => "wednesday",
        "木曜" | "木曜日" => "thursday",
        "金曜" | "金曜日" => "friday",
        "土曜" | "土曜日" => "saturday",
        "日曜" | "日曜日" => "sunday",
        _ => return None,
    })
}
/// `歯医者 明日 15時` with its day and time in the words the program knows. All else is left alone.
pub fn entry(s: &str) -> String {
    let (mut day_seen, mut time_seen) = (false, false);
    let mut out: Vec<String> = vec![];
    for raw in s.split_whitespace() {
        let t = half(raw.trim_matches(['、', ',']));
        let bare = ["から", "に", "の", "は"].iter().find_map(|p| t.strip_suffix(p)).unwrap_or(&t);
        if let Some(d) = day(bare).filter(|_| !day_seen) {
            day_seen = true;
            out.push(d.into());
        } else if let Some(h) = time(bare).filter(|_| !time_seen) {
            time_seen = true;
            out.push(h);
        } else {
            out.push(raw.into());
        }
    }
    out.join(" ")
}
/// `1時間30分` → `1h30m`.
pub fn duration(s: &str) -> String {
    half(s).replace("時間", "h").replace('分', "m").replace('秒', "s")
}
