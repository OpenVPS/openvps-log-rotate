# openvps-log-rotate

أداة بسيطة تدوّر ملفات اللوج الكبيرة وتضغطها. لو الملف أكبر من الحد، تنسخه لـ `file.1.gz`، وتزحزح النسخ القديمة، وتفرّغ الملف الأصلي في مكانه عشان الخدمة تكمل كتابة. بايثون 3 بدون مكتبات.

Rotates and compresses big log files. Pure Python 3, no dependencies. The original is truncated in place so running services keep their file handle.

## التثبيت / Install

```bash
git clone https://github.com/OpenVPS/openvps-log-rotate.git
cd openvps-log-rotate
```

## الاستخدام / Usage

```bash
python3 log_rotate.py --dry-run /var/log/myapp.log
python3 log_rotate.py --max-mb 100 --keep 7 /var/log/myapp.log /var/log/nginx/access.log
```

- `--max-mb`: الحد بالميجابايت (الافتراضي 50) / size limit in MB.
- `--keep`: عدد النسخ المضغوطة (الافتراضي 5) / compressed copies to keep.
- `--dry-run`: يعرض بس من غير تغيير / show only, change nothing.

ملحوظة: التفريغ في المكان ممكن يضيّع سطور تتكتب بين النسخ والتفريغ. جرّب بـ `--dry-run` الأول.

Note: truncating in place can lose lines written between the copy and the truncate. Try `--dry-run` first.

## كل يوم بـ cron / Daily cron

```bash
0 3 * * * python3 /opt/openvps-log-rotate/log_rotate.py /var/log/myapp.log
```

## الترخيص / License

MIT
