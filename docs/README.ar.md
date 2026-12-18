# Server-simulator-MC: دليل الاستخدام بالعربية

محاكي خادم Minecraft يعمل داخل GitHub Actions. يشغّل Paper مع Skript والإضافات، ليتأكد من أن سكربتاتك تُحمَّل بدون أن تحتاج خادماً خاصاً.

**اللغة:** العربية (هذا الملف). النسخة الإنجليزية: [README.md](../README.md).

## البدء السريع

أنشئ ملف `.github/workflows/sim.yml` في مستودعك:

```yaml
name: Skript server simulation
on: [push]
jobs:
  sim:
    uses: Ahmadzero4356/Server-simulator-MC/.github/workflows/sim.yml@main
    with:
      paper_version: "26.3"                 # يجب أن يكون >= api-version للإضافات
      script_groups: "Core boot,claim (GriefPrevention),item admin"
    permissions:
      contents: write                       # فقط إذا أردت نشر السجلات في فرع ci-logs
```

- `paper_version`: إصدار Paper. الافتراضي `26.3`.
- `script_groups`: أسماء المجلدات التي فيها ملفات `.sk` مفصولة بفاصلة.
- `sim_read_token` (اختياري): توكن للقراءة فقط إذا لم يتمكن المستدعي من قراءة هذا المستودع.

طلبات الدمج من الـ forks تحصل على توكن للقراءة فقط، ولا تستطيع نشر السجلات.

## ماذا يفحص المحاكي

1. يشغّل Paper مع الإضافات، ويحمّل Skript سكربتاتك ويبلّغ عن أخطاء `Can't understand`.
2. يشغّل عبر RCON أوامر من قائمة السماح في ملف السيناريو. يفشل الفحص إذا غاب نص `expect`.
3. بوت اختياري ينضم إلى الخادم (`continue-on-error`). لا يُعتمد عليه كفحص موثوق مع الإصدار الحالي.

## ملف السيناريو

ضع ملف `sim-scenario.json` في مجلد السكربتات:

```json
{"steps": [
  {"cmd": "plugins", "expect": "GriefPrevention"},
  {"cmd": "skript reload all"}
]}
```

- تُنفَّذ الأوامر المسموحة فقط: `plugins` و`list` و`version` و`tps` و`skript ...` و`adminaction ...`. قائمة السماح في `tools/sim/scenario.py`، ولا يستطيع المستدعي توسيعها.
- الحدود: 50 خطوة، و200 حرف لكل أمر، وسطر واحد لكل أمر.
- `expect` نص اختياري يجب أن يظهر في مخرجات الأمر.
- النتائج تُكتب في `scenario-report.json`، وأي `expect` فاشل يُفشل المهمة.

## الملفات المرفقة والتحميلات

- **GriefPrevention** مرفق في `server-assets/` بترخيص GPL-3.0. راجع `server-assets/README.md`.
- **Paper وSkript وPlaceholderAPI وAuraSkills** تُحمَّل أثناء التشغيل. كل ملف يُتحقق منه بـ SHA-256، والتحميل مقصور على قائمة نطاقات مسموحة.
- قوائم الإصدارات في `tools/sim/default-versions.json`.

## الحدود (مهم قبل الاعتماد عليه)

- **لا يختبر** حركة اللاعبين ولا أوامر اللاعبين، لأن الأوامر تُنفَّذ كـ console.
- البوت يحتاج مكتبة بروتوكول تدعم إصدار Paper. تحقق قبل الاعتماد عليه.
- النتائج تثبت أن السكربتات تُحمَّل وأن الأوامر المختبرة تستجيب. **لا** تقيس الأداء ولا تثبت خلو السكربت من الأخطاء.

## بنية المستودع

| المسار | الغرض |
|---|---|
| `.github/workflows/sim.yml` | الـ workflow القابل لإعادة الاستخدام |
| `tools/sim/` | سكربتات Python (جلب الإصدارات، RCON، السيناريو، فحص السجل) والبوت |
| `server-assets/` | ملف GriefPrevention وترخيصه GPL-3.0 |
| `docs/` | السياق وملاحظات التقدم ودليل العربية |

## المساهمة

افتح issue أو pull request. التغييرات على `main` تمر عبر pull request.

## الترخيص

- كود المحاكي: MIT. راجع [LICENSE](../LICENSE).
- GriefPrevention: GPL-3.0. راجع [NOTICE](../NOTICE) ومجلد `server-assets/`.

هذا توضيح عام للاستخدام وليس استشارة قانونية.
