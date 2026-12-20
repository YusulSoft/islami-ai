# Instagram otomatik paylaşım kurulumu (bir kerelik, ~15 dk)
Kural: Depo PUBLIC olmalı (Instagram videoyu açık bir adresten indirir).

1. Instagram: islami.ai hesabı > Ayarlar > Hesap türü > **Profesyonel hesaba geç** (Oluşturucu uygundur).
2. developers.facebook.com > **Uygulamalarım > Uygulama oluştur** > kullanım türü "Diğer" > tür **Business**.
3. Uygulamaya **"Instagram" ürününü ekle > "API setup with Instagram login"**.
4. Aynı sayfada **"Instagram hesabı ekle"** ile islami.ai hesabını bağla (uygulama geliştirme modunda, senin hesabınla çalışır, uygulama incelemesi gerekmez).
5. Aynı sayfada **"Generate token"** > islami.ai için token üret (izinler: instagram_business_basic, instagram_business_content_publish). Token'ı kopyala.
6. GitHub deposu > Settings > Secrets and variables > Actions:
   - Secret: `INSTAGRAM_ACCESS_TOKEN` = kopyaladığın token (sadece GitHub'a yapıştır, bana yazma)
   - Variable: `AUTO_POST` = `true`
7. Actions > "Günlük video" > Run workflow ile dene.
Not: Token 60 gün geçerli; script her çalışmada yeniler. Token değişirse loglarda "UYARI" görürsün.
