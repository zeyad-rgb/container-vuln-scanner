# تثبيت Trivy على النظام المحلي

## الطريقة 1: استخدام apt (إذا كان متوفراً)

```bash
sudo apt update
sudo apt install -y trivy
```

## الطريقة 2: تثبيت من Aqua Security Repository (موصى به)

```bash
# إضافة GPG key
sudo mkdir -m 600 -p /etc/apt/keyrings
curl -fsSL https://aquasecurity.github.io/trivy-repo/deb/public.key | sudo gpg --dearmor -o /etc/apt/keyrings/trivy.gpg

# إضافة repository
echo "deb [signed-by=/etc/apt/keyrings/trivy.gpg] https://aquasecurity.github.io/trivy-repo/deb $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/trivy.list

# تحديث وتثبيت
sudo apt update
sudo apt install -y trivy
```

## الطريقة 3: تثبيت من .deb package مباشرة

```bash
# تحميل أحدث إصدار
wget https://github.com/aquasecurity/trivy/releases/latest/download/trivy_0.68.2_Linux-64bit.deb

# تثبيت
sudo dpkg -i trivy_0.68.2_Linux-64bit.deb

# إصلاح أي dependencies مفقودة
sudo apt-get install -f
```

## التحقق من التثبيت

```bash
trivy --version
```



