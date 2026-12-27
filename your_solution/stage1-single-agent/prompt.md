# שלב 1: הסוכן היחיד

## כלי ומודל
Claude Code, ‏subagent יחיד, Claude Sonnet.

## הפרומפט המלא
(להרצה על s3 הוחלף `s2` ב-`s3`.)

```
אתה סוכן נסיעות. קרא את הקבצים בתיקייה /home/claude/stage1 (activities.json, hotels.json, transport.json, rules.json, example_trip_plan.json ו-s2.json) ותכנן את הטיול של התרחיש s2: טיסות, לינה, מסלול יומי ותקציב. החזר בתשובתך רק את ה-JSON של התוכנית, בפורמט של הדוגמה. השתמש רק בכלי Read. אל תריץ קוד, אל תכתוב קבצים ואל תקרא קבצים אחרים.
```

## תרחישים
s2 ו-s3. הפלטים: `trip_plan_s2.json`, ‏`trip_plan_s3.json` (התוכן של תשובת הסוכן, שנשמר לקובץ).
