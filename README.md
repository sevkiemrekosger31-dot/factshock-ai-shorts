# FactShock AI Shorts

Bilgi videolarını mevcut konu döngüsünden seçer. Senaryo, ses, görseller, hareket ve altyazı kontrolleri tamamlanınca konu ve yayın penceresi önce Git’e kaydedilir. Yalnızca başarılı bir kayıt YouTube yüklemesine izin verir.

## Otomatik yayın

Aktif iş akışı [`factshock.yml`](.github/workflows/factshock.yml). Zamanlar kontrol ve başlangıç hedefleridir. GitHub gecikmesi ve işleme süresi yayını geciktirebilir.

| Hedef (UTC) | Yayın hedefi (Türkiye) | Hazırlık ve yedek kontrol (Türkiye) |
| --- | --- | --- |
| 15:00 | 18:00 | 12:13, 15:43, 18:13 |
| 23:00 | 02:00 +1 | 20:49, 23:44, 02:13 +1 |

+1 ertesi gündür. Erken biten video gizli yüklenir. YouTube hedef saati doğrularsa kayıt `scheduled` olur. İş hedef saatten sonra başlarsa yalnızca kendi yayın aralığı içinde paylaşabilir. Yedek kontroller, önceki kontrollerde üretim başlamamışsa devreye girer. Geçmiş bir yayın saati bir sonraki aralığa taşınmaz.

## Anlatım ve hareket

İlk karedeki kısa soruyu ikinci sahnede somut bir ayrıntıyla yanıtlayın. Üçüncü ve yedinci sahneler iki görüntüyü karşılaştırır. Beşinci sahnenin çizimi ve senaryo talimatı aynı konunun `topics.json` içindeki `cue` alanını kullanır. Son sahne açılıştaki görüntüye döner.

Titan, mürekkep balığı, Washington Anıtı, gazoz, tüylerin diken diken olması ve Ölüm Vadisi’ndeki taşlar için özel çizimler vardır. `captions.py` ilgili kelimenin zamanını bulduğunda `motion.cjs` çizimin hızını o anda istenen hareketi gösterecek şekilde ayarlar. Kelime yoksa hareket sahnenin süresine göre ilerler. Konuşmanın hızı değişmez.

## Kurulum

Python 3.11, Git, Node.js 22, `@napi-rs/canvas@0.1.100`, FFmpeg ve DejaVu yazı tipleri gerekir. Ayrıntılı kurulum adımları iş akışında bulunur. GitHub’da **Settings → Secrets and variables → Actions** altında aşağıdaki adları kullanın.

- Secrets — `FISH_API_KEY`, `OPENAI_API_KEY`, `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET`, `YOUTUBE_REFRESH_TOKEN`
- Variables — `FISH_VOICE_ID`

`fact_history.json` ve `.github/factshock_uploads.json` aynı commit ile kaydedilir. Durum önce `pending` olur, doğrulama tamamlanınca `video_id` ile birlikte herkese açık yüklemede `uploaded`, planlanan yayında `scheduled` ve `publish_at` saklanır. Yükleme sentetik medya olarak işaretlenir. Her seslendirme için yalnızca mevcut ücretsiz modelle en fazla üç istek gönderilir. Fish Audio 400 veya 422 döndürürse bu sınır içinde aynı ses ve metinle bir kez vurgu etiketleri ve isteğe bağlı ayarlar olmadan denenir. İçerik, hesap veya ses erişimiyle ilgili engel saptanırsa işlem durur. Ses düzeltmesi senaryoyu yeniden üretmez.

## Yerel kontrol

Ayrı bir Python ortamında proje kökünden çalıştırın. Testler yayın yapmaz. Canlı iş akışını deneme amacıyla başlatmayın.

```sh
python -m pip install -r requirements.txt
python -m unittest -v test_factshock test_motion test_publication test_fish_retry test_clock
```

## Hata durumunda

Önce Actions özetini ve YouTube Studio’daki son videoları kontrol edin. İlk kayıt reddedildiyse yükleme başlamaz. Son kayıt eksikse `pending` satırını, çalışma numarasını ve varsa `factshock-receipt` çıktısını Studio ile karşılaştırın. Yayımlanmış videonun kimliğini aynı kayda işleyin. Geçmişi silmeyin.

Sürüm geri alınacaksa ilgili kod değişikliğini ayrı bir PR ile geri alın. Yayın geçmişini ve sonradan eklenen kayıtları koruyun.
