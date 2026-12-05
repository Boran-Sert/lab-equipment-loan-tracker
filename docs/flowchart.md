# Akış Şeması

Öğrenci önce ekipman listesini açar. Listeleme her açılışta gecikme kontrolünü çalıştırır. Ödünç alma ve iade işlemleri `services.py` içindeki `borrow_equipment` ve `return_loan` fonksiyonlarında yapılır. Hatalı her istek kullanıcıya Türkçe bir mesajla geri döner.

## Ödünç alma

```mermaid
flowchart TD
    start(["Öğrenci /equipment sayfasını açar"]) --> session1{"Oturum var mı?"}
    session1 -- "Hayır" --> login1["/login sayfasına yönlendir"]
    session1 -- "Evet" --> overdue["refresh_overdue_statuses:<br/>süresi geçen ödünçlerin ekipmanını OVERDUE yap"]
    overdue --> list["Ekipmanları filtrelerle listele"]
    list --> choose["Müsait bir ekipman ve 3, 7 veya 14 gün seçip Ödünç Al'a bas"]
    choose --> post["POST /equipment/{id}/borrow"]
    post --> session2{"Oturum var mı?"}
    session2 -- "Hayır" --> login1
    session2 -- "Evet" --> days{"Gün sayısı 3, 7 veya 14 mü?"}
    days -- "Hayır" --> err1["Mesaj: Ödünç süresi 3, 7 veya 14 gün olmalıdır."]
    days -- "Evet" --> lock["Ekipmanı SELECT ... FOR UPDATE ile kilitle"]
    lock --> found{"Ekipman bulundu mu?"}
    found -- "Hayır" --> err2["Mesaj: Ekipman bulunamadı."]
    found -- "Evet" --> status{"Durum AVAILABLE mı?"}
    status -- "Hayır" --> err3["Mesaj: Ekipman şu anda ... olduğu için bu işlem yapılamaz."]
    status -- "Evet" --> create["Durumu ON_LOAN yap<br/>Loan kaydı ekle: borrowed_at = şimdi, due_date = şimdi + gün"]
    create --> commit1["COMMIT"]
    commit1 --> ok1(["Mesaj: Ekipman ödünç alındı.<br/>/loans/my sayfasına yönlendir"])
    err1 --> back1(["/equipment sayfasına yönlendir"])
    err2 --> back1
    err3 --> back1
```

## İade

```mermaid
flowchart TD
    start(["Öğrenci /loans/my sayfasında İade Et'e basar"]) --> post["POST /loans/{id}/return"]
    post --> session{"Oturum var mı?"}
    session -- "Hayır" --> login["/login sayfasına yönlendir"]
    session -- "Evet" --> lock["Ödünç kaydını SELECT ... FOR UPDATE ile kilitle"]
    lock --> owner{"Kayıt var ve bu kullanıcıya mı ait?"}
    owner -- "Hayır" --> err1["Mesaj: Ödünç kaydı bulunamadı."]
    owner -- "Evet" --> active{"returned_at boş mu?"}
    active -- "Hayır" --> err2["Mesaj: Bu ödünç zaten iade edilmiş."]
    active -- "Evet" --> change["Ekipman durumunu AVAILABLE yap<br/>ON_LOAN veya OVERDUE durumundan geçiş"]
    change --> stamp["returned_at = şimdi"]
    stamp --> commit["COMMIT"]
    commit --> ok(["Mesaj: Ekipman iade edildi."])
    err1 --> back(["/loans/my sayfasına yönlendir"])
    err2 --> back
    ok --> back
```
