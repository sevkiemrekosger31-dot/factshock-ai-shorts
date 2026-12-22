# FactShock AI Shorts

Bilgi videolarını mevcut konu döngüsünden seçer. Senaryo, ses, görseller, hareket ve altyazı kontrolleri tamamlanınca konu ve yayın penceresi önce Git’e kaydedilir. Yalnızca başarılı bir kayıt YouTube yüklemesine izin verir.

## Otomatik yayın

Aktif iş akışı [`factshock.yml`](.github/workflows/factshock.yml). Zamanlar kontrol ve başlangıç hedefleridir. GitHub gecikmesi ve işleme süresi yayını geciktirebilir.

| Başlangıç (UTC) | Kontroller (UTC) | Kontroller (Türkiye) |
| --- | --- | --- |
| 15:00 | 15:13, 17:43 | 18:13, 20:43 |
| 23:00 | 23:13, 01:43 +1 | 02:13 +1, 04:43 +1 |

+1 ertesi gündür. İki pencerenin yedek kontrolleri yalnızca daha önce üretim başlamamışsa devreye girer.

## Kurulum

Python 3.11, Git, Node.js 22, `@napi-rs/canvas@0.1.100`, FFmpeg ve DejaVu yazı tipleri gerekir. Ayrıntılı kurulum adımları iş akışında bulunur. GitHub’da **Settings → Secrets and variables → Actions** altında aşağıdaki adları kullanın.

- Secrets — `FISH_API_KEY`, `OPENAI_API_KEY`, `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET`, `YOUTUBE_REFRESH_TOKEN`
- Variables — `FISH_VOICE_ID`

`fact_history.json` ve `.github/factshock_uploads.json` aynı commit ile kaydedilir. Durum önce `pending` olur, doğrulama tamamlanınca `uploaded` ve `video_id` saklanır. Yükleme sentetik medya olarak işaretlenir. Ses isteği yalnızca mevcut ücretsiz modelle, geçici hatalarda en çok üç kez gönderilir.

## Yerel kontrol

Ayrı bir Python ortamında proje kökünden çalıştırın. Testler yayın yapmaz. Canlı iş akışını deneme amacıyla başlatmayın.

```sh
python -m pip install -r requirements.txt
python -m unittest -v test_factshock test_motion test_publication test_fish_retry
```

## Hata durumunda

Önce Actions özetini ve YouTube Studio’daki son videoları kontrol edin. İlk kayıt reddedildiyse yükleme başlamaz. Son kayıt eksikse `pending` satırını, çalışma numarasını ve varsa `factshock-receipt` çıktısını Studio ile karşılaştırın. Yayımlanmış videonun kimliğini aynı kayda işleyin. Geçmişi silmeyin.

Sürüm geri alınacaksa ilgili kod değişikliğini ayrı bir PR ile geri alın. Yayın geçmişini ve sonradan eklenen kayıtları koruyun.
