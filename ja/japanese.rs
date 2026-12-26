//! In a program of its own, because the language is shared by all threads.
use smooth_core::date::{exact, span, Date};
use smooth_core::i18n::*;
use smooth_core::ja;
use smooth_core::quickadd::{duration, parse};

#[test]
fn speaks_japanese() {
    let d = Date::new(2026, 12, 24);
    assert_eq!((tr("Settings"), span(480)), ("Settings", "8m".into()));
    assert!(ja::set(true) && !ja::set(true));
    assert_eq!((tr("Settings"), tr("Search with")), ("設定", "で検索"));
    assert_eq!((long_date(d), ja::short_date(d), ja::month_year(d)), ("12月24日(木)".into(), "24日(木)".into(), "2026年12月".into()));
    assert_eq!((weekday(0), weekday_short(6), month(1)), ("月曜日", "日", "1月"));
    assert_eq!([span(20), span(480), span(15180), span(180000), exact(90)], ["20秒", "8分", "4時間13分", "2日2時間", "1分30秒"]);
    assert_eq!(ja::plural(1, "items"), Some("1件".into()));
    assert_eq!(ja::phrase("3時間", tr("left")), "残り 3時間");
    let p = |s: &str| parse(s, d).map(|e| (e.title, e.day, e.minutes));
    assert_eq!(p("歯医者 明日 15時"), Some(("歯医者".into(), d.add(1), Some(900))));
    assert_eq!(p("明日の　午後３時半に　歯医者"), Some(("歯医者".into(), d.add(1), Some(930))));
    assert_eq!(p("会議 金曜日 10:30"), Some(("会議".into(), d.add(1), Some(630))));
    assert_eq!(p("時計を買う"), Some(("時計を買う".into(), d, None)));
    assert_eq!([duration("1時間30分"), duration("１０分"), duration("90秒"), duration("25")], [Some(5400), Some(600), Some(90), Some(1500)]);
}
