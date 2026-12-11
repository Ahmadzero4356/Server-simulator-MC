# سياق مشروع محاكي السيرفر (Server-simulator-MC)

## الحالة
- المحاكي: Ahmadzero4356/Server-simulator-MC، فرع main، آخر commit 4101ede. **خاص**. إعداد Actions > Access مفتوح لمستودعات الحساب، ويجب إغلاقه بعد انتهاء المحاكاة.
- مستودع الاختبار: Ahmadzero4356/Groups-Scripts-MC، فرع feat/rcon-checks، فيه sim-caller.yml وsim-scenario.json.
- سر في Groups: SIM_READ_TOKEN (توكن قراءة للمحاكي الخاص).

## ما يعمل (مختبر في CI)
- استدعاء sim.yml من مستودع آخر عبر workflow_call، مع تمرير السر.
- تحميل Paper 26.3 build 273 وSkript 2.17.2 وPlaceholderAPI 2.12.3 وAuraSkills 2.4.0 مع تحقق SHA-256.
- تشغيل السيرفر، وفحص RCON، وفحص السجل، ونشر السجلات إلى فرع ci-logs من job منفصل.
- سيناريو المالك: tools/sim/scenario.py يرسل أوامر allowlist عبر RCON (plugins, list, version, tps, skript , adminaction ). حدود: 50 خطوة، 200 حرف، سطر واحد. النتيجة: scenario-report.json. نجح الاختبار 3/3.

## ما لم يُختبر
- رفض أمر غير مسموح في CI (تحقق محلي فقط).
- فشل expect في CI.
- سكربتات معطوبة، سيناريو فارغ، تجاوز الحد.
- البوت لا يتصل بـ 26.3 (continue-on-error).

## قرارات
- حركة اللاعب: الخيار 1 الآن (سيناريو داخل Skript)، الخيار 2 لاحقاً عند دعم المكتبة لـ 26.3، الخيار 3 مستقبلاً.
- الترخيص المقترح: MIT للكود، GPL-3.0 لملف GriefPrevention. لم يُؤكَّد بعد.
- نشر المحاكي عام: بعد فصل الوصول وإكمال المراجعة.
- المطلوب بعد ذلك: تشغيل الوكلاء لاختبار الحالات غير المختبرة أعلاه.

## بنود مفتوحة
- إغلاق إعداد Actions Access.
- مراجعة الترخيص مع المستخدم.
- نشر المحاكي عام.
