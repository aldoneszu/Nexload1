# NexLoad — Video Downloader Platform
**Developer: @S_T_R_K_O**

---

## 📁 هيكل المشروع
```
nexload_site/
├── app.py                  ← الـ Backend (Flask)
├── requirements.txt        ← المكتبات
├── render.yaml             ← إعداد Render
├── Procfile                ← أمر التشغيل
└── templates/
    ├── index.html          ← الموقع الرئيسي
    ├── admin.html          ← لوحة الأدمن
    └── admin_login.html    ← صفحة الدخول
```

---

## 🚀 الرفع على Render (مجاني)

### الخطوة 1 — GitHub
1. افتح [github.com](https://github.com) وسجّل دخول
2. اضغط **New Repository** → اسمه `nexload`
3. ارفع كل الملفات فيه

### الخطوة 2 — Render
1. افتح [render.com](https://render.com) وسجّل بحساب GitHub
2. اضغط **New → Web Service**
3. اختار الـ repo بتاعك `nexload`
4. كل الإعدادات هتتملى تلقائي من `render.yaml`
5. اضغط **Deploy** ✅

### الخطوة 3 — جاهز!
- الموقع: `https://nexload.onrender.com`
- الأدمن: `https://nexload.onrender.com/admin`

---

## 🔐 الأدمن
- **الرابط:** `/admin`
- **الباسورد:** غيّره في `app.py` السطر ده:
```python
ADMIN_PASSWORD_HASH = hashlib.sha256("باسوردك_الجديد".encode()).hexdigest()
```

---

## ⚠️ تنبيه مهم
غيّر الباسورد في الكود قبل الرفع على GitHub
لأن الـ repo ممكن يكون public
