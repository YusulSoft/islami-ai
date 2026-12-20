# islami.ai otomasyonu
- `content.json`: içerik havuzu. `kaynak` alanı sadece iç kayıt içindir, videoya/açıklamaya yazılmaz.
  `dogrulandi: true` olmayan içerik üretilmez.
- `build_video.py <id>`: tek içerikten 9:16 MP4 + açıklama (.txt).
- `run_today.py`: bugünün içeriklerini üretir. GitHub Actions her gün 08:00'de çalıştırır.
- `assets/music/`: telifsiz `.mp3` parçaları buraya koy (lisansını kaydet). Yoksa müziksiz çıkar.
- Çıktı: Actions > çalıştırma > Artifacts (videoyu indirip Instagram'a yüklersin).
