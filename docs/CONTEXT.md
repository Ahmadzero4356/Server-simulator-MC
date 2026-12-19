# سياق العمل: محاكي سيرفر Minecraft (Server-simulator-MC)

الغرض من هذا الملف: أن تبدأ أي جلسة جديدة العمل مباشرة دون إعادة الاستكشاف. كل ما هو مكتوب هنا تحقق منه فعلياً، وما هو غير مؤكد مُعلَّم صراحة.

## 1. الهدف
محاكي CI يشغّل سيرفر Paper حقيقياً مع Skript والإضافات، ويحمّل سكربتات مستودع مستدعٍ (مثل Groups-Scripts-MC)، ويرسل أوامر RCON، ويفحص السجل. يهدف إلى اختبار السكربتات والإضافات قبل الإصدار.

## 2. المستودعات والفروع
| المستودع | الدور | الحالة |
|---|---|---|
| Ahmadzero4356/Server-simulator-MC | المحاكي (reusable workflow) | **خاص**، فرع `main` |
| Ahmadzero4356/Groups-Scripts-MC | مستودع الاختبار المستدعي | فرع `feat/rcon-checks` فيه `sim-caller.yml` و`sim-scenario.json` |

- ملاحظة عن الرابط: `git remote` لـ Server-simulator-MC يجب أن يكون `https://github.com/Ahmadzero4356/Server-simulator-MC.git` (الاسم بحرف كبير). الرابط بحرف صغير يعيد التوجيه ويُظهر تحذير "repository moved".
- قبل أي دفع: `git ls-remote origin main`. لا force push. التغيير على `main` عبر PR فقط بحسب قواعد المشروع.

## 3. الملفات الأساسية
- `.github/workflows/sim.yml`: الـ workflow. مدخلاته: `paper_version` (افتراضي `26.3`)، و`script_groups` (افتراضي `Core boot,claim (GriefPrevention),item admin`)، وسر اختياري `sim_read_token`.
  - المهمة `simulate`: صلاحيتها `contents: read`.
  - المهمة `publish-logs`: `needs: simulate`، صلاحيتها `contents: write`، تدفع السجلات إلى فرع `ci-logs`.
- `tools/sim/rcon.py`: عميل RCON بمكتبة قياسية. دالتا `_packet` و`_read` تُستعملان من `scenario.py`.
- `tools/sim/scenario.py`: مُشغِّل سيناريو المالك. قائمة السماح في أعلى الملف: `ALLOWED_PREFIXES = ("plugins", "list", "version", "tps", "skript ", "adminaction ")`. الحدود: `MAX_STEPS = 50`، `MAX_CMD_LEN = 200`، سطر واحد، بلا أحرف تحكم. النتيجة في `scenario-report.json`.
- `tools/sim/example-scenario.json`: مثال.
- `tools/sim/check_log.py`: فحص سجل السيرفر بحثاً عن استثناءات Skript.
- `tools/sim/bot.js` + `package.json`: بوت mineflayer. **لا يتصل بـ 26.3** (لا توجد مكتبة تدعم البروتوكول)، وخطوته `continue-on-error`.
- `server-assets/GriefPrevention.jar` + `server-assets/README.md` + `server-assets/LICENSE-GPL-3.0.txt`.
- `LICENSE` (MIT لكود المحاكي) و`README.md`.
- `docs/CONTEXT.md`: هذا الملف.

## 4. تثبيت الإصدارات الحالي (مؤكد من تشغيل CI)
في خطوة "Download pinned Paper, Skript and add-ons" داخل `sim.yml`، تُحمَّل الملفات بـ `fetch URL SHA256 DEST`، وتفشل المهمة عند عدم التطابق:

| الملف | المصدر | SHA-256 |
|---|---|---|
| Paper 26.3 build 273 | `https://fill-data.papermc.io/v1/objects/2279e4e0.../paper-26.3-273.jar` | `2279e4e07120679c8847eee24565b37494b8189b7fd9f33767a3757f2f041364` |
| Skript 2.17.2 | `github.com/SkriptLang/Skript/releases/download/2.17.2/Skript-2.17.2.jar` | `046d28f809b1d8834dad34ea91d727e4b25e8a2b587cbb9c80bd98482659866a` |
| PlaceholderAPI 2.12.3 | `github.com/PlaceholderAPI/PlaceholderAPI/releases/download/2.12.3/PlaceholderAPI-2.12.3.jar` | `fde03259f5af6938f3c33eeb4d814000a1adabf1d2304ce14970be81f609a437` |
| AuraSkills 2.4.0 | `github.com/Archy-X/AuraSkills/releases/download/2.4.0/AuraSkills-2.4.0.jar` | `de54cbd2e33d65e8b1704751ae4121ed2f5b466ba89c63a1aadf3a3e629d6a40` |
| GriefPrevention 16.18.8 | `server-assets/GriefPrevention.jar` في المستودع (GPL-3.0) | `83d199575808ddbab49de36990b99ed1e5549a8c4e844a9906ac30e90fe51701` |

- Paper مثبّت لـ `26.3` فقط. أي إصدار آخر يفشل بـ "no pinned Paper checksum". إضافة إصدار جديد تعني تنزيله وحساب `sha256sum` وتحديث الـ `case`.
- الإصدار الحالي لـ Paper مطلوب لأن GriefPrevention 16.18.8 يحتاج `api-version 26.3`. Paper 1.21.5 يرفضه بـ "Unsupported API version 26.3".
- Minecraft 26.x يتطلب **Java 25**: `setup-java` مضبوط على `"25"`.

## 5. سيناريو المالك
- الملف في مستودع المستدعي: `sim-scenario.json`، صيغته: `{"steps":[{"cmd":"plugins","expect":"GriefPrevention"}]}`.
- خطوة `Owner scenario` تعمل فقط إذا وُجد الملف (`if: hashFiles(...)`).
- اختبار CI الأخير (مؤكد): 3 خطوات، `[PASS]` لكلها، و`scenario: all expectations met`.

## 6. اختبار الاستدعاء (مؤكد)
- الـ caller يستدعي: `uses: Ahmadzero4356/Server-simulator-MC/.github/workflows/sim.yml@main` ويمرر `secrets: sim_read_token: ${{ secrets.SIM_READ_TOKEN }}`.
- كان الفشل الأول "workflow file issue" بلا jobs، والسبب إعداد الوصول الخاص بالمستودع.
- إعداد Settings > Actions > General > Access في Server-simulator-MC **كان مفتوحاً مؤقتاً** لمستودعات الحساب، ولم أتحقق بعد من إغلاقه.
- الفشل الثاني كان `Not Found` عند checkout للمحاكي بتوكن Groups، وأُصلح بالسر `SIM_READ_TOKEN` (توكن Fine-grained، قراءة فقط، على مستودع المحاكي).
- آخر تشغيل ناجح للمستدعي على feat/rcon-checks: `sim / simulate: success` و`sim / publish-logs: success`.

## 7. أسئلة وقرارات مفتوحة
- **الترخيص:** MIT للكود مقترح، وGPL-3.0 لملف GriefPrevention. **لم يؤكد المالك الترخيص بعد.**
- **النشر العام:** لم يحدث. المستودع خاص. يجب أولاً إغلاق Actions Access، ثم تأكيد الترخيص، ثم إكمال الاختبارات أدناه.
- **حركة اللاعب:** المرحلة 1 (سيناريو داخل Skript) مطبّقة. المرحلة 2 (مكتبة بروتوكول تدعم 26.3) معلّقة. المرحلة 3 (عميل مخصص) مستقبلية.
- **تغيير الإصدارات:** مطلوب من المالك نظام يحدد Paper والإضافات من ملف في مستودع المستدعي (غير منفذ بعد). الخطة المقترحة: `sim-versions.json` يحمل URL وSHA-256 لكل ملف، يتحقق منه المحاكي، ويرفض أي إصدار بلا checksum.

## 8. الاختبارات غير المنفذة في CI (مؤكد أنها غير مختبرة)
1. رفض أمر غير مسموح داخل CI (التحقق من قائمة السماح تم محلياً فقط).
2. فشل `expect` داخل CI.
3. سيناريو فارغ، أو تجاوز `MAX_STEPS`، أو `MAX_CMD_LEN`.
4. سكربت Skript معطوب، ورؤية `[Skript]` errors في السجل.
5. تفعيل كل مسار من مسارات الفشل داخل `sim.yml` (مثل `script_groups` بقيمة `..`).

## 9. قواعد عملية (من أخطاء حدثت فعلاً)
- `permission: none` في Skript يُقرأ كصلاحية حرفية، فيعطّل الأمر. أزله.
- الوسيط باسم `player` يحجب المُرسِل. استخدم اسماً آخر.
- `source` كلمة محجوزة في Skript.
- `{}` كقيمة لا يُقبل في Skript. ولا يُفهم `virtual chest` بالصيغة المستعملة.
- `broadcast_console` غير صالح: استعمل `send ... to console`.
- في GitHub Actions: `workflow_call` يُقرأ من الـ callee، و`job_workflow_sha` للـ checkout المرجعي.
- لا تضع `${{ github.token }}` داخل `run`. استعمل `env`.
- إخفاء الأسرار المولّدة: `echo "::add-mask::$VALUE"` قبل أي طباعة.

## 10. الأوامر المفيدة
```bash
# عرض آخر تشغيل وخطواته
gh run list -R Ahmadzero4356/Groups-Scripts-MC -b feat/rcon-checks -L 1
gh api repos/Ahmadzero4356/Groups-Scripts-MC/actions/runs/<ID>/jobs
gh run view <ID> -R Ahmadzero4356/Groups-Scripts-MC --log-failed

# تشغيل المحاكي يدوياً على main (بلا سكربتات مستدعٍ فيفشل عند النسخ، وهذا متوقع)
gh api -X POST repos/Ahmadzero4356/Server-simulator-MC/actions/workflows/sim.yml/dispatches -f ref=main -F 'inputs[paper_version]=26.3'

# تشغيل اختبار فارغ لعميل RCON محلياً
python3 -I tools/sim/rcon.py "$RCON_PASSWORD" "plugins"
```

## 11. قيود بيئة الجلسة (مؤكدة)
- `gh api` إلى مسارات Actions الإعدادية مرفوض عبر الـ proxy (`Access to this GitHub Actions path is not permitted`).
- واجهة `fill.papermc.io` تُرجع 403 من هذه البيئة. لا تعتمد عليها للتنزيل أو التحقق. Paper يُنزَّل داخل CI فقط.
- `releases/latest` لإضافات الطرف الثالث تُرجع 403 عبر GitHub API من هذه البيئة. استعمل tags عبر `git ls-remote --tags` بدلاً منها.

## 12. الخطوة التالية المقترحة
1. تنفيذ `sim-versions.json` (نظام تحديد الإصدارات مع checksums).
2. اختبار الحالات غير المنفذة في CI (القسم 8).
3. إغلاق Actions Access في Server-simulator-MC.
4. تأكيد الترخيص مع المالك.
5. تثبيت tag لإصدار المحاكي للمستدعين، ثم النشر العام عبر PR.

## الحالة الفعلية (2026-12-19)

- main: `sim.yml` (workflow قابل لإعادة الاستخدام)، `selftest.yml` ناجح، 38 اختبار وحدة.
- الإصدار `v0.1.0` (الوسم على `63549c1`) منشور على GitHub، ويحتوي 30 اختبار وحدة و`upload/download-artifact` من الإصدار v4.
- تشغيل كامل ناجح من `Groups-Scripts-MC` على `skripts-development` باستخدام `sim.yml@v0.1.0` (run 50531267165): تحميل Paper، والخادم، والسكربتات، والسيناريو، ونشر السجلات.
- على main (PR #16) رُفعت الـ actions إلى `upload-artifact` v7 و`download-artifact` v8، ولم يُشغَّل بعد تشغيل كامل يثبت هذه النسخ.
- خطوة `move` الاختيارية مدمجة على main (PR #17)، وليست في الوسم `v0.1.0`. لا يوجد عميل بروتوكول مدعوم لـ Paper 26.3، فينفَّذ `fallback` بدلاً من الحركة.
- كل الإجراءات في `sim.yml` مثبتة بـ SHA، وDependabot مفعّل لها.
- غير مُختبر: البوت (`bot.js`، `continue-on-error`)، وحركة اللاعب الحقيقية، ونسخ v7/v8 على main.
- الأمن: راجع `docs/SECURITY.md`.
