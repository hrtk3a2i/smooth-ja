"""Adds Japanese to the source of any version of Smooth: apply.py <source folder> <owner/repository>

What is needed for Japanese at all must succeed. The rest only polishes single places: where the
source has changed too much, that place is left as it is and a warning is written.
Exit code 3: Smooth speaks Japanese by itself now, and none of this is needed any more.
"""
import re
import shutil
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
src, repo = Path(sys.argv[1]), sys.argv[2]
crates = src / "crates"
if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
    sys.exit(f"not a repository: {repo}")


def edit(file, pattern, new, needed=False, every=False):
    path = crates / file
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    out, n = re.subn(pattern, new, text, count=0 if every else 1, flags=re.S | re.M)
    if n:
        path.write_text(out, encoding="utf-8", newline="\n")
        return
    if needed:
        sys.exit(f"::error::{file}: {pattern!r} was not found")
    print(f"::warning::{file}: {pattern!r} was not found, this place stays as it is")


def begin(file, name, line, needed=False):
    """Put a line at the beginning of a function."""
    edit(file, rf"^((?:pub )?fn {name}\([^\n]*\{{\n)", lambda m: m[1] + "    " + line + "\n", needed)


# Since 0.6.0 the languages are a list in i18n.rs, and Japanese is one of them.
i18n = (crates / "core/src/i18n.rs").read_text(encoding="utf-8")
if re.search(r'^languages!\([^)]*"ja"', i18n, re.M):
    sys.exit(3)

core = crates / "core"
shutil.copy(here / "ja.rs", core / "src/ja.rs")
shutil.copy(here / "ja.txt", core / "src/ja.txt")
(core / "tests").mkdir(exist_ok=True)
shutil.copy(here / "japanese.rs", core / "tests/japanese.rs")

# The language itself.
edit("core/src/lib.rs", r"^pub mod i18n;\n", "pub mod i18n;\npub mod ja;\n", True)
edit("core/src/config.rs", r"choice!\(Lang \{([^}]*?),?\s*\}", r"choice!(Lang {\1, Ja }", True)
begin("core/src/i18n.rs", "tr", "if crate::ja::on() {\n        return crate::ja::text(en);\n    }", True)
for name, call in [("weekday", "w"), ("weekday_short", "w"), ("month", "m"), ("long_date", "d")]:
    begin("core/src/i18n.rs", name, f"if crate::ja::on() {{\n        return crate::ja::{name}({call});\n    }}", True)
begin("core/src/i18n.rs", "plural", "if let Some(s) = crate::ja::plural(n, many) {\n        return s;\n    }", True)
for name in ["span", "exact"]:
    begin("core/src/date.rs", name, f"if crate::ja::on() {{\n        return crate::ja::{name}(secs);\n    }}", True)
begin("core/src/quickadd.rs", "parse", "let text = &crate::ja::entry(text);", True)
begin("core/src/quickadd.rs", "duration", "let text = &crate::ja::duration(text);", True)

# Choosing it.
edit("platform/src/util.rs", r"\Z", """
/// Whether Windows speaks Japanese, or at least writes dates that way.
pub fn japanese() -> bool {
    let mut name = [0u16; 85];
    unsafe {
        windows::Win32::Globalization::GetUserDefaultLocaleName(&mut name);
        windows::Win32::Globalization::GetUserDefaultUILanguage() & 0x3ff == 0x11 || (name[0], name[1]) == (b'j' as u16, b'a' as u16)
    }
}
""", True)
edit("shell/src/app.rs", r"^( *)Lang::En => ([^,\n]+),\n", r"\1Lang::En => \2,\n\1Lang::Ja => \2,\n", True)
edit("shell/src/app.rs", r"^(    pub fn look\(&mut self\) \{\n)", r"""\1        let ja = match self.st.cfg.general.language {
            Lang::Ja => true,
            Lang::Auto => util::japanese(),
            _ => false,
        };
        smooth_core::ja::set(ja);
        if smooth_compose::painter::set_japanese(ja) {
            // Forgets the typefaces of the other language.
            self.gfx.shared.set_family(&self.st.cfg.look.font);
        }
""", True)
edit("shell/src/views/settings.rs", r"(tr\(\"Automatic\"\) => Lang::Auto, )", r'\1"日本語" => Lang::Ja, ', True)
edit("shell/src/main.rs", r"^(fn main\(\) \{\n)", r"\1    smooth_core::ja::set(util::japanese());" + "\n", True)

# The shapes of characters that Chinese and Japanese share.
edit("compose/src/painter.rs", r'(CreateTextFormat\([^\n]*size, )w!\(""\)\)', r'\1if JAPANESE.load(std::sync::atomic::Ordering::Relaxed) { w!("ja-JP") } else { w!("") })', True)
edit("compose/src/painter.rs", r"\Z", """
static JAPANESE: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);
/// Which shapes shared Chinese and Japanese characters take. Returns whether that is a change.
pub fn set_japanese(on: bool) -> bool {
    JAPANESE.swap(on, std::sync::atomic::Ordering::Relaxed) != on
}
""", True)

# Updates come from where this version is made.
edit("core/src/release.rs", r'^(pub const REPO: &str = )"[^"]*";', rf'\1"{repo}";', True)
for file in ["core/src/release.rs", "core/tests/garbage.rs"]:
    edit(file, r"fursonek/smooth", repo, every=True)

# Single places.
edit("core/src/search.rs", r'^( *)("wiki"(?: \| "w")?) => \("Wikipedia", "https://en\.', r'\1\2 if crate::ja::on() => ("Wikipedia", "https://ja.wikipedia.org/w/index.php?search="),\n\1\2 => ("Wikipedia", "https://en.')
edit("core/src/search.rs", r'"co", "gov"', '"co", "jp", "gov"')
edit("shell/src/jobs.rs", r'^( *)(let url = format!\("https://geocoding-api)', r'\1let lang = if smooth_core::ja::on() { "ja" } else { lang };\n\1\2')
edit("shell/src/search.rs", r'\["timer", ', '["timer", "タイマー", ')
edit("shell/src/search.rs", r'format!\("\{\} \{\}", tr\("Search with"\), e\.name\(\)\)', 'smooth_core::ja::phrase(tr("Search with"), e.name())')
edit("shell/src/views/quick.rs", r'format!\("\{\} \{\}", (smooth_core::date::span\(m as i64 \* 60\)), tr\("left"\)\)', r'smooth_core::ja::phrase(&\1, tr("left"))')
edit("shell/src/views/bar.rs", r'&(format!\("\{\} \{\}", weekday_short\(day\.weekday\(\)\), day\.d\))', r'&if smooth_core::ja::on() { smooth_core::ja::short_date(day) } else { \1 }')
edit("shell/src/views/bar.rs", r'format!\("\{\} \{min\} min", tr\("in"\)\)', 'format!("{} {}", tr("in"), smooth_core::ja::mins(min))')
edit("shell/src/views/bar.rs", r'(\n        hello\.into\(\)\n    \})( else \{)', r'\1 else if smooth_core::ja::on() {' + "\n" + r'        format!("{hello}、{name}さん")' + "\n    }" + r'\2')
edit("shell/src/views/home.rs", r'&format!\("\{n\} min"\)', '&smooth_core::ja::mins(n)')
edit("shell/src/views/home.rs", r'format!\("\{\} \{n\} min", tr\("Timer"\)\)', 'format!("{} {}", tr("Timer"), smooth_core::ja::mins(n))')
edit("shell/src/views/home.rs", r'^(pub fn ago\(st: &State, utc: i64\) -> String \{\n    let s = [^\n]*;\n)', r'\1    if smooth_core::ja::on() {' + "\n        return smooth_core::ja::ago(s);\n    }\n")
edit("shell/src/views/home.rs", r'let title = (format!\("\{\} \{\}", month\(st\.day\.m\), st\.day\.y\));', r'let title = if smooth_core::ja::on() { smooth_core::ja::month_year(st.day) } else { \1 };')
edit("shell/src/views/home.rs", r'(g::RIGHT, )tr\("Later"\)', r'\1tr("Next")')
edit("shell/src/views/home.rs", r'(g::LEFT, )tr\("Earlier"\)', r'\1tr("Previous")')
edit("shell/src/views/settings.rs", r'"(24 h|12 h|4 s|6 s|10 s|20 s)" =>', r'smooth_core::ja::or("\1") =>', every=True)
edit("shell/src/render.rs", r'^( *)(let gfx = Gfx::new\(\)\?;\n)', r'\1smooth_core::ja::set(has("ja"));\n\1smooth_compose::painter::set_japanese(has("ja"));\n\1\2')

# What still has no translation is shown in English.
seen = set()
for f in (crates / "shell/src").rglob("*.rs"):
    seen |= set(re.findall(r'\btr\("((?:[^"\\]|\\.)*)"\)', f.read_text(encoding="utf-8")))
known = {l.split(" = ")[0] for l in (here / "ja.txt").read_text(encoding="utf-8").splitlines()}
missing = sorted(seen - known)
print(f"{len(missing)} texts without a translation")
for t in missing:
    print(f"::warning::not translated yet: {t}")
