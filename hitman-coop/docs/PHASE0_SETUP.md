# المرحلة 0: التجهيز (2026-12-01)

## ملاحظة مهمة
الحزمتين انثبتتا على **مستوى المستخدم** (`~/.claude/`) داخل حاوية الجلسة السحابية، وهذي الحاوية مؤقتة.
في جلسة جديدة أو على جهازك لازم تعيد التثبيت:
```
/plugin marketplace add rehan-remade/universal-modder
/plugin install universal-modder@universal-modder
npx skills@latest add chrislacey89/skills --skill '*' --agent claude-code --global -y
```

## 1) Universal Modder (plugin: universal-modder@universal-modder)
Skills:
- game-recon: يعرف كيف تنعدّل لعبة معينة (المحرك، النسخة، المكان) قبل أي كود.
- reverse-engineering: قراءة كود اللعبة (ILSpy, Cpp2IL, native) عشان نعرف وين نسوي hooks.
- game-research-websearch: بحث في الويب مع الأرشيف.
- mod-any-game / port-a-mod / mashup-mods: بناء أو نقل مود.
- game-automation: تشغيل اللعبة والتحكم فيها لاختبار المود.
- publish-mod: تجهيز ونشر المود (بدون ملفات اللعبة).
- share-field-notes, showcase-video, asset-pipeline, fal-assets, blitz3d-decomp: جانبية.
Agents: mod-orchestrator (المشرف)، mod-game-worker (الوحيد اللي يلمس اللعبة)، mod-offline-worker (بحث بدون اللعبة).

## 2) Skill Kit (chrislacey89/skills)
سير العمل: shape ← research ← write-a-prd ← prd-to-issues ← execute (+ tdd) ← pre-merge ← compound ← closeout.
مساعدة: prototype, design-an-interface, api-design-review, qa, triage-issue, correct-course, handoff, help,
mermaid, visual-recap, walk-commits, request-refactor-plan, improve-codebase-architecture, ubiquitous-language,
git-guardrails-claude-code, setup-pre-commit, init-pipeline, setup-ralph-loop, ts-audit وغيرها.

## الأقرب لمراحل المشروع
| المرحلة | المهارات |
|---|---|
| 1 بحث | research, game-recon, reverse-engineering, game-research-websearch |
| 2 معمارية | design-an-interface, mermaid, write-a-prd |
| 3 نطاق MVP | prd-to-issues |
| 4 تنفيذ | execute, tdd, game-automation (على جهاز فيه اللعبة) |
| 5 QA | qa, pre-merge |

## حدود معروفة
- هذي الحاوية Linux بدون HITMAN وبدون GPU: أي تشغيل أو اختبار داخل اللعبة لازم يصير على جهاز Windows فيه اللعبة.
- ما انكتب أي كود في هذي المرحلة.
