import subprocess
import time
import os
import json
import threading
import zipfile

# Handle requests installation if missing
try:
    import requests
except ImportError:
    print("📦 Instalando 'requests' automáticamente...")
    subprocess.check_call(['pip', 'install', 'requests'])
    import requests

# ------------------------------------
#       COLORES ANSI
# ------------------------------------
class Colors:
    RESET = '\033[0m'
    BOLD = '\033[1m'
    
    # Colores de texto
    BLACK = '\033[30m'
    RED = '\033[31m'
    GREEN = '\033[32m'
    YELLOW = '\033[33m'
    BLUE = '\033[34m'
    MAGENTA = '\033[35m'
    CYAN = '\033[36m'
    WHITE = '\033[37m'
    
    # Colores brillantes
    BRIGHT_RED = '\033[91m'
    BRIGHT_GREEN = '\033[92m'
    BRIGHT_YELLOW = '\033[93m'
    BRIGHT_BLUE = '\033[94m'
    BRIGHT_MAGENTA = '\033[95m'
    BRIGHT_CYAN = '\033[96m'
    
    # Fondos
    BG_RED = '\033[41m'
    BG_GREEN = '\033[42m'
    BG_BLUE = '\033[44m'
    BG_MAGENTA = '\033[45m'
    BG_CYAN = '\033[46m'

# ------------------------------------
#       CONFIGURACIÓN PRINCIPAL
# ------------------------------------
MINECRAFT_VERSION = ""
SERVER_TYPE = "paper"  # "paper", "forge", "fabric"
SERVER_JAR = "server.jar"
WORLD_FOLDER = "world"
BACKUP_FOLDER = "backups"
LOG_FILE = "server.log"
PROPERTIES_FILE = "server.properties"

# Opciones nuevas
AUTO_BACKUP = True
AUTO_UPDATE = True
AUTO_CREATE_PROPERTIES = True

JAVA_ARGS = [
    "-Xms2G", "-Xmx13G",
    "-XX:+UseG1GC",
    "-XX:+ParallelRefProcEnabled",
    "-XX:MaxGCPauseMillis=200",
    "-XX:+UnlockExperimentalVMOptions",
    "-XX:+DisableExplicitGC",
    "-XX:+AlwaysPreTouch",
    "-XX:G1NewSizePercent=30",
    "-XX:G1MaxNewSizePercent=40",
    "-XX:G1HeapRegionSize=16M",
    "-XX:G1ReservePercent=20",
    "-XX:G1HeapWastePercent=5",
    "-XX:G1MixedGCCountTarget=4",
    "-XX:InitiatingHeapOccupancyPercent=15",
    "-XX:SurvivorRatio=32",
    "-XX:+PerfDisableSharedMem",
    "-XX:MaxTenuringThreshold=1"
]

# ------------------------------------
#       FUNCIONES PRINCIPALES
# ------------------------------------

def check_java_installed():
    try:
        subprocess.run(['java', '-version'], stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
        print(f"{Colors.GREEN}✔ Java detectado.{Colors.RESET}")
        return True
    except:
        print(f"{Colors.RED}❌ Java no está instalado. Instala Java 21+.{Colors.RESET}")
        return False


def create_default_properties():
    """Crea un server.properties básico si no existe."""
    default = """
motd=§aServidor Survival
gamemode=survival
difficulty=hard
max-players=20
pvp=true
view-distance=10
simulation-distance=10
online-mode=true
enable-command-block=false
"""
    with open(PROPERTIES_FILE, "w") as f:
        f.write(default.strip())
    print(f"{Colors.GREEN}✔ server.properties creado automáticamente.{Colors.RESET}")


def check_files():
    if not os.path.exists("eula.txt"):
        with open("eula.txt", "w") as f:
            f.write("eula=true\n")
        print(f"{Colors.GREEN}✔ eula.txt creado.{Colors.RESET}")

    if not os.path.exists(PROPERTIES_FILE):
        if AUTO_CREATE_PROPERTIES:
            create_default_properties()
        else:
            print(f"{Colors.RED}❌ Falta server.properties{Colors.RESET}")
            return False

    return True


def backup_world():
    if not AUTO_BACKUP:
        print(f"{Colors.YELLOW}⏭ Backup desactivado.{Colors.RESET}")
        return

    if os.path.exists(WORLD_FOLDER):
        if not os.path.exists(BACKUP_FOLDER):
            os.makedirs(BACKUP_FOLDER)
        backup_name = f"{BACKUP_FOLDER}/backup_{time.strftime('%Y%m%d_%H%M%S')}.zip"

        print(f"{Colors.CYAN}🛡 Creando backup: {backup_name}{Colors.RESET}")
        with zipfile.ZipFile(backup_name, "w", zipfile.ZIP_DEFLATED) as zipf:
            for root, _, files in os.walk(WORLD_FOLDER):
                for file in files:
                    path = os.path.join(root, file)
                    arc = os.path.relpath(path, ".")
                    zipf.write(path, arc)
        print(f"{Colors.GREEN}✔ Backup completo\n{Colors.RESET}")
    else:
        print(f"{Colors.BLUE}ℹ No hay mundo para hacer backup.{Colors.RESET}")


def get_latest_build(version):
    """Obtiene el último build disponible de Paper."""
    url = f"https://api.papermc.io/v2/projects/paper/versions/{version}"

    try:
        data = requests.get(url).json()
        return data["builds"][-1]
    except:
        return None


def get_paper_versions():
    """Obtiene todas las versiones disponibles de Paper."""
    try:
        url = "https://api.papermc.io/v2/projects/paper"
        data = requests.get(url).json()
        return sorted(data["versions"], reverse=True)
    except:
        return []


def get_forge_versions():
    """Obtiene todas las versiones disponibles de Forge."""
    try:
        url = "https://files.minecraftforge.net/net/minecraftforge/forge/"
        # Esta es una API simplificada, necesitaría web scraping para versiones reales
        return ["1.21", "1.20.1", "1.20", "1.19.2", "1.18.2", "1.17.1", "1.16.5"]
    except:
        return []


def get_fabric_versions():
    """Obtiene todas las versiones disponibles de Fabric."""
    try:
        url = "https://meta.fabricmc.net/v2/versions/game"
        data = requests.get(url).json()
        return [v["version"] for v in data if v["stable"]][:15]
    except:
        return ["1.21", "1.20.1", "1.20", "1.19.3", "1.18.2"]


def download_paper(version):
    """Descarga Paper para la versión especificada."""
    print(f"{Colors.BRIGHT_CYAN}🔍 Buscando build para Paper {version}...{Colors.RESET}")
    build = get_latest_build(version)

    if build is None:
        print(f"{Colors.RED}❌ No se encontró versión de Paper {version}{Colors.RESET}")
        return False

    print(f"{Colors.BRIGHT_GREEN}📥 Build encontrado: {build}{Colors.RESET}")
    download_url = f"https://api.papermc.io/v2/projects/paper/versions/{version}/builds/{build}/downloads/paper-{version}-{build}.jar"

    try:
        print(f"{Colors.CYAN}⏳ Descargando Paper {version}...{Colors.RESET}")
        data = requests.get(download_url)
        data.raise_for_status()

        with open(SERVER_JAR, "wb") as f:
            f.write(data.content)

        print(f"{Colors.GREEN}✔ Paper {version} descargado.{Colors.RESET}")
        return True

    except Exception as e:
        print(f"{Colors.RED}❌ Error al descargar: {e}{Colors.RESET}")
        return False


def download_forge(version):
    """Descarga Forge para la versión especificada."""
    print(f"{Colors.BRIGHT_CYAN}🔍 Buscando Forge {version}...{Colors.RESET}")
    try:
        # Descarga el installer de Forge
        download_url = f"https://maven.minecraftforge.net/net/minecraftforge/forge/{version}-latest/forge-{version}-latest-installer.jar"
        print(f"{Colors.CYAN}⏳ Descargando Forge {version}...{Colors.RESET}")
        data = requests.get(download_url, timeout=10)
        data.raise_for_status()

        installer_name = f"forge-{version}-installer.jar"
        with open(installer_name, "wb") as f:
            f.write(data.content)

        print(f"{Colors.GREEN}✔ Forge {version} descargado.{Colors.RESET}")
        print(f"{Colors.YELLOW}⚠ Ejecuta: java -jar {installer_name} --installServer{Colors.RESET}")
        return True

    except Exception as e:
        print(f"{Colors.RED}❌ Error al descargar Forge: {e}{Colors.RESET}")
        return False


def download_fabric(version):
    """Descarga Fabric para la versión especificada."""
    print(f"{Colors.BRIGHT_CYAN}🔍 Buscando Fabric {version}...{Colors.RESET}")
    try:
        # Obtener versión del loader
        loader_url = "https://meta.fabricmc.net/v2/versions/loader"
        loader_data = requests.get(loader_url).json()
        loader_version = loader_data[0]["version"]

        # Obtener versión del installer
        installer_url = "https://meta.fabricmc.net/v2/versions/installer"
        installer_data = requests.get(installer_url).json()
        installer_version = installer_data[0]["version"]

        download_url = f"https://meta.fabricmc.net/v2/versions/loader/{version}/{loader_version}/server/jar"
        print(f"{Colors.CYAN}⏳ Descargando Fabric {version}...{Colors.RESET}")
        data = requests.get(download_url, timeout=10)
        data.raise_for_status()

        with open(SERVER_JAR, "wb") as f:
            f.write(data.content)

        print(f"{Colors.GREEN}✔ Fabric {version} descargado.{Colors.RESET}")
        return True

    except Exception as e:
        print(f"{Colors.RED}❌ Error al descargar Fabric: {e}{Colors.RESET}")
        return False


def run_server():
    global SERVER_TYPE, MINECRAFT_VERSION
    
    print(f"{Colors.BRIGHT_GREEN}🎮 Iniciando servidor...{Colors.RESET}")
    
    # Si no existe el servidor, descargarlo automáticamente
    if not os.path.exists(SERVER_JAR):
        print(f"{Colors.YELLOW}⚠ Servidor no encontrado. Descargando automáticamente...{Colors.RESET}")
        
        if not MINECRAFT_VERSION:
            print(f"{Colors.RED}❌ Selecciona una versión primero (opción 2️⃣).{Colors.RESET}")
            return
        
        # Descargar según el tipo de servidor
        if SERVER_TYPE == "paper":
            if not download_paper(MINECRAFT_VERSION):
                return
        elif SERVER_TYPE == "forge":
            if not download_forge(MINECRAFT_VERSION):
                return
        elif SERVER_TYPE == "fabric":
            if not download_fabric(MINECRAFT_VERSION):
                return
    
    if not os.path.exists(SERVER_JAR):
        print(f"{Colors.RED}❌ Error: El archivo {SERVER_JAR} no se pudo descargar.{Colors.RESET}")
        return
    
    print(f"{Colors.GREEN}✔ Usando servidor: {SERVER_TYPE.upper()} {MINECRAFT_VERSION}{Colors.RESET}")
    
    process = subprocess.Popen(
        ["java"] + JAVA_ARGS + ["-jar", SERVER_JAR, "nogui"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True
    )

    def log_output():
        for line in process.stdout:
            print(line.strip())
            with open(LOG_FILE, "a") as log:
                log.write(line)

    threading.Thread(target=log_output, daemon=True).start()

    while True:
        cmd = input(f"{Colors.BRIGHT_CYAN}> {Colors.RESET}")
        if cmd.lower() in ("stop", "exit"):
            process.stdin.write("stop\n")
            process.stdin.flush()
            break
        process.stdin.write(cmd + "\n")
        process.stdin.flush()


def menu_server_type():
    """Submenú para elegir tipo de servidor."""
    global SERVER_TYPE, MINECRAFT_VERSION

    print(f"\n{Colors.BRIGHT_CYAN}╔═══════════════════════════════════════╗{Colors.RESET}")
    print(f"{Colors.BRIGHT_CYAN}║{Colors.RESET}{Colors.BOLD}{Colors.BRIGHT_YELLOW}   Selecciona tipo de servidor{Colors.RESET}{Colors.BRIGHT_CYAN}   ║{Colors.RESET}")
    print(f"{Colors.BRIGHT_CYAN}╚═══════════════════════════════════════╝{Colors.RESET}")
    
    print(f"{Colors.BRIGHT_YELLOW}")
    print("  📄 1️⃣  Paper (Recomendado)")
    print("  ⚙️  2️⃣  Forge (Mods)")
    print("  🧵 3️⃣  Fabric (Mods ligeros)")
    print("  ↩️  4️⃣  Volver")
    print(f"{Colors.RESET}")

    op = input(f"{Colors.BRIGHT_MAGENTA}👉 Opción: {Colors.RESET}")

    if op == "1":
        menu_paper_versions()
    elif op == "2":
        menu_forge_versions()
    elif op == "3":
        menu_fabric_versions()
    elif op == "4":
        return
    else:
        print(f"{Colors.RED}❌ Opción inválida.{Colors.RESET}")
    
    menu_server_type()


def menu_paper_versions():
    """Menú para seleccionar versión de Paper."""
    global SERVER_TYPE, MINECRAFT_VERSION
    
    SERVER_TYPE = "paper"
    versions = get_paper_versions()
    
    if not versions:
        print(f"{Colors.RED}❌ No se pudieron obtener versiones de Paper.{Colors.RESET}")
        return
    
    print(f"\n{Colors.BRIGHT_CYAN}╔═══════════════════════════════════════╗{Colors.RESET}")
    print(f"{Colors.BRIGHT_CYAN}║{Colors.RESET}{Colors.BOLD}{Colors.BRIGHT_GREEN}   Versiones disponibles de Paper{Colors.RESET}{Colors.BRIGHT_CYAN}  ║{Colors.RESET}")
    print(f"{Colors.BRIGHT_CYAN}╚═══════════════════════════════════════╝{Colors.RESET}")
    
    for i, ver in enumerate(versions[:10], 1):
        print(f"  {i}️⃣  {ver}")
    print(f"  0️⃣  Volver")
    
    op = input(f"{Colors.BRIGHT_MAGENTA}👉 Opción: {Colors.RESET}")
    
    try:
        idx = int(op) - 1
        if 0 <= idx < len(versions):
            MINECRAFT_VERSION = versions[idx]
            if download_paper(MINECRAFT_VERSION):
                print(f"{Colors.GREEN}✔ Versión Paper configurada: {MINECRAFT_VERSION}{Colors.RESET}\n")
        elif op == "0":
            return
    except:
        print(f"{Colors.RED}❌ Opción inválida.{Colors.RESET}")


def menu_forge_versions():
    """Menú para seleccionar versión de Forge."""
    global SERVER_TYPE, MINECRAFT_VERSION
    
    SERVER_TYPE = "forge"
    versions = get_forge_versions()
    
    print(f"\n{Colors.BRIGHT_CYAN}╔═══════════════════════════════════════╗{Colors.RESET}")
    print(f"{Colors.BRIGHT_CYAN}║{Colors.RESET}{Colors.BOLD}{Colors.BRIGHT_YELLOW}   Versiones disponibles de Forge{Colors.RESET}{Colors.BRIGHT_CYAN}  ║{Colors.RESET}")
    print(f"{Colors.BRIGHT_CYAN}╚═══════════════════════════════════════╝{Colors.RESET}")
    
    for i, ver in enumerate(versions, 1):
        print(f"  {i}️⃣  {ver}")
    print(f"  0️⃣  Volver")
    
    op = input(f"{Colors.BRIGHT_MAGENTA}👉 Opción: {Colors.RESET}")
    
    try:
        idx = int(op) - 1
        if 0 <= idx < len(versions):
            MINECRAFT_VERSION = versions[idx]
            if download_forge(MINECRAFT_VERSION):
                print(f"{Colors.GREEN}✔ Versión Forge configurada: {MINECRAFT_VERSION}{Colors.RESET}\n")
        elif op == "0":
            return
    except:
        print(f"{Colors.RED}❌ Opción inválida.{Colors.RESET}")


def menu_fabric_versions():
    """Menú para seleccionar versión de Fabric."""
    global SERVER_TYPE, MINECRAFT_VERSION
    
    SERVER_TYPE = "fabric"
    versions = get_fabric_versions()
    
    print(f"\n{Colors.BRIGHT_CYAN}╔═══════════════════════════════════════╗{Colors.RESET}")
    print(f"{Colors.BRIGHT_CYAN}║{Colors.RESET}{Colors.BOLD}{Colors.BRIGHT_MAGENTA}   Versiones disponibles de Fabric{Colors.RESET}{Colors.BRIGHT_CYAN}  ║{Colors.RESET}")
    print(f"{Colors.BRIGHT_CYAN}╚═══════════════════════════════════════╝{Colors.RESET}")
    
    for i, ver in enumerate(versions, 1):
        print(f"  {i}️⃣  {ver}")
    print(f"  0️⃣  Volver")
    
    op = input(f"{Colors.BRIGHT_MAGENTA}👉 Opción: {Colors.RESET}")
    
    try:
        idx = int(op) - 1
        if 0 <= idx < len(versions):
            MINECRAFT_VERSION = versions[idx]
            if download_fabric(MINECRAFT_VERSION):
                print(f"{Colors.GREEN}✔ Versión Fabric configurada: {MINECRAFT_VERSION}{Colors.RESET}\n")
        elif op == "0":
            return
    except:
        print(f"{Colors.RED}❌ Opción inválida.{Colors.RESET}")


# ------------------------------------
#       MENÚ PRINCIPAL
# ------------------------------------

def menu():
    global MINECRAFT_VERSION, AUTO_BACKUP, AUTO_UPDATE, SERVER_TYPE

    print(f"\n{Colors.BRIGHT_CYAN}╔════════════════════════════════════════╗{Colors.RESET}")
    print(f"{Colors.BRIGHT_CYAN}║{Colors.RESET}{Colors.BOLD}{Colors.BRIGHT_GREEN}     🎮 ZERO.py - Server Manager 🎮     {Colors.RESET}{Colors.BRIGHT_CYAN}║{Colors.RESET}")
    print(f"{Colors.BRIGHT_CYAN}╚════════════════════════════════════════╝{Colors.RESET}")
    
    # Mostrar versión actual si está configurada
    if MINECRAFT_VERSION:
        print(f"{Colors.BRIGHT_CYAN}📦 Versión actual: {SERVER_TYPE.upper()} {MINECRAFT_VERSION}{Colors.RESET}\n")
    
    print(f"{Colors.BRIGHT_YELLOW}")
    print(f"{Colors.BRIGHT_GREEN}  1️⃣  Iniciar servidor{Colors.RESET}")
    print("  2️⃣  Cambiar tipo/versión de servidor")
    print("  3️⃣  Activar/desactivar backups")
    print("  4️⃣  Activar/desactivar auto-update")
    print("  5️⃣  Salir")
    print(f"{Colors.RESET}")

    op = input(f"{Colors.BRIGHT_MAGENTA}👉 Opción: {Colors.RESET}")

    if op == "1":
        if check_java_installed() and check_files():
            backup_world()
            run_server()

    elif op == "2":
        menu_server_type()

    elif op == "3":
        AUTO_BACKUP = not AUTO_BACKUP
        estado = f"{Colors.GREEN}Activado{Colors.RESET}" if AUTO_BACKUP else f"{Colors.RED}Desactivado{Colors.RESET}"
        print(f"{Colors.BRIGHT_GREEN}✔ Backup: {estado}")

    elif op == "4":
        AUTO_UPDATE = not AUTO_UPDATE
        estado = f"{Colors.GREEN}Activado{Colors.RESET}" if AUTO_UPDATE else f"{Colors.RED}Desactivado{Colors.RESET}"
        print(f"{Colors.BRIGHT_GREEN}✔ Auto-update: {estado}")

    elif op == "5":
        print(f"{Colors.BRIGHT_CYAN}👋 ¡Hasta luego!{Colors.RESET}")
        exit()

    else:
        print(f"{Colors.RED}❌ Opción inválida.{Colors.RESET}")

    menu()


menu()