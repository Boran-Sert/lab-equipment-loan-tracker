# CLAUDE.md - Laboratuvar Ekipman Ödünç Takip Sistemi

Bu dosya projenin kalıcı referansıdır. Her oturumda önce bu dosya okunur, sonra iş yapılır. Kod veya karar değiştiğinde ilgili bölüm aynı commit içinde güncellenir.

## 1. Proje Bağlamı

- Kurum: Kocaeli Üniversitesi, Bilişim Sistemleri Mühendisliği
- Ders: TBL345 "Bulut Bilişimde Sanallaştırma Teknolojilerine Giriş", 2026-2027 Güz dönemi
- Teslim tarihi: 20 Kasım 2026. Hedeflenen bitiş: 10 Kasım 2026. Kalan 10 gün kullanıcının kendi denemeleri için ayrılmıştır.

Sistem, üniversite laboratuvarlarındaki ekipmanların öğrencilere ödünç verilmesini, iade edilmesini ve geciken iadelerin takibini bir web arayüzü üzerinden yöneten bir takip sistemidir. Docker konteynerleri ile paketlenir ve Azure bulutundaki bir sanal makinede çalışır.

**Kapsam bilinçli olarak küçük tutulur.** Gereksiz özellik, soyutlama katmanı, tasarım deseni veya mikroservis karmaşası eklenmez. Basit ve çalışan çözüm her zaman tercih edilir. Bir şey brief'te yoksa, eklenmeden önce sorulur.

## 2. Teknoloji Yığını

| Katman | Seçim |
|---|---|
| Dil | Python 3.12 |
| Web çerçevesi | FastAPI |
| Şablon | Jinja2 |
| Arayüz | Bootstrap 5 (CDN). Ayrı bir frontend framework yok, build adımı yok. |
| ORM | SQLAlchemy 2.x (modern `Mapped` / `mapped_column` stili) |
| Veritabanı | PostgreSQL 16 (`postgres:16-alpine`) - her ortamda |
| Uygulama sunucusu | Uvicorn |
| Ters vekil sunucu | Nginx |
| Konteyner | Docker + Docker Compose |
| Yük testi | Locust |

Bağımlılıklar `requirements.txt` içinde sabit sürümlerle tutulur: `fastapi`, `uvicorn[standard]`, `sqlalchemy`, `psycopg[binary]`, `jinja2`, `python-multipart`, `itsdangerous`, `bcrypt`, `python-dotenv`, `pytest`.

**Veritabanı bağlantısı kuralı:** bağlantı bilgisi yalnızca `DATABASE_URL` ortam değişkeninden okunur. Kodun hiçbir yerinde sabit yazılmış bağlantı dizesi bulunmaz, varsayılan değer olarak bile. Değişken yoksa uygulama açık bir hata ile başlamayı reddeder.

SQLite kullanılmaz. Yerel geliştirmede de PostgreSQL çalışır, böylece yerel ile Azure arasında veritabanı farkı olmaz.

## 3. Mimari ve Docker Düzeni

Üç servis, tek bir özel bridge network üzerinde:

```
Internet -> nginx:80 -> web:8000 (1..N replika) -> db:5432
                                                     |
                                              named volume (pgdata)
```

- `nginx`: tek dış kapı. Yalnızca bu servisin 80 portu host makineye açıktır.
- `web`: FastAPI uygulaması, Uvicorn ile tek worker. Ölçekleme replika sayısı ile yapılır, worker sayısı ile değil (VM tarafında tek vCPU var).
- `db`: PostgreSQL 16. Verisi named volume içinde tutulur, konteyner silinse bile kalır.

### Ölçeklenebilirlik kuralları

Sistem `docker compose up -d --scale web=3` komutu ile çalışmak zorundadır. Bunun için:

- `web` servisinde `container_name` **tanımlanmaz** (aynı isimde ikinci konteyner oluşamaz).
- `web` servisinde host port eşlemesi (`ports:`) **yoktur**. Yalnızca `expose: 8000` kullanılır.
- `db` servisinde de host port eşlemesi yoktur.
- Dışarıya açılan tek port nginx servisinin 80 portudur.
- Nginx upstream tanımı konteyner adına değil **servis adına** yönelir: `server web:8000;`. Docker içindeki DNS bu adı tüm replikalara dağıtır.
- Nginx, DNS kaydını başlangıçta bir kez çözdüğü için, ölçeklemeden sonra yeni replikaları görebilmesi adına yeniden başlatılması gerekir: `docker compose restart nginx`. Bu not README içinde de yer alır.

### Yerel geliştirme için ayrı compose dosyası

Yerel geliştirmede Uvicorn host makinede çalıştığı için veritabanına host üzerinden erişebilmelidir. Bunun için ayrı bir dosya kullanılır:

- `docker-compose.dev.yml`: yalnızca `db` servisi, `127.0.0.1:5436:5432` eşlemesi ve kendi volume tanımı. Geliştirme makinesinde 5432-5434 başka projelerin konteynerlerinde, 5435 yerel PostgreSQL 18 servisinde olduğu için 5436 kullanılır.
- Kullanım: `docker compose -f docker-compose.dev.yml up -d`
- Bu dosyanın adı kesinlikle `docker-compose.override.yml` **olmaz**, çünkü Compose o dosyayı otomatik uygular ve VM üzerinde istenmeyen port açılmasına yol açar.
- Azure VM üzerinde bu dosya hiç çağrılmaz.

Ana `docker-compose.yml` her iki ortamda aynıdır ve yukarıdaki ölçeklenebilirlik kurallarını bozmaz.

- Ana dosyada `name: lab-equipment-loan-tracker` tanımlıdır. İki compose dosyası aynı klasörde olduğu için bu ad olmadan ikisi de `labequ` proje adını alır ve ana yığın dev `db` konteynerinin yerine geçer.
- `web` konteynerinin `DATABASE_URL` değeri compose içinde `.env` dosyasındaki `POSTGRES_USER`, `POSTGRES_PASSWORD` ve `POSTGRES_DB` değerlerinden `db:5432` adresiyle kurulur. `.env` içindeki `DATABASE_URL` yalnızca host üzerindeki geliştirme içindir.
- `POSTGRES_PASSWORD` bağlantı adresinin içine yazıldığı için `@`, `/`, `:` ve `#` karakterlerini içermez.

## 4. Hedef Ortam ve Kaynak Kısıtları

- Azure for Students aboneliği
- Ubuntu 24.04 LTS
- VM boyutu: **B1s** (1 vCPU, 1 GB RAM)
- Bölge: `denmarkeast`. Abonelik yalnızca beş bölgeye izin veriyor ve B1s bunlardan yalnızca bu bölgede sunuluyor.
- Kaynak grubu `labequ-rg`, VM adı `labequ-vm`, kullanıcı `azureuser`, genel IP statik.
- Ağ: NSG ve UFW yalnızca 22 (SSH) ve 80 (HTTP) portlarına izin verir

1 GB RAM çok dar bir bütçe. Bu yüzden:

- VM üzerinde **2 GB swap** açılır ve `/etc/fstab` dosyasına kalıcı yazılır.
- PostgreSQL `shared_buffers=64MB` ve `max_connections=50` ile çalışır (compose içinde `command` ile verilir).
- SQLAlchemy bağlantı havuzu küçük tutulur: `pool_size=5`, `max_overflow=5`. Üç replika ile en kötü durumda 30 bağlantı olur, `max_connections=50` sınırının altında kalır.
- Uvicorn konteyner başına tek worker ile çalışır.
- Locust **VM üzerinde çalıştırılmaz**, yük üreticisi VM belleğini tüketmemelidir.

Geliştirme makinesi Windows 11. Yerel komutlar PowerShell söz dizimiyle, VM komutları bash söz dizimiyle yazılır. İkisi dokümanlarda ayrı ayrı etiketlenir.

## 5. Veri Modeli

Tablo ve kolon adları İngilizcedir. Zaman damgaları `TIMESTAMP WITH TIME ZONE` tipindedir ve kod içinde `datetime.now(timezone.utc)` ile üretilir.

### users

| Kolon | Tip | Not |
|---|---|---|
| id | int | birincil anahtar |
| full_name | str(120) | |
| email | str(190) | tekil, indeksli, girişte kullanıcı adı olarak kullanılır |
| password_hash | str(60) | bcrypt çıktısı, düz şifre hiçbir yerde saklanmaz |
| role | str(20) | `student` veya `admin` |

### equipment

| Kolon | Tip | Not |
|---|---|---|
| id | int | birincil anahtar |
| name | str(120) | |
| category | str(60) | örnek: Ölçüm, Bilgisayar, Ağ |
| serial_no | str(60) | tekil |
| lab_name | str(80) | örnek: Lab-A |
| status | str(20) | dört durumdan biri, bölüm 6 |

### loans

| Kolon | Tip | Not |
|---|---|---|
| id | int | birincil anahtar |
| user_id | int | `users.id` yabancı anahtarı, indeksli |
| equipment_id | int | `equipment.id` yabancı anahtarı, indeksli |
| borrowed_at | datetime | ödünç alma anı |
| due_date | datetime | `borrowed_at` artı seçilen gün sayısı |
| returned_at | datetime, boş olabilir | boş ise ödünç hâlâ aktiftir |

Kurallar:

- Aktif ödünç tanımı: `returned_at IS NULL`.
- Bir ekipmanın aynı anda en fazla bir aktif ödüncü olabilir. Bu kural uygulama katmanında kontrol edilir ve `equipment.status` alanı ile tutarlı tutulur.
- Tablolar `Base.metadata.create_all()` ile oluşturulur. Migration aracı (Alembic) kullanılmaz, kapsam dışıdır.

## 6. Durum Makinesi

Ekipman durumları: `AVAILABLE`, `ON_LOAN`, `OVERDUE`, `MAINTENANCE`.

| Geçiş | Tetikleyen |
|---|---|
| AVAILABLE -> ON_LOAN | öğrenci ödünç alır |
| ON_LOAN -> OVERDUE | son tarih geçmiştir |
| ON_LOAN -> AVAILABLE | iade edilir |
| OVERDUE -> AVAILABLE | gecikmeli iade edilir |
| AVAILABLE -> MAINTENANCE | admin bakıma alır |
| MAINTENANCE -> AVAILABLE | admin bakımdan çıkarır |

Bu listede olmayan hiçbir geçiş yapılmaz; istek gelirse reddedilir ve kullanıcıya Türkçe bir hata mesajı gösterilir. Örnek: `MAINTENANCE` durumundaki ekipman ödünç alınamaz, `ON_LOAN` durumundaki ekipman bakıma alınamaz.

**Gecikme kontrolü için arka plan zamanlayıcı kullanılmaz.** Ne APScheduler, ne cron, ne de FastAPI background task. Bunun yerine listeleme uç noktalarının başında çağrılan basit bir kontrol fonksiyonu, son tarihi geçmiş ve henüz iade edilmemiş ödünçleri bulup ilgili ekipmanları `OVERDUE` durumuna geçirir. Bu yaklaşım yeterlidir ve tek vCPU içeren VM üzerinde boşa kaynak harcamaz.

## 7. Roller ve Kimlik Doğrulama

### Öğrenci (`student`)

- Müsait ekipmanları listeler ve filtreler
- Ödünç alır; süre formda **3, 7 veya 14 gün** arasından seçilir
- Yalnızca kendi ödünçlerini görür
- Kendi aldığı ekipmanı iade eder

### Admin (`admin`)

- Ekipman ekler ve düzenler
- Ekipmanı bakıma alır ve bakımdan çıkarır
- Tüm ödünçleri ve geciken ödünçleri görür
- Öğrencinin yaptığı her şeyi ayrıca yapabilir

### Oturum

- Basit session tabanlı kimlik doğrulama. Starlette `SessionMiddleware` ile imzalı cookie kullanılır.
- İmza anahtarı `SECRET_KEY` ortam değişkeninden okunur. `.env.example` içinde yer tutucu bir değer bulunur.
- Cookie tabanlı imzalı oturum durumsuzdur, bu yüzden üç replika arasında sorunsuz çalışır. Sunucu tarafında oturum deposu tutulmaz.
- Şifreler `bcrypt` paketi ile hashlenir. `passlib` kullanılmaz.
- Yetki kontrolü her korumalı uç noktada açıkça yapılır; sihirli bir dekoratör katmanı yazılmaz.

### Seed script

`scripts/seed.py` örnek veri yükler: birkaç öğrenci, bir admin, farklı kategori ve laboratuvarlardan ekipmanlar, ve gecikme ekranını gösterebilmek için son tarihi geçmiş en az bir ödünç kaydı. Script tekrar çalıştırılabilir olmalıdır: var olan kaydı çoğaltmaz.

## 8. Dizin Yapısı

GitHub depo adı: `lab-equipment-loan-tracker`.

```
lab-equipment-loan-tracker/
  app/
    __init__.py
    main.py              FastAPI uygulaması ve middleware
    config.py            ortam değişkenlerinin okunduğu tek yer
    database.py          engine, session ve Base
    models.py            User, Equipment, Loan ve EquipmentStatus
    auth.py              şifre hashleme ve oturum yardımcıları
    services.py          ödünç alma, iade ve gecikme kontrolü
    routes/
      __init__.py
      auth_routes.py
      equipment_routes.py
      loan_routes.py
      admin_routes.py
    templates/
      base.html
      login.html
      equipment_list.html
      my_loans.html
      profile.html
      admin/
        equipment_form.html
        loans.html
    static/
      app.css
      logo.png
  scripts/
    seed.py
    collect_stats.sh     VM üzerinde docker stats çıktısını CSV dosyasına yazar
  tests/
    test_services.py     servis katmanı testleri, dev veritabanında geri alınan transaction içinde çalışır
  nginx/
    nginx.conf
  docs/
    architecture.md
    network-topology.md
    flowchart.md
    state-diagram.md
    erd.md
    pseudocode.md
  experiments/
    locustfile.py
    run_experiments.ps1
    reset_test_loans.sql  her koşudan önce test hesaplarının ödünçlerini siler
    results/
  Dockerfile
  docker-compose.yml
  docker-compose.dev.yml
  requirements.txt
  .env.example
  .gitignore
  .dockerignore
  README.md
  CLAUDE.md
```

Bir dosya büyüyüp birden fazla iş yapmaya başlarsa bölünür. Yeni klasör veya katman eklemeden önce bu yapının yeterli olup olmadığı düşünülür.

## 9. Geliştirme Komutları

### Yerel kurulum (Windows 11, PowerShell)

Sistemde Python 3.11 kurulu, 3.12 yok. 3.12 sisteme kurulmaz; venv içine `uv` ile alınır.

```powershell
uv venv --python 3.12
.\.venv\Scripts\Activate.ps1
uv pip install -r requirements.txt
Copy-Item .env.example .env
docker compose -f docker-compose.dev.yml up -d
python -m scripts.seed
python -m pytest
uvicorn app.main:app --reload --port 8000
```

Yerel `.env` dosyasındaki bağlantı dizesi: `postgresql+psycopg://labequ:labequ@127.0.0.1:5436/labequ`. `localhost` yazılmaz; Windows önce `::1` adresini dener ve her bağlantı zaman aşımı bekler.

Script ve testler `python -m` ile çalıştırılır, böylece proje kökü import yoluna girer ve `app` paketi bulunur.

### Tam yığını yerelde Docker ile çalıştırma (PowerShell)

```powershell
docker compose up -d --build
docker compose up -d --scale web=3
docker compose restart nginx
docker compose ps
docker compose logs -f web
docker compose down
```

Verileri de silmek için: `docker compose down -v`

### Azure VM kurulumu

Adımların tek kaynağı README içindeki "Azure VM kurulumu" başlığıdır: az CLI ile VM oluşturma (PowerShell), swap ve UFW (bash), Docker kurulumu ve uygulamanın başlatılması (bash). `.env` içindeki `SECRET_KEY` ve `POSTGRES_PASSWORD` VM üzerinde `openssl rand -hex` ile üretilir.

## 10. Kod Yazım Stili

### Açıklamalar yalnızca docstring olarak yazılır

- `#` ile başlayan açıklama satırı **kullanılmaz**. Ne satır üstünde, ne satır sonunda.
- Her Python dosyasının en üstünde bir modül docstring bulunur.
- Her fonksiyon, metot ve sınıf tanımından hemen sonra bir docstring bulunur.
- Docstring metinleri **basit Türkçe** ve **tek cümle** olur. Tek satırda başlar ve aynı satırda biter.
- Docstring içine karmaşıklık notu (`O(1)`, `O(n)` gibi), performans analizi, parametre listesi, dönüş tipi açıklaması veya `Args:` / `Returns:` blokları yazılmaz. Tip bilgisi zaten type hint içinde durur.
- Docstring, dosyanın veya fonksiyonun **ne yaptığını** anlatır, nasıl yaptığını anlatmaz.

Doğru örnek:

```python
"""Ödünç alma, iade ve gecikme kontrolü işlemlerini yürütür."""

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models import Equipment, EquipmentStatus, Loan

ALLOWED_LOAN_DAYS = (3, 7, 14)


def borrow_equipment(db: Session, user_id: int, equipment_id: int, days: int) -> Loan:
    """Müsait bir ekipmanı seçilen gün sayısı kadar öğrenciye ödünç verir."""
    ...


def refresh_overdue_statuses(db: Session) -> int:
    """Son tarihi geçmiş ödünçleri bulup ekipmanlarını gecikmiş durumuna geçirir."""
    ...
```

Yanlış örnek:

```python
def borrow_equipment(db, user_id, equipment_id, days):
    """
    Ödünç alma işlemi yapar.

    Args:
        db: Veritabanı oturumu
        user_id: Kullanıcı kimliği
    Returns:
        Loan: Oluşturulan ödünç kaydı
    Karmaşıklık: O(1)
    """
    equipment = db.get(Equipment, equipment_id)
```

### Python dışındaki dosyalar

YAML, Dockerfile, `nginx.conf` ve `.env.example` dosyalarında da açıklama satırı eklenmez. Bu dosyalarda bir şeyin neden öyle olduğunu anlatmak gerekiyorsa açıklama README veya `docs/` içine yazılır. Tek istisna shell script dosyalarının ilk satırındaki `#!/bin/bash` satırıdır; o bir açıklama değil, zorunlu bir işarettir.

### Genel

- Tip işaretleri (type hints) her fonksiyon imzasında bulunur.
- Kod tanımlayıcıları, tablo ve değişken adları İngilizcedir.
- Kullanıcıya görünen tüm metinler Türkçedir.
- Hata durumları sessizce yutulmaz; kullanıcıya Türkçe bir mesaj gösterilir.

## 11. Commit Düzeni

Geliştirme zamana yayılmış olarak ilerler. Commit tarihleri **gerçek tarihlerdir**; `--date`, `GIT_COMMITTER_DATE` veya rebase ile geçmişe tarih yazılmaz.

- **Commit kuyruğu**: iş, sıralı ve atomik commitlere bölünür. Her commit tek bir mantıklı birimdir ve mümkün olduğunca en fazla 3 dosyaya dokunur.
- **Tempo**: günlük commit sınırı yoktur. Commitler iş doğrulandıkça atılır ve push edilir (30 Kasım 2026 kararı).
- **Bütçe**: tahmini 26 commit. Aşama başına dağılım bölüm 15 içindeki tabloda.
- **Mesaj biçimi**: Türkçe, emir kipi, emoji yok, ilk satır en fazla 72 karakter. Örnek: `Ekipman durum geçişlerini services katmanına taşı`
- Commit mesajlarına `Co-Authored-By` satırı eklenmez.
- Her aşama bittiğinde durulur; sonraki aşamaya kullanıcı onayı ile geçilir.

## 12. Rapor Materyalleri

`docs/` altında Mermaid söz dizimiyle beş diyagram tutulur:

| Dosya | İçerik |
|---|---|
| `architecture.md` | Mimari diyagram: istemci, nginx, web replikaları, veritabanı |
| `network-topology.md` | Ağ topolojisi: Azure VM, Docker bridge network, konteynerler, named volume, açık portlar |
| `flowchart.md` | Akış şeması: ödünç alma ve iade adımları |
| `state-diagram.md` | Ekipman durum diyagramı: dört durum ve geçişleri |
| `erd.md` | ERD: users, equipment, loans ve ilişkileri |

`docs/pseudocode.md` üç algoritmanın sözde kodunu içerir: ödünç alma, iade ve gecikme kontrolü.

**Tutarlılık kuralı:** diyagramlar koddaki gerçek yapıyla birebir aynı olmak zorundadır. Kod değiştiğinde ilgili diyagram **aynı commit içinde** güncellenir. Kodda olmayan bir bileşeni diyagrama koymak veya diyagramda eski bir yapıyı bırakmak kabul edilmez.

## 13. Deney Düzeni

`experiments/locustfile.py` içinde bir kullanıcı senaryosu: giriş yap, ekipmanları listele, ödünç al, iade et.

### Koşu matrisi

Üç eşzamanlı kullanıcı seviyesi, iki replika sayısı, toplam **altı koşu**:

| Kullanıcı | web=1 | web=3 |
|---|---|---|
| 10 | koşu 1 | koşu 4 |
| 50 | koşu 2 | koşu 5 |
| 100 | koşu 3 | koşu 6 |

Replika sayısı değiştikten sonra `docker compose restart nginx` çalıştırılması unutulmaz.

Her koşudan önce `experiments/reset_test_loans.sql` yalnızca Locust'un kullandığı dört test hesabının (mehmet, zeynep, can, elif) ödünçlerini siler. Böylece ödünç geçmişi koşudan koşuya büyümez ve koşular eşit koşulda başlar. Deneylerden önce VM'de `pg_dump` yedeği alınır. Ayşe'nin gecikmiş demo ödüncüne dokunulmaz.

### Koşulma yeri

- Locust **VM dışında**, Windows geliştirme makinesinde headless modda çalışır. Yük üreticisi VM belleğini tüketmemelidir.
- Eş zamanlı olarak VM üzerinde `scripts/collect_stats.sh` çalışır ve test süresince `docker stats` çıktısını CSV dosyasına yazar.

### Sonuçlar ve metrikler

Tüm sonuçlar `experiments/results/` altında CSV olarak tutulur. Dosya adları koşuyu belli eder, örnek: `locust_100users_web3_stats.csv`, `dockerstats_100users_web3.csv`.

Ölçülecek metrikler:

1. Ortalama yanıt süresi
2. p95 yanıt süresi
3. İstek/saniye (RPS)
4. Hata oranı
5. Konteyner başına CPU ve RAM kullanımı

## 14. Kurallar

Bu kurallar projenin tamamında geçerlidir ve istisnasızdır.

1. Kod tanımlayıcıları, tablo ve değişken adları **İngilizce**; arayüz metinleri **Türkçe**.
2. **Hiçbir dosyada, arayüzde veya commit mesajında emoji kullanılmaz.**
3. Açıklamalar yalnızca tek cümlelik Türkçe docstring olarak yazılır; `#` açıklama satırı kullanılmaz (bölüm 10).
4. Gizli bilgi repoya girmez. `.env.example` yer tutucu değerlerle repoda bulunur, gerçek `.env` dosyası `.gitignore` içindedir. Şifre, anahtar ve bağlantı dizesi hiçbir commite girmez.
5. Veritabanı bağlantısı yalnızca `DATABASE_URL` üzerinden okunur.
6. README şu dört başlığı içerir: yerel çalıştırma, Docker ile çalıştırma, Azure VM kurulumu (swap dahil), deneylerin çalıştırılması.
7. Her aşamanın sonunda sistemin gerçekten çalıştığı doğrulanır, sonra bir sonraki aşamaya geçilir. Doğrulanmamış aşama tamamlanmış sayılmaz.
8. Brief içinde olmayan teknoloji, kütüphane veya özellik eklenmeden önce sorulur.

## 15. Yol Haritası

| Aşama | İçerik | Tahmini commit |
|---|---|---|
| 1 | Proje iskeleti, modeller ve seed script (yerelde PostgreSQL ile) | 5 |
| 2 | Arayüz sayfaları ve rol ayrımı | 6 |
| 3 | Dockerfile, docker-compose.yml ve Nginx; yerelde Docker ile test | 4 |
| 4 | Azure VM üzerine dağıtım | 3 |
| 5 | Locust deneyleri ve sonuçların toplanması | 4 |
| 6 | docs diyagramları ve sözde kod | 4 |

Her aşamanın sonunda doğrulama yapılır:

- Aşama 1: seed script çalışır, tablolar oluşur, kayıtlar okunur.
- Aşama 2: giriş yapılır, öğrenci ödünç alır ve iade eder, admin ekipman ekler ve bakıma alır.
- Aşama 3: `docker compose up -d --scale web=3` sonrası nginx yeniden başlatılır, istekler üç replikaya dağıtılır.
- Aşama 4: VM genel IP adresinden sistem açılır, swap aktiftir.
- Aşama 5: altı koşunun CSV çıktıları `experiments/results/` altındadır.
- Aşama 6: beş diyagram ve sözde kod koddaki yapıyla birebir tutarlıdır.

## 16. İlerleme

Durum değerleri: Bekliyor / Devam ediyor / Tamamlandı

| Aşama | Durum | Not |
|---|---|---|
| 1. İskelet, modeller, seed | Tamamlandı | seed tekrar çalıştırılabilir, 11 servis testi geçiyor |
| 2. Arayüz ve rol ayrımı | Tamamlandı | giriş, ödünç, iade, admin ekleme ve bakım HTTP üzerinden doğrulandı |
| 3. Docker, Compose, Nginx | Tamamlandı | web=3 ile istekler 10/10/10 dağıldı, senaryo nginx üzerinden geçti |
| 4. Azure dağıtım | Tamamlandı | genel IP üzerinden senaryo geçti, swap ve yığın yeniden başlatmadan sonra geri geliyor |
| 5. Locust deneyleri | Tamamlandı | altı koşu hatasız, CSV'ler experiments/results altında; darboğaz tek vCPU ve bcrypt girişi |
| 6. docs diyagramları ve sözde kod | Tamamlandı | beş Mermaid diyagramı ve sözde kod koddaki yapıyla eşleşiyor |

- Commit kuyruğu: 1-6. aşamalar commitlendi ve push edildi.
- Son güncelleme: 5 Aralık 2026
