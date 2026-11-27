# الـ Sub-Agents (4 ملفات)
| الملف | النموذج | الدور |
|---|---|---|
| art-director.md | Opus | الهوية والمراجعة النهائية (قرار نهائي) |
| scriptwriter.md | Sonnet | السكريبت وأوامر الصور والفيديو |
| planner.md | Sonnet | التوقيتات وجدول الإنتاج |
| asset-clerk.md | Haiku | تصنيف الملفات والتحقق من القواعد |

## التركيب
انسخ الملفات الأربعة لفولدر `.claude/agents/` جوه مشروع الريبو (أو في `~/.claude/agents/` لو عايزها متاحة لكل المشاريع)، وبعدين أعد تشغيل Claude Code.

## قواعد التوجيه
- هوية أو حركة أو جودة نهائية → art-director (Opus).
- كتابة وتخطيط → scriptwriter / planner (Sonnet).
- تصنيف وفحص قواعد → asset-clerk (Haiku).
- كل مخرج Sonnet أو Haiku يمر على art-director قبل الاعتماد.
