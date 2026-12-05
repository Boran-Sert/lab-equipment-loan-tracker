# Ekipman Durum Diyagramı

Ekipman dört durumdan birinde bulunur. İzin verilen geçişler `services.py` içindeki `ALLOWED_TRANSITIONS` sözlüğünde tanımlıdır. `change_status` fonksiyonu bu sözlükte olmayan her geçişi reddeder ve kullanıcıya Türkçe bir hata mesajı gösterilir.

```mermaid
stateDiagram-v2
    [*] --> AVAILABLE: admin ekipman ekler
    AVAILABLE --> ON_LOAN: öğrenci ödünç alır
    ON_LOAN --> OVERDUE: son tarih geçer
    ON_LOAN --> AVAILABLE: iade edilir
    OVERDUE --> AVAILABLE: gecikmeli iade edilir
    AVAILABLE --> MAINTENANCE: admin bakıma alır
    MAINTENANCE --> AVAILABLE: admin bakımdan çıkarır
```

| Durum | Arayüzdeki adı | Çıkabileceği durumlar |
|---|---|---|
| `AVAILABLE` | Müsait | `ON_LOAN`, `MAINTENANCE` |
| `ON_LOAN` | Ödünçte | `OVERDUE`, `AVAILABLE` |
| `OVERDUE` | Gecikmiş | `AVAILABLE` |
| `MAINTENANCE` | Bakımda | `AVAILABLE` |

`ON_LOAN -> OVERDUE` geçişi için arka plan zamanlayıcı yoktur. `refresh_overdue_statuses` fonksiyonu `/equipment`, `/loans/my`, `/profile` ve `/admin/loans` sayfalarının başında çalışır. Son tarihi geçmiş ve iade edilmemiş ödünçlerin ekipmanlarını tek bir `UPDATE` sorgusuyla `OVERDUE` yapar.

Reddedilen geçiş örnekleri:

- `MAINTENANCE` durumundaki ekipman ödünç alınamaz.
- `ON_LOAN` veya `OVERDUE` durumundaki ekipman bakıma alınamaz.
- `OVERDUE` durumundan `ON_LOAN` durumuna dönülemez.
