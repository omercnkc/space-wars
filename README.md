# Space Wars – El Hareketiyle Oynanan Uzay Savunması

Pygame tabanlı bu mini arcade oyunu, MediaPipe ile el izleme kullanarak uzay gemisini web kameranız üzerinden kontrol etmenizi sağlıyor. Arka plan, mermi ve gemi görselleri yerleşik; kamera görüntüsü oyuna bindiriliyor.

## Özellikler
- Web kamerasıyla aynalı kontrol: Elinizi sağa kaydırdığınızda gemi sola gider (ayna etkisi), sola kaydırdığınızda sağa gider.
- Yumruk (tüm parmaklar bükülü) algılandığında ateş etme; otomatik mermi havuzları performansı korur.
- Sürekli oluşan düşman dalgaları, düşman mermileri ve skor takibi.
- Oyun bitti ekranı: `Y`/`Enter`/`Space` yeniden başlatır, `N`/`Esc` çıkar.
- Dahili arka plan, sprite temizleme ve kamera beslemesi overlay olarak ekranda.

## Gereksinimler
- Python 3.10+ (OpenCV, MediaPipe ve Pygame desteği için).
- Web kamerası (varsayılan olarak cihaz `index=0` kullanılır).
- Bağımlılıklar: `pygame`, `opencv-python`, `mediapipe`, `numpy` (`requirements.ttxt` içinde).

## Kurulum ve Çalıştırma
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.ttxt
python main.py
```

## Oynanış ve Kontroller
- Kamerada elinizin yatay konumuna göre hareket edin; ayna etkisi nedeniyle elinizi sağa taşıdığınızda gemi sola, sola taşıdığınızda gemi sağa gider. Merkeze yakın durmak gemiyi yavaşlatır/durdurur.
- Yumruk yaptığınızda ateş edersiniz. (Şu an özel atış jesti tanımlı değil.)
- Oyun bitti ekranında `Y`/`Enter`/`Space` yeniden başlatır; `N`/`Esc` oyunu kapatır.
- Kamera beslemesi sol üstte küçük pencere olarak görünür; el iskeleti çizimleri üzerinde yer alır.

## Proje Yapısı
- `main.py`: Uygulama girişi, oyun döngüsünü başlatır.
- `game/game_loop.py`: Pygame döngüsü, skor/ekran çizimi, mermi ve çarpışma yönetimi.
- `game/player.py`, `game/enemy.py`, `game/bullet.py`: Oyuncu, düşman ve mermi davranışları.
- `game/input.py`: MediaPipe sonuçlarını hareket/aksiyon sinyallerine çevirir.
- `game/assets.py`: Sprite yükleme, arka plan temizleme ve maskeleme yardımcıları.
- `camera/camera.py`, `camera/hand_detector.py`: Kamera akışını iş parçacığında okur, MediaPipe modeli (`hand_landmarker.task`) ile el tespiti yapar; model yoksa otomatik indirir.
- `assets/`: Arka plan, gemi ve düşman görselleri; `sounds/` için yer ayrılmıştır.
- `requirements.ttxt`: Python bağımlılık listesi.

## İpuçları ve Sorun Giderme
- Kamera açılmıyorsa `camera/camera.py` içindeki `Camera(index=0)` değerini doğru cihaz indeksine göre değiştirin.
- Performans düşerse kamera çözünürlüğünü `Camera` kurucusundaki `width`/`height` parametreleriyle küçültün veya `game/settings.py` içindeki `FPS` değerini düşürün.
- Arka plan veya gemi görselleri bozuk görünürse ilgili PNG'lerin alfa kanalı olduğundan emin olun; kod şeffaf olmayan arka planları temizlemek için maskeleme uyguluyor.
- MediaPipe modelini otomatik indirmek için ilk çalıştırmada internet gerekir; model indirildikten sonra çevrimdışı çalışır.
