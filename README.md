# Laboratuvar Ekipman Ödünç Takip Sistemi

Üniversite laboratuvarlarındaki ekipmanların öğrencilere ödünç verilmesini, iade edilmesini ve geciken iadelerin takibini yöneten web uygulaması. FastAPI, PostgreSQL ve Nginx ile Docker Compose üzerinde çalışır.

Seed script ile gelen örnek hesaplar:

| Rol | E-posta | Şifre |
|---|---|---|
| Admin | admin@labequ.local | admin123 |
| Öğrenci | ayse@labequ.local | ogrenci123 |
| Öğrenci | mehmet@labequ.local | ogrenci123 |

## Yerel çalıştırma

Uygulama host makinede Uvicorn ile, veritabanı Docker içinde çalışır. Veritabanı `127.0.0.1:5436` adresinden erişilir.

PowerShell:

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

Uygulama `http://127.0.0.1:8000` adresinde açılır.

## Docker ile çalıştırma

Tüm yığın üç servisten oluşur: `nginx`, `web` ve `db`. Dışarıya yalnızca nginx'in 80 portu açılır.

`.env` dosyasında `SECRET_KEY` ve `POSTGRES_PASSWORD` değerleri değiştirilir. `POSTGRES_PASSWORD` bağlantı adresinin içine yazıldığı için `@`, `/`, `:` ve `#` karakterlerini içermemelidir.

PowerShell:

```powershell
Copy-Item .env.example .env
docker compose up -d --build
docker compose exec web python -m scripts.seed
docker compose up -d --scale web=3
docker compose restart nginx
docker compose ps
```

Uygulama `http://127.0.0.1` adresinde açılır.

**Önemli:** Nginx `web` adını yalnızca başlangıçta çözer. Replika sayısı her değiştiğinde `docker compose restart nginx` çalıştırılmazsa yeni replikalara istek gitmez.

Durdurmak için `docker compose down`, verileri de silmek için `docker compose down -v` kullanılır.

## Azure VM kurulumu

Hedef: Ubuntu 24.04 LTS, `Standard_B1s` (1 vCPU, 1 GB RAM). Ağ güvenlik grubu yalnızca 22 ve 80 portlarına izin verir.

### 1. VM oluşturma

Komutlar Windows makinede Azure CLI ile çalışır. Azure CLI kurulduktan sonra yeni bir terminal açılır. `az login` MFA hatası verirse hata mesajındaki dizin kimliğiyle `az login --tenant <dizin kimliği>` kullanılır.

Azure for Students aboneliği yalnızca belirli bölgelere izin verir. İzinli bölgeler `az policy assignment list` ile, B1s'in o bölgede sunulup sunulmadığı `az vm list-skus` ile görülür. Çıktı boşsa veya `Restrictions` sütunu `None` değilse başka bir izinli bölge denenir. Bu projenin aboneliğinde B1s sunan tek izinli bölge `denmarkeast` çıktı.

PowerShell:

```powershell
winget install -e --id Microsoft.AzureCLI
az login
$Rg = "labequ-rg"
$Vm = "labequ-vm"
$Location = "denmarkeast"
az policy assignment list --query "[].parameters.listOfAllowedLocations.value" --output tsv
az vm list-skus --location $Location --size Standard_B1s --resource-type virtualMachines --output table
az group create --name $Rg --location $Location
az vm create --resource-group $Rg --name $Vm --image Canonical:ubuntu-24_04-lts:server:latest --size Standard_B1s --admin-username azureuser --ssh-key-type ed25519 --generate-ssh-keys --public-ip-sku Standard
az vm open-port --resource-group $Rg --name $Vm --port 80 --priority 1010
$Ip = az vm show --show-details --resource-group $Rg --name $Vm --query publicIps --output tsv
ssh azureuser@$Ip
```

`az vm create` yalnızca 22 portuna izin veren bir ağ güvenlik grubu oluşturur, `az vm open-port` buna 80 portunu ekler.

### 2. Swap ve güvenlik duvarı

1 GB RAM yetersiz kaldığında sistemin çökmemesi için 2 GB swap açılır ve `/etc/fstab` dosyasına yazılarak kalıcı yapılır.

VM üzerinde, bash:

```bash
sudo fallocate -l 2G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
free -h
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw --force enable
sudo ufw status
```

### 3. Docker ve uygulama

Kullanıcı `docker` grubuna eklendikten sonra grubun geçerli olması için SSH oturumu kapatılıp yeniden açılır.

VM üzerinde, bash:

```bash
sudo apt update && sudo apt install -y docker.io docker-compose-v2 git
sudo usermod -aG docker $USER
exit
```

Yeniden bağlandıktan sonra, bash:

```bash
git clone https://github.com/Boran-Sert/lab-equipment-loan-tracker.git
cd lab-equipment-loan-tracker
cp .env.example .env
sed -i "s/^SECRET_KEY=.*/SECRET_KEY=$(openssl rand -hex 32)/" .env
sed -i "s/^POSTGRES_PASSWORD=.*/POSTGRES_PASSWORD=$(openssl rand -hex 16)/" .env
docker compose up -d --build
docker compose exec web python -m scripts.seed
docker compose up -d --scale web=3
docker compose restart nginx
docker compose ps
```

Uygulama `http://<VM genel IP adresi>` adresinde açılır. Konteynerler `restart: unless-stopped` ile tanımlı olduğu için VM yeniden başladığında yığın kendiliğinden geri gelir.

### Kaynakları silme

Ders bittiğinde kredinin harcanmaması için tüm kaynak grubu silinir.

PowerShell:

```powershell
az group delete --name labequ-rg --yes --no-wait
```

## Deneylerin çalıştırılması

Yük testi Locust ile yapılır. Locust VM üzerinde değil, Windows geliştirme makinesinde çalışır; böylece yük üreticisi VM'nin 1 GB belleğini kullanmaz. Locust Docker imajına girmesin diye `requirements.txt` içinde yer almaz, yalnızca yerel venv'e kurulur.

PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
uv pip install locust==2.48.0
powershell -ExecutionPolicy Bypass -File .\experiments\run_experiments.ps1 -VmIp <VM genel IP adresi>
```

Betik altı koşuyu sırayla çalıştırır: 10, 50 ve 100 eşzamanlı kullanıcı, her biri `web=1` ve `web=3` ile. Her koşu 2 dakika sürer. Betiğin yaptıkları:

1. VM'de veritabanının `pg_dump` yedeğini `~/backup_<tarih>.sql` dosyasına alır.
2. Replika sayısını `docker compose up -d --scale web=<N>` ile ayarlar ve nginx'i yeniden başlatır.
3. Her koşudan önce `experiments/reset_test_loans.sql` ile Locust'un kullandığı dört test hesabının ödünçlerini siler ve 30 saniye bekler. Böylece ödünç geçmişi koşudan koşuya büyümez.
4. VM'de `scripts/collect_stats.sh` ile `docker stats` kaydını başlatır, Locust'u headless çalıştırır, kaydı durdurur ve CSV dosyasını `scp` ile indirir.

Senaryo (`experiments/locustfile.py`): rastgele bir test öğrencisiyle giriş yapılır, ekipman listesi açılır, müsait bir ekipman 7 günlüğüne ödünç alınır ve hemen iade edilir. Her sanal kullanıcı adımlar arasında 1-3 saniye bekler.

Sonuçlar `experiments/results/` altına yazılır:

| Dosya | İçerik |
|---|---|
| `locust_<N>users_web<R>_stats.csv` | Uç nokta başına istek sayısı, hata, ortalama ve yüzdelik yanıt süreleri, RPS |
| `locust_<N>users_web<R>_stats_history.csv` | Koşu boyunca birkaç saniyede bir alınan aynı metrikler |
| `locust_<N>users_web<R>_failures.csv` | Hatalı isteklerin dökümü |
| `dockerstats_<N>users_web<R>.csv` | Konteyner başına CPU ve bellek kullanımı |
