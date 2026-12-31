# FactShock AI Shorts

Günde iki İngilizce Shorts üretip YouTube’a yükler. Her video tek bir şaşırtıcı bilgiyi **gerçek ölçekte çizilmiş** bir simülasyonla anlatır. Görseller, müzik ve seslendirme GitHub’ın kendi makinesinde yapılır. Bu yüzden video başına API ücreti yoktur.

## Otomatik yayın

Aktif iş akışı [`factshock.yml`](.github/workflows/factshock.yml). Yayın saatleri değişmedi.

| Hedef (UTC) | Yayın hedefi (Türkiye) |
| --- | --- |
| 15:00 | 18:00 |
| 23:00 | 02:00 +1 |

+1 ertesi gündür. Gün içindeki kontrollerin her biri, önündeki 31 saatin ilk boş yayınını hazırlar. Video gizli yüklenir, YouTube hedef saatte açar. Böylece GitHub saatlerce gecikse de yayın kaçmaz. Konu ve yayın penceresi yüklemeden önce Git’e kaydedilir. Geçmiş bir saat sonraki aralığa taşınmaz.

## Bir video nasıl oluşuyor

1. `episodes.py` sıradaki bölümü seçer. Yayınlanmış bir bölüm bir daha seçilmez.
2. `studio/voice.py` metni seslendirir ve her satırı bir konuşma tanıma modeliyle dinleyip kontrol eder. Bozuk satır varsa video durur.
3. `studio/film.py` kareleri konuşmanın ölçülen süresine göre çizer. `studio/sound.py` müziği ve efektleri görüntüye göre üretir.
4. `generate_short.py` süreyi, ses düzeyini, boş veya donmuş görüntüyü ve izleyiciyi tutma kurallarını denetler. Biri bozuksa yükleme olmaz.
5. Kapak, videoyla aynı sahneden ayrıca tasarlanır. YouTube kabul ederse yüklemeden sonra eklenir.

## Yeni bölümler

Her bölüm `studio/episodes` içinde bir JSON dosyasıdır. Stoku her gece ücretsiz bir görev dolu tutar (14 bölümün altına düşünce 6 yeni bölüm). Yalnızca o aksarsa ve bekleyen bölüm sayısı 6’nın altına düşerse [`new-episodes.yml`](.github/workflows/new-episodes.yml) günde en çok iki yeni bölüm yazar. Bir model yazar, **başka bir model** her sayıyı internette arayıp doğrular ve çizilen sahnelere bakar. Onaylanmayan bölüm kaydedilmez. Bir çalışmanın harcama sınırı 0,50 dolardır.

4 veya daha az bölüm kalırsa iş akışı kırmızı olur ve GitHub e-posta gönderir. Hiç bölüm kalmazsa eski video tekrar yüklenmez, yayın durur.

## Ayarlar

GitHub’da **Settings → Secrets and variables → Actions**:

- Secrets — `OPENAI_API_KEY` (yalnızca yeni bölüm yazmak için), `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET`, `YOUTUBE_REFRESH_TOKEN`
- İsteğe bağlı Variables — `WRITER_MODEL`, `CHECKER_MODEL`, `WRITER_BUDGET_USD`

`FISH_API_KEY` ve `FISH_VOICE_ID` artık kullanılmıyor.

## Yerel kontrol

Python 3.11, FFmpeg, gcc, fontconfig ve libcairo2 gerekir. Testler ve deneme üretimi hiçbir şey yayınlamaz.

```sh
python -m pip install -r requirements.txt
python -m unittest test_factshock test_write_episode test_publication test_clock test_short_cover
python generate_short.py                      # sıradaki bölüm
python generate_short.py planets-in-the-gap   # belirli bir bölüm
```

## Hata durumunda

Önce Actions özetini ve YouTube Studio’daki son videoları kontrol edin. Son kayıt eksikse `.github/factshock_uploads.json` içindeki `pending` satırını ve varsa `factshock-receipt` çıktısını Studio ile karşılaştırın. Yayımlanmış videonun kimliğini aynı kayda işleyin. Geçmişi silmeyin.

## Kaynaklar ve lisanslar

- Seslendirme: Supertonic 3 (OpenRAIL-M). Lisans, sesin yapay zekâ ile üretildiğinin belirtilmesini ister. Açıklamadaki not bu yüzden kalmalıdır.
- Konuşma kontrolü: Whisper base.en (MIT), sherpa-onnx (Apache-2.0).
- Dünya ve Ay dokuları: NASA görüntüleri, three-globe ve globe.gl paketlerinden.
- Yazı tipleri: Anton ve Fira Sans (SIL Open Font License, `studio/fonts`).
- Müzik ve efektler kodla üretilir.
