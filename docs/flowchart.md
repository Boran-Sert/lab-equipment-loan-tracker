# Akış Şeması

Öğrenci önce ekipman listesini açar. Listeleme her açılışta gecikme kontrolünü çalıştırır. Ödünç alma ve iade işlemleri `services.py` içindeki `borrow_equipment` ve `return_loan` fonksiyonlarında yapılır. Her iki uç nokta önce oturumu kontrol eder, oturum yoksa `/login` sayfasına yönlendirir. Hatalı her istek kullanıcıya Türkçe bir mesajla geri döner.

## Ödünç alma

```mermaid
flowchart TD
    start(["Öğrenci /equipment<br/>sayfasını açar"]) --> session{"Oturum<br/>var mı?"}
    session -- "Hayır" --> login(["/login sayfasına<br/>yönlendir"])
    session -- "Evet" --> list["Gecikme kontrolü çalışır,<br/>ekipmanlar listelenir"]
    list --> choose["Müsait ekipman ve süre seçilir<br/>POST /equipment/{id}/borrow"]
    choose --> days{"Süre 3, 7 veya<br/>14 gün mü?"}
    days -- "Hayır" --> error["Türkçe hata mesajı,<br/>/equipment sayfasına dön"]
    days -- "Evet" --> lock["Ekipman satırı<br/>SELECT ... FOR UPDATE<br/>ile kilitlenir"]
    lock --> status{"Ekipman var ve<br/>AVAILABLE mı?"}
    status -- "Hayır" --> error
    status -- "Evet" --> create["Durum ON_LOAN olur,<br/>Loan kaydı eklenir:<br/>due_date = şimdi + süre<br/>COMMIT"]
    create --> ok(["Ekipman ödünç alındı,<br/>/loans/my sayfasına git"])
```

## İade

```mermaid
flowchart TD
    start(["Öğrenci /loans/my sayfasında<br/>İade Et'e basar<br/>POST /loans/{id}/return"]) --> lock["Ödünç kaydı<br/>SELECT ... FOR UPDATE<br/>ile kilitlenir"]
    lock --> owner{"Kayıt var ve bu<br/>kullanıcıya mı ait?"}
    owner -- "Hayır" --> error["Türkçe hata mesajı"]
    owner -- "Evet" --> active{"returned_at<br/>boş mu?"}
    active -- "Hayır" --> error
    active -- "Evet" --> change["Ekipman AVAILABLE olur,<br/>returned_at = şimdi<br/>COMMIT"]
    change --> ok["Ekipman iade edildi"]
    error --> back(["/loans/my sayfasına dön"])
    ok --> back
```

Hata mesajları:

| Durum | Mesaj |
|---|---|
| Süre 3, 7 veya 14 gün değil | Ödünç süresi 3, 7 veya 14 gün olmalıdır. |
| Ekipman yok | Ekipman bulunamadı. |
| Ekipman müsait değil | Ekipman şu anda {ödünçte, gecikmiş, bakımda} olduğu için bu işlem yapılamaz. |
| Ödünç kaydı yok veya başkasına ait | Ödünç kaydı bulunamadı. |
| Ödünç zaten iade edilmiş | Bu ödünç zaten iade edilmiş. |
