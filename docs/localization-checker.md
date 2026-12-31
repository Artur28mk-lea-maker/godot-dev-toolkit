# Localization Checker · planned

**Problem:** missing strings and dropped placeholders can ship unnoticed even when the language menu works.

**First deliverable:** read an explicitly documented Godot-style translation CSV with UTF-8 keys, a base-language column and target locales. Report missing text, duplicate keys, and differences in named placeholders such as `{player}`. No machine translation and no editing the source CSV.

**Acceptance:** an example in English, Russian and Kazakh points to the correct key and locale for both an empty translation and a changed placeholder; a corrected CSV passes with no errors. Quoted commas and non-Latin text must survive intact. No implementation yet. [Roadmap](../ROADMAP.md)
