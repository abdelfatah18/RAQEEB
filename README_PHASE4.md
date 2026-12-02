# Phase 4 - الذكاء الاصطناعي

انسخ المجلدات فوق مشروعك (backend -> backend ، frontend -> frontend). ملفات جديدة/معدّلة فقط.
لو عدّلت في core/settings.py بتاعك، قارنه (الإضافات: "ai" في INSTALLED_APPS + قسم AI في الآخر).

## تشغيل
    cd backend
    python manage.py makemigrations ai leads
    python manage.py migrate
    python manage.py test
    python manage.py runserver

## المفتاح
في .env حط:  ANTHROPIC_API_KEY=...   (من لوحة Anthropic Console)  ، والموديل الافتراضي claude-haiku-5-5 (رخيص وسريع).
من غير مفتاح: تقييم الـ leads بيشتغل بقواعد بسيطة (بدون تكلفة ولا حصة)، والباقي بيرجع 503 برسالة واضحة.

## الميزات
- تقييم Lead من 0 إلى 100 مع سبب (زرار ✨ في جدول الـ Leads)
- تلخيص أي Lead/Contact/Deal من ملاحظاته
- اقتراح الخطوة التالية في الصفقة + زرار "أنشئ مهمة"
- كتابة رسالة متابعة (إيميل/واتساب) بالعربي أو الإنجليزي
- حصة شهرية لكل خطة (طلبات AI): free 10 / pro 500 / business 5000 (غيّرها في billing/plans.py)، وتخطيها = 402

## ملاحظات مهمة
- بيانات العميل وملاحظاته بتتبعت لـ Anthropic عشان تتعالج. اذكر ده في سياسة الخصوصية بتاعتك.
- ملاحظات العميل بتتعامل كبيانات مش أوامر (حماية من prompt injection)، والرد بيرجع نص بس ومابينفذش أي إجراء لوحده.
- التكلفة: كل طلب بيتحسب على حسابك عند Anthropic، فخلّي حصص الخطط على قد هامش ربحك.
