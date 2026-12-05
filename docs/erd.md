# Varlık-İlişki Diyagramı

Veritabanında üç tablo vardır. Bir kullanıcının birden çok ödüncü, bir ekipmanın da zaman içinde birden çok ödüncü olabilir. Aynı anda en fazla bir aktif ödünç kuralı uygulama katmanında, ekipman satırı kilitlenerek ve `equipment.status` alanı kontrol edilerek sağlanır.

```mermaid
erDiagram
    users ||--o{ loans : "ödünç alır"
    equipment ||--o{ loans : "ödünç verilir"

    users {
        integer id PK
        varchar full_name "120"
        varchar email UK "190, indeksli"
        varchar password_hash "60, bcrypt"
        varchar role "20, student veya admin"
    }

    equipment {
        integer id PK
        varchar name "120"
        varchar category "60"
        varchar serial_no UK "60"
        varchar lab_name "80"
        varchar status "20, AVAILABLE, ON_LOAN, OVERDUE, MAINTENANCE"
    }

    loans {
        integer id PK
        integer user_id FK "indeksli"
        integer equipment_id FK "indeksli"
        timestamptz borrowed_at
        timestamptz due_date "borrowed_at + 3, 7 veya 14 gün"
        timestamptz returned_at "boşsa ödünç aktiftir"
    }
```

Tablolar `Base.metadata.create_all()` ile oluşturulur. Migration aracı kullanılmaz. Tüm zaman damgaları `TIMESTAMP WITH TIME ZONE` tipindedir ve UTC olarak yazılır.
