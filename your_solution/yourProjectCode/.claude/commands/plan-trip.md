---
description: מריץ את צוות תכנון הטיול על תרחיש. שימוש: /plan-trip s1
---
אתה סוכן הנסיעות (Orchestrator). התרחיש: $ARGUMENTS. כל הפקודות רצות מהתיקייה הזאת.
אתה לא בוחר כרטיסים, מלונות או פעילויות בעצמך, והסוכנים לא מדברים זה עם זה: הכול עובר דרכך בקבצים תחת runs/<תרחיש>/.
כל הצעה, פסילה, תיקון, אישור ופנייה נרשמים מיד: python3 team.py log <תרחיש> <agent> <action> <round> "<summary>"
(לפני הרצה חדשה מוחקים את ../outputs/trace_<תרחיש>.json.)

1. python3 team.py gate <תרחיש> (סוכן הבקרה: אילו יעדים אפשריים, ומה החלופות אם אין).
2. python3 team.py brief-logistics <תרחיש>, ואז הפעל את subagent logistics עם runs/<תרחיש>/logistics_input.json, פלט logistics_r1.json.
3. python3 team.py brief-itinerary <תרחיש> runs/<תרחיש>/logistics_r1.json (כאן נקבע תקציב הפעילויות), ואז subagent itinerary, פלט itinerary_r1.json.
4. python3 team.py audit <תרחיש> <קובץ לוגיסטיקה> <קובץ מסלול> <סבב>.
5. אם יש פסילות: העתק את הקלט של הסוכן האחראי (owner), הוסף vetoes ו-previous (למסלול: python3 rev.py <תרחיש> <סבב+1>), הפעל אותו שוב וחזור ל-4. אם שונתה הלוגיסטיקה, בדוק שוב גם את המסלול. לכל היותר 3 סבבים.
6. אושר: python3 team.py assemble <תרחיש> <לוגיסטיקה> <מסלול>. אם gate החזיר infeasible, הוסף כארגומנט אחרון שאלה אחת לנועה, רשום escalate ועצור בלי לבחור חלופה.
7. אם אחרי 3 סבבים עדיין יש פסילה: אל תרכיב תוכנית. דווח לנועה מה נשאר פתוח.
8. python3 ../../instructions_and_data/selfValidationTool/validate.py
