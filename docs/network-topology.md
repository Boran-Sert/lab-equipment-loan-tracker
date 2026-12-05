# Ağ Topolojisi

Sistem Azure for Students aboneliğinde tek bir sanal makinede çalışır. Dışarıdan yalnızca 22 (SSH) ve 80 (HTTP) portlarına erişilir. Bu kural iki katmanda uygulanır: Azure ağ güvenlik grubu (NSG) ve VM içindeki UFW. Konteynerler Docker'ın oluşturduğu özel bir bridge ağında birbirini servis adıyla bulur.

```mermaid
flowchart TB
    internet(("İnternet"))
    dev["Geliştirme makinesi<br/>Windows 11, Locust"]
    subgraph azure["Azure, denmarkeast bölgesi, labequ-rg kaynak grubu"]
        ip["Statik genel IP"]
        nsg["Ağ güvenlik grubu (NSG)<br/>izin: 22/tcp, 80/tcp"]
        subgraph vm["labequ-vm: Ubuntu 24.04, Standard_B1s, 1 vCPU, 1 GB RAM, 2 GB swap"]
            ufw["UFW<br/>izin: 22/tcp, 80/tcp"]
            sshd["sshd :22"]
            subgraph dockerhost["Docker Engine"]
                subgraph labnet["bridge ağı: labnet"]
                    nginx["nginx<br/>yayınlanan port 80:80"]
                    web["web-1, web-2, web-3<br/>expose 8000"]
                    db["db<br/>5432, yalnızca ağ içi"]
                end
                pgdata[("pgdata volume")]
            end
        end
    end
    internet -- "HTTP" --> ip
    dev -- "HTTP :80 ve SSH :22" --> ip
    ip --> nsg
    nsg --> ufw
    ufw -- ":22" --> sshd
    ufw -- ":80" --> nginx
    nginx -- "web:8000, Docker DNS" --> web
    web -- "db:5432" --> db
    db --- pgdata
```

| Bileşen | Port | Dışarıdan erişim |
|---|---|---|
| nginx | 80 | Var, host makineye `80:80` ile yayınlanır |
| web | 8000 | Yok, yalnızca `expose` ile ağ içinde açıktır |
| db | 5432 | Yok |
| sshd | 22 | Var, Ed25519 SSH anahtarı ile |

Sanallaştırma katmanları:

| Katman | Teknoloji | Sanallaştırma türü |
|---|---|---|
| Sanal makine | Azure Hyper-V tabanlı B1s VM | Sunucu sanallaştırma |
| Konteyner | Docker, her servis ayrı konteynerde | Uygulama sanallaştırma |
| Ağ | Azure sanal ağı ve NSG, Docker bridge ağı ve gömülü DNS | Ağ sanallaştırma |
| Depolama | Azure yönetilen diski, Docker named volume, swap dosyası | Depolama sanallaştırma |
