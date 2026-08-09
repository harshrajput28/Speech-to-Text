# 🌐 Deployment Guide - Speech-to-Text Studio Live Hosting

This guide provides step-by-step instructions for hosting your Speech-to-Text Studio web application live on the public internet.

---

## ⚡ Method 1: Instant Live Access via ngrok (Fastest - 2 Minutes)

If you want to access your app live **right now** from your smartphone or share it with others while running `python app.py` on your computer:

1. Download & Install [ngrok](https://ngrok.com/download) (or use localtunnel).
2. Start your app locally:
   ```bash
   python app.py
   ```
3. In a new terminal window, expose port 5000:
   ```bash
   ngrok http 5000
   ```
4. Copy the generated `https://xxxx.ngrok-free.app` URL and open it on any device!

---

## ☁️ Method 2: Deploy Free on Render.com (Recommended for Permanent Cloud Hosting)

[Render](https://render.com) offers free cloud web hosting with automatic HTTPS.

### Steps:
1. **Push your code to GitHub**:
   ```bash
   git init
   git add .
   git commit -m "Initial commit for Speech-to-Text app"
   git branch -M main
   git remote add origin https://github.com/YOUR_USERNAME/Speech-to-Text.git
   git push -u origin main
   ```

2. **Deploy on Render**:
   - Go to [render.com](https://render.com) and sign in.
   - Click **New +** -> **Web Service**.
   - Connect your GitHub repository `Speech-to-Text`.
   - Configure the following settings:
     - **Name**: `speech-to-text-studio`
     - **Environment**: `Python 3`
     - **Build Command**: `pip install -r requirements.txt`
     - **Start Command**: `gunicorn app:app --timeout 180 --workers 2`
   - Click **Create Web Service**.

Render will automatically build your app and give you a live URL like `https://speech-to-text-studio.onrender.com`.

---

## 🤗 Method 3: Deploy Free on Hugging Face Spaces

Hugging Face Spaces provides free hosting optimized for AI/Whisper applications.

### Steps:
1. Go to [huggingface.co/spaces](https://huggingface.co/spaces) and click **Create new Space**.
2. Select **Docker** or **Gradio/Streamlit** SDK.
3. Upload your repository files.
4. Your Space will build and generate a live URL.

---

## 🖥️ Method 4: Deploy on Linux VPS (Ubuntu / AWS EC2 / DigitalOcean)

For dedicated full-control hosting on an Ubuntu server:

1. **SSH into your VPS** and install dependencies:
   ```bash
   sudo apt update && sudo apt install -y python3-pip python3-venv nginx ffmpeg
   ```
2. **Clone repo & create virtual environment**:
   ```bash
   git clone https://github.com/YOUR_USERNAME/Speech-to-Text.git
   cd Speech-to-Text
   python3 -m venv venv
   source venv/bin/venv/activate
   pip install -r requirements.txt
   ```
3. **Set up Systemd Service** (`/etc/systemd/system/stt.service`):
   ```ini
   [Unit]
   Description=Speech to Text Flask Application
   After=network.target

   [Service]
   User=ubuntu
   WorkingDirectory=/home/ubuntu/Speech-to-Text
   ExecStart=/home/ubuntu/Speech-to-Text/venv/bin/gunicorn app:app --bind 127.0.0.1:5000 --timeout 180 --workers 2

   [Install]
   WantedBy=multi-user.target
   ```
4. **Start & Enable Service**:
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl start stt
   sudo systemctl enable stt
   ```
5. **Configure Nginx & SSL Certbot**:
   ```bash
   sudo certbot --nginx -d yourdomain.com
   ```
