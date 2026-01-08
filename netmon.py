# ================= AUTO DEPENDENCY INSTALL =================
import sys, subprocess, importlib.util, warnings, time, socket

dependencies = {
    "speedtest-cli": "speedtest",
    "requests": "requests",
    "dnspython": "dns",
    "psutil": "psutil",
    "geopy": "geopy",
    "rich": "rich"
}

def module_exists(m):
    return importlib.util.find_spec(m) is not None

def pip_install(pkg):
    subprocess.check_call([sys.executable, "-m", "pip", "install", pkg])

for pkg, mod in dependencies.items():
    if not module_exists(mod):
        print(f"[+] Installing: {pkg}")
        pip_install(pkg)

warnings.filterwarnings("ignore")

# ================= IMPORTS =================
import speedtest, requests, dns.resolver, psutil
from geopy.distance import geodesic
from rich.console import Console
from rich.table import Table

console = Console()
INDIA_COORDS = (28.6139, 77.2090)

# ================= SAFE RETRY =================
def retry(func, tries=3):
    for _ in range(tries):
        try:
            return func()
        except:
            time.sleep(2)
    return None

# ================= SPEED TEST =================
def speed_test():
    st = speedtest.Speedtest()
    st.get_best_server()

    download_mbps = st.download() / 1_000_000
    upload_mbps   = st.upload() / 1_000_000

    download_mbs = download_mbps / 8
    upload_mbs   = upload_mbps / 8

    return download_mbps, upload_mbps, download_mbs, upload_mbs, st.results.ping

# ================= IP INFO =================
def ip_info():
    data = requests.get("https://ipinfo.io/json", timeout=10).json()
    lat, lon = map(float, data["loc"].split(","))
    dist = geodesic(INDIA_COORDS, (lat, lon)).km
    return data.get("ip"), data.get("org"), data.get("country"), dist

# ================= DNS TEST =================
def dns_test():
    servers = {
        "Google": "8.8.8.8",
        "Cloudflare": "1.1.1.1",
        "Quad9": "9.9.9.9"
    }
    results = []
    for name, ip in servers.items():
        r = dns.resolver.Resolver(configure=False)
        r.nameservers = [ip]
        start = time.time()
        try:
            r.resolve("google.com", "A")
            results.append(f"{name}:{(time.time()-start)*1000:.1f}ms")
        except:
            results.append(f"{name}:FAIL")
    return results

# ================= SECURITY CHECK =================
def security_check():
    notes = []
    risk = "LOW"

    try:
        if any(tag in iface.lower() for iface in psutil.net_if_addrs()
               for tag in ("tun", "vpn", "ppp", "wireguard")):
            notes.append("VPN / Tunnel Detected")
            risk = "MEDIUM"
    except:
        notes.append("Interface Check Restricted")

    try:
        ip = socket.gethostbyname(socket.gethostname())
        if ip.startswith(("10.", "192.168.", "172.")):
            notes.append("Private NAT IP")
        else:
            notes.append("Public IP")
            risk = "MEDIUM"
    except:
        notes.append("Local IP Check Failed")

    if any("FAIL" in d for d in dns_test()):
        notes.append("DNS Resolver Issue")
        risk = "MEDIUM"
    else:
        notes.append("DNS OK")

    return notes, risk

# ================= NETWORK ACTIVITY =================
def live_network_activity():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(2)
        start = time.time()
        s.connect(("8.8.8.8", 53))
        latency = (time.time() - start) * 1000
        s.close()

        if latency < 50:
            return "HIGH", "FAST"
        elif latency < 120:
            return "MEDIUM", "STABLE"
        else:
            return "LOW", "SLOW"
    except:
        return "NONE", "OFFLINE"

# ================= VIDEO STREAM TEST =================
def video_test():
    url = "https://www.google.com/images/branding/googlelogo/2x/googlelogo_color_272x92dp.png"
    try:
        start = time.time()
        r = requests.get(url, timeout=10)
        speed_mbs = len(r.content) / (time.time() - start) / 1_000_000
        speed_mbps = speed_mbs * 8

        if speed_mbs > 5:
            quality = "4K Ready"
        elif speed_mbs > 2:
            quality = "HD Ready"
        else:
            quality = "Low Quality"

        return f"{speed_mbps:.2f} Mbps | {speed_mbs:.2f} MB/s ({quality})"
    except:
        return "FAILED"

# ================= SERVER TEST =================
def server_test():
    hosts = {
        "Google": "google.com",
        "Cloudflare": "cloudflare.com",
        "AWS": "amazon.com"
    }
    out = []
    for name, host in hosts.items():
        try:
            start = time.time()
            socket.gethostbyname(host)
            out.append(f"{name}:{(time.time()-start)*1000:.1f}ms")
        except:
            out.append(f"{name}:FAIL")
    return out

# ================= HEALTH SCORE =================
def health_score(ping, dns):
    score = 100
    if ping > 100:
        score -= 20
    if any("FAIL" in d for d in dns):
        score -= 20
    return score

# ================= DASHBOARD =================
def dashboard():
    d_mbps, u_mbps, d_mbs, u_mbs, ping = retry(speed_test)
    ip, isp, country, dist = retry(ip_info)
    dnsr = dns_test()
    sec, risk = security_check()
    activity, speed_state = live_network_activity()
    video = video_test()
    servers = server_test()

    try:
        connections = len(psutil.net_connections(kind="inet"))
    except:
        connections = "Restricted"

    score = health_score(ping, dnsr)

    table = Table(title="📡 ANDROID NETWORK MONITOR (TERMUX)", show_lines=True)
    table.add_column("Parameter", style="cyan")
    table.add_column("Value", style="green")

    table.add_row("Download Speed", f"{d_mbps:.2f} Mbps | {d_mbs:.2f} MB/s")
    table.add_row("Upload Speed", f"{u_mbps:.2f} Mbps | {u_mbs:.2f} MB/s")
    table.add_row("Ping", f"{ping:.1f} ms")
    table.add_row("Network Activity", f"{activity} ({speed_state})")
    table.add_row("Public IP", ip)
    table.add_row("ISP", isp)
    table.add_row("Country", country)
    table.add_row("Distance from India", f"{dist:.1f} km")
    table.add_row("Active Connections", str(connections))
    table.add_row("DNS Test", " | ".join(dnsr))
    table.add_row("Security Risk", risk)
    table.add_row("Security Notes", ", ".join(sec))
    table.add_row("Video Streaming", video)
    table.add_row("Global Servers", " | ".join(servers))
    table.add_row("Network Health Score", f"{score}/100")

    console.print(table)

# ================= MAIN =================
if __name__ == "__main__":
    dashboard()
