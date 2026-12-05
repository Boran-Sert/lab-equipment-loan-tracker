# Sözde Kod

Üç temel algoritma `app/services.py` içindedir. Ödünç alma ve iade, aynı ekipman üzerinde yarışan istekleri sıraya sokmak için ilgili satırı `SELECT ... FOR UPDATE` ile kilitler.

## İzinli geçişler

```text
İZİNLİ_GEÇİŞLER ←
    AVAILABLE   → { ON_LOAN, MAINTENANCE }
    ON_LOAN     → { OVERDUE, AVAILABLE }
    OVERDUE     → { AVAILABLE }
    MAINTENANCE → { AVAILABLE }

PROSEDÜR DurumDeğiştir(ekipman, yeni_durum)
    EĞER yeni_durum ∉ İZİNLİ_GEÇİŞLER[ekipman.durum] İSE
        HATA "Ekipman şu anda <durum adı> olduğu için bu işlem yapılamaz."
    ekipman.durum ← yeni_durum
```

## 1. Ödünç alma

```text
ALGORİTMA ÖdünçAl(kullanıcı_id, ekipman_id, gün)
    EĞER gün ∉ { 3, 7, 14 } İSE
        HATA "Ödünç süresi 3, 7 veya 14 gün olmalıdır."
    ekipman ← SEÇ equipment WHERE id = ekipman_id FOR UPDATE
    EĞER ekipman YOK İSE
        HATA "Ekipman bulunamadı."
    DurumDeğiştir(ekipman, ON_LOAN)
    şimdi ← UTC şimdiki zaman
    ödünç ← YENİ loans(
        user_id      ← kullanıcı_id,
        equipment_id ← ekipman_id,
        borrowed_at  ← şimdi,
        due_date     ← şimdi + gün,
        returned_at  ← BOŞ)
    EKLE ödünç
    COMMIT
    DÖNDÜR ödünç
```

## 2. İade

```text
ALGORİTMA İadeEt(kullanıcı_id, ödünç_id)
    ödünç ← SEÇ loans WHERE id = ödünç_id FOR UPDATE
    EĞER ödünç YOK VEYA ödünç.user_id ≠ kullanıcı_id İSE
        HATA "Ödünç kaydı bulunamadı."
    EĞER ödünç.returned_at BOŞ DEĞİL İSE
        HATA "Bu ödünç zaten iade edilmiş."
    DurumDeğiştir(ödünç.ekipman, AVAILABLE)
    ödünç.returned_at ← UTC şimdiki zaman
    COMMIT
```

## 3. Gecikme kontrolü

Arka plan zamanlayıcı yoktur. Bu algoritma `/equipment`, `/loans/my`, `/profile` ve `/admin/loans` sayfalarının başında çağrılır.

```text
ALGORİTMA GecikmeleriGüncelle()
    şimdi ← UTC şimdiki zaman
    geciken_ekipmanlar ← SEÇ equipment_id FROM loans
                         WHERE returned_at BOŞ VE due_date < şimdi
    sayı ← GÜNCELLE equipment
           SET durum ← OVERDUE
           WHERE durum = ON_LOAN VE id ∈ geciken_ekipmanlar
    COMMIT
    DÖNDÜR sayı
```
