# Mimari Diyagram

Tarayıcı yalnızca nginx'e bağlanır. Nginx istekleri `web` servisinin replikalarına dağıtır. Her replika aynı FastAPI uygulamasını çalıştırır ve aynı PostgreSQL veritabanını kullanır. Oturum imzalı cookie içinde tutulduğu için replikalar arasında paylaşılan bir durum yoktur.

```mermaid
flowchart LR
    client["Tarayıcı<br/>Jinja2 sayfaları + Bootstrap 5 (CDN)"]
    subgraph vm["Azure VM üzerinde Docker Compose"]
        nginx["nginx:alpine<br/>ters vekil sunucu, :80"]
        subgraph webs["web servisi, 1..N replika"]
            web1["web-1<br/>FastAPI + Uvicorn :8000"]
            web2["web-2<br/>FastAPI + Uvicorn :8000"]
            web3["web-3<br/>FastAPI + Uvicorn :8000"]
        end
        db[("db<br/>PostgreSQL 16 :5432")]
        vol[("pgdata<br/>named volume")]
    end
    client -- "HTTP :80" --> nginx
    nginx -- "upstream web:8000" --> web1
    nginx -- "upstream web:8000" --> web2
    nginx -- "upstream web:8000" --> web3
    web1 -- "SQLAlchemy + psycopg" --> db
    web2 -- "SQLAlchemy + psycopg" --> db
    web3 -- "SQLAlchemy + psycopg" --> db
    db --- vol
```

Replika sayısı `docker compose up -d --scale web=3` ile değişir. Nginx `web` adını yalnızca başlangıçta çözdüğü için ardından `docker compose restart nginx` çalıştırılır.

## Uygulama katmanları

```mermaid
flowchart TB
    main["main.py<br/>FastAPI, SessionMiddleware, StaticFiles"]
    routes["routes/<br/>auth_routes, equipment_routes, loan_routes, admin_routes"]
    templates["templates/<br/>Jinja2 sayfaları"]
    auth["auth.py<br/>bcrypt, oturumdaki kullanıcı"]
    services["services.py<br/>ödünç, iade, bakım, gecikme kontrolü"]
    models["models.py<br/>User, Equipment, Loan, EquipmentStatus"]
    database["database.py<br/>engine, SessionLocal, Base"]
    config["config.py<br/>DATABASE_URL, SECRET_KEY"]
    main --> routes
    main --> config
    routes --> templates
    routes --> auth
    routes --> services
    auth --> models
    services --> models
    models --> database
    database --> config
```

| Bileşen | Görev |
|---|---|
| `main.py` | Uygulamayı kurar, açılışta eksik tabloları `create_all` ile oluşturur |
| `routes/` | HTTP isteklerini karşılar, yetkiyi her uç noktada açıkça kontrol eder |
| `services.py` | Durum geçişlerini ve ödünç kurallarını uygular |
| `models.py` | Üç tabloyu ve dört ekipman durumunu tanımlar |
| `database.py` | Bağlantı havuzunu `pool_size=5`, `max_overflow=5` ile kurar |
| `config.py` | `DATABASE_URL` ve `SECRET_KEY` yoksa uygulamayı başlatmaz |
