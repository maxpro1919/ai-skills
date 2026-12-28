# 桌面端 TOTP 验证器（不依赖手机）

用户手机用不了时，用这个方案。全程离线、零第三方依赖、零安装（只要有 Python）。

## 为什么可行

TOTP = `HMAC-SHA1(种子, floor(时间/30))` 取动态截断 → 6 位数字。**纯算法，不需要任何 App**。
真实验证：RFC 6238 官方 6 组向量全部通过（见下）。

## 核心实现（stdlib）

```python
import base64, hashlib, hmac, re, struct, time

B32 = re.compile(r"[^A-Za-z2-7]")

def b32bytes(seed):
    s = B32.sub("", seed).upper()          # 去掉空格/全角空格/横线
    s += "=" * ((8 - len(s) % 8) % 8)      # 补齐 padding
    return base64.b32decode(s)

def totp(seed, at=None, digits=6, period=30):
    t = time.time() if at is None else at
    mac = hmac.new(b32bytes(seed), struct.pack(">Q", int(t // period)), hashlib.sha1).digest()
    off = mac[-1] & 0x0F
    code = struct.unpack(">I", mac[off:off + 4])[0] & 0x7FFFFFFF
    return str(code % 10 ** digits).zfill(digits)
```

自测向量（`seed = base32(b"12345678901234567890")`，8 位）：
`59→94287082`、`1111111109→07081804`、`1111111111→14050471`、`1234567890→89005924`、
`2000000000→69279037`、`20000000000→65353130`。

## 关键设计点

1. **种子从用户已有的密钥本里读**（解析含「种子」的行，取**最后一条**能解析出 ≥16 位 base32 的）→ 换绑后填了新种子，工具自动用新的，无需改代码。
2. **窗口里放一个「临时种子」输入框** → 换绑过程中拿到新种子可立即试码，不必先改文件。
3. **每 30 秒重读一次文件** → 外部改了种子立即生效。
4. **没有 tkinter 时降级为命令行滚动显示**（`try: import tkinter except ImportError`）。
5. **种子的自检模式只输出「长度 / 组数 / 剩余秒数」，不打印验证码** —— 避免把凭据再写进日志。

## Windows 双击启动的坑（`.bat`）

- `.bat` 内容**纯 ASCII**，否则非 ASCII 路径/中文会乱码（文件名用中文没问题，**内容**不行）。
- 用 `%~dp0` 定位同目录脚本，不写字面路径。
- 依次回退：`pyw → py → pythonw → python`（`py` 启动器在不同用户下可能看不到已注册的解释器）。

```bat
@echo off
chcp 65001 >nul
cd /d "%~dp0"
where pyw >nul 2>nul && (start "" pyw -3 totp.py & exit /b)
where py   >nul 2>nul && (start "" py -3 totp.py & exit /b)
where pythonw >nul 2>nul && (start "" pythonw totp.py & exit /b)
where python  >nul 2>nul && (start "" python totp.py & exit /b)
echo No Python found on this PC.
pause
```

交付前自测三连（不要只交不测）：
`python -m py_compile totp.py` → `python totp.py --selftest` → `python totp.py --check`
GUI 可用性：`python -c "import tkinter as tk; r=tk.Tk(); r.after(1200, r.destroy); r.mainloop(); print('ok')"`

## 交付位置

放进用户家目录的子文件夹（如 `~/验证器/`），**不放 git 仓库、不放 OneDrive**（与密钥本同区）。
