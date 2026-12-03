# Run the Grade Management System on an Ubuntu server

Works on Ubuntu 22.04 LTS, 24.04 LTS and newer (64-bit). You need a user with `sudo`.
`SERVER_IP` below = the IP address of your server.

## 0. Send the zip to the server (run this on YOUR computer)

```bash
scp Grade_Management_System_Project.zip YOUR_USER@SERVER_IP:~/
ssh YOUR_USER@SERVER_IP
```

(Or upload it with WinSCP / FileZilla.) All the next commands are run **on the server**.

## 1. Install Docker Engine + Docker Compose (official Docker repository)

```bash
# remove old/unofficial Docker packages (it is fine if apt says none are installed)
sudo apt remove -y $(dpkg --get-selections docker.io docker-compose docker-compose-v2 docker-doc podman-docker containerd runc 2>/dev/null | cut -f1)

# add Docker's official apt repository
sudo apt update
sudo apt install -y ca-certificates curl unzip
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}") stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt update

# install Docker Engine and the Compose plugin ("docker compose")
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

# check
sudo systemctl status docker --no-pager
sudo docker --version
sudo docker compose version
sudo docker run --rm hello-world
```

**Shortcut with Ubuntu's own packages** (older version, but simpler; the package names are
`docker.io` and `docker-compose-v2` — do NOT use this together with the commands above):

```bash
sudo apt update
sudo apt install -y docker.io docker-compose-v2 unzip
sudo systemctl enable --now docker
sudo docker compose version
```

(Optional) use `docker` without `sudo` — log out and in again after this, then you can drop `sudo`
from every command below:

```bash
sudo usermod -aG docker $USER
```

## 2. Unzip the bundle

```bash
cd ~
unzip Grade_Management_System_Project.zip -d gms
cd gms/grade-management-system
ls
```

The zip contains: `grade-management-system/` (the code), `documents/` (Word files, diagrams),
`screenshots/`, and this guide.

## 3. Create the settings file `.env`

```bash
cp .env.example .env

# put a random database password and a random secret key in .env
sed -i "s/^POSTGRES_PASSWORD=.*/POSTGRES_PASSWORD=$(openssl rand -hex 16)/" .env
sed -i "s/^SECRET_KEY=.*/SECRET_KEY=$(openssl rand -hex 32)/" .env

# look at the result (optional, you can also edit it with: nano .env)
cat .env
```

Keep `SESSION_COOKIE_SECURE=false` while you use plain `http://`. Only set it to `true` if you put
HTTPS in front of the site.
(If you edit the database password by hand, do not use the characters `@ : / ?`.)

## 4. Start the application

```bash
sudo docker compose up --build -d
```

The first start downloads PostgreSQL and builds the image (about 1–3 minutes). Then check it:

```bash
sudo docker compose ps                 # both services must be "Up", app "healthy"
sudo docker compose logs -f app        # live logs, press Ctrl+C to leave (the app keeps running)
curl http://localhost:8000/health      # must answer {"status":"ok"}
```

In the logs you should see `Tables are ready.`, `Demo data inserted.` and `Starting gunicorn`.

## 5. Open the website

Find the IP of the server (or use the one your provider gave you):

```bash
hostname -I
```

Open **http://SERVER_IP:8000** in your browser and log in:

| Role | Email | Password |
|---|---|---|
| Professor | prof.martin@school.lu | Prof123! |
| Professor | prof.dupont@school.lu | Prof123! |
| Student | alex.student@school.lu | Student123! |
| Student | emma.student@school.lu | Student123! |
| Student | lucas.student@school.lu | Student123! |
| Student | sofia.student@school.lu | Student123! (no grades yet) |

**If you cannot open the page:**

```bash
# if the ufw firewall is enabled (check with: sudo ufw status)
sudo ufw allow 8000/tcp
```

Docker publishes port 8000 by itself and this normally bypasses ufw, so the rule above is only a
precaution. On a cloud server (OVH, Hetzner, Azure, AWS...) also open **TCP port 8000** in the
provider's firewall / security group. To use another port, set `APP_PORT=8080` in `.env` and run
`sudo docker compose up -d` again.

## 6. Everyday commands (run inside `gms/grade-management-system`)

```bash
sudo docker compose ps                 # state of the services
sudo docker compose logs -f app        # application logs
sudo docker compose logs db            # database logs
sudo docker compose restart app        # restart only the web app
sudo docker compose stop               # stop (the data is kept)
sudo docker compose start              # start again
sudo docker compose down               # stop and remove the containers (the data is kept)
sudo docker compose down -v            # RESET: also deletes the database (demo data is created again at next start)
sudo docker compose up --build -d      # rebuild and start after you changed the code
```

Start automatically after a server reboot: the containers use `restart: unless-stopped` and Docker
starts with Ubuntu, so nothing more is needed.

## 7. Run the automatic tests

The tests start their own throw-away PostgreSQL, run, and delete everything (29 tests should pass):

```bash
sudo docker compose -f docker-compose.test.yml up --build --abort-on-container-exit --exit-code-from tests
sudo docker compose -f docker-compose.test.yml down -v
```

## Update from an older version (keep your data)

Use this if an older version is already installed in `~/PM-project-main` (from GitHub) or in
`~/gms/grade-management-system` (from the bundle). The database and your `.env` settings are kept.
**Never use `down -v` when updating**, because that deletes the database.

```bash
# 1. Go to the old project and stop it (the data is kept)
cd ~/PM-project-main
sudo docker compose down

# 2. Keep the old folder as a backup
cd ~
mv PM-project-main PM-project-main-old

# 3. Download the new version from GitHub
wget -O main.zip https://github.com/RGF21/PM-project/archive/refs/heads/main.zip
unzip main.zip

# 4. Copy your old settings into the new folder
#    (if it says the file does not exist, skip it: you never created a .env)
cp PM-project-main-old/.env PM-project-main/.env

# 5. Build and start the new version
cd ~/PM-project-main
sudo docker compose up --build -d

# 6. Check that it works
sudo docker compose ps
curl http://localhost:8000/health
```

The new folder has the same name as the old one, so Docker uses the same database and all grades
are kept. The tables did not change between the versions. If your old folder has another name
(for example `gms/grade-management-system`), use that name in step 2 and give the new folder the
same name too.

## 8. Problems?

| Problem | What to do |
|---|---|
| `permission denied ... docker.sock` | Put `sudo` before the command (or do the optional `usermod` step and log in again). |
| `port is already allocated` on 8000 | Set `APP_PORT=8080` in `.env`, then `sudo docker compose up -d`. |
| Page does not open from your PC | Check `sudo docker compose ps`, then the ufw / provider firewall (step 5). |
| You changed `POSTGRES_PASSWORD` after the first start and the app cannot connect | The database keeps the old password: `sudo docker compose down -v` then `sudo docker compose up --build -d` (this deletes the data). |
| Something else | `sudo docker compose logs app` and `sudo docker compose logs db` show the error. |

## 9. Remove everything (optional)

```bash
cd ~/gms/grade-management-system
sudo docker compose down -v --rmi local
cd ~ && rm -rf gms Grade_Management_System_Project.zip
```
