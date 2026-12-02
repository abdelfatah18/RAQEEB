# Phase 3 - الاشتراكات والدفع (Paymob) + حدود الخطط

انسخ المجلدات فوق مشروعك (backend -> back-end ، frontend -> frontend). ملفات جديدة/معدّلة فقط،
ومفيش مسح لأي migrations عندك. لو عدّلت في core/settings.py بتاعك، قارنه بدل ما تستبدله
(الإضافات في الآخر تحت "Billing" + "billing" في INSTALLED_APPS).

## تشغيل
    cd back-end
    pip install -r requirements.txt
    python manage.py makemigrations billing
    python manage.py migrate
    python manage.py test
    python manage.py runserver

    cd frontend
    npm run dev          # صفحة جديدة: /billing

## وضع التجربة (بدون Paymob)
لو DEBUG=True ومفاتيح Paymob فاضية في .env، الدفع بيبقى "وهمي": ترقية ثم "محاكاة نجاح الدفع".
الوضع ده بيقفل لوحده في الإنتاج (DEBUG=False) أو أول ما تحط المفاتيح.

## الخطط (أرقام مبدئية - غيّرها في billing/plans.py)
| الخطة | السعر/شهر | مستخدمين | Leads | Contacts | Deals |
|---|---|---|---|---|---|
| free | 0 | 2 | 50 | 50 | 25 |
| pro | 499 جنيه | 10 | 5000 | 5000 | 2000 |
| business | 1499 جنيه | 50 | بلا حد | بلا حد | بلا حد |
تخطي الحد = رد 402 برسالة ترقية. لما الاشتراك ينتهي الداتا بتفضل بس الإضافة بتتقفل (بترجع free).

## ربط Paymob الحقيقي
1. من لوحة Paymob (Test mode) خد: Secret Key و Public Key و HMAC Secret و Integration ID (كروت).
2. حطهم في .env (PAYMOB_*) وحط PUBLIC_API_URL = رابط عام للسيرفر (ngrok في التجربة).
3. في لوحة Paymob اضبط Transaction Processed callback على:  <PUBLIC_API_URL>/api/billing/paymob/webhook/
4. جرّب دفعة Test بكارت اختبار وتأكد إن الخطة اتفعّلت.

**لازم تتأكد بنفسك في Test mode قبل أي دفع حقيقي:**
- الـ HMAC: الكود بيستخدم ترتيب الـ 20 حقل الموثّق من Paymob، لكن ما اتجرّبش على توقيع حقيقي.
- ربط الدفعة بالـ webhook بيعتمد على إن `special_reference` بيرجع في `obj.order.merchant_order_id`.
- هيدر الطلب `Authorization: Token <secret>` وعنوان `/v1/intention/`.
أي اختلاف = تعديل في ملف واحد: billing/paymob.py
