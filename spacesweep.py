#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LIMPADOR DE PC - arquivo único, sem dependências externas.

Funciona em Windows, Linux e macOS (foco no Windows).

O que faz:
  1) Procura lixo seguro de apagar (temporários, caches, lixeira, logs, dumps...)
  2) Procura arquivos grandes na sua pasta de usuário (você escolhe o que apagar)
  3) Procura arquivos duplicados (você escolhe o que apagar)
  4) Procura instaladores antigos em Downloads (você escolhe o que apagar)

NADA é apagado sem você confirmar. Rode como Administrador no Windows
para limpar também as pastas do sistema (Windows\\Temp, Prefetch etc.).

Uso:  python limpador_pc.py
"""

import os
import sys
import glob
import time
import shutil
import hashlib
import platform
from collections import defaultdict

SISTEMA = platform.system()          # 'Windows', 'Linux', 'Darwin'
HOME = os.path.expanduser("~")

# ------------------------------------------------------------------ utilidades

def fmt(n):
    """Formata bytes em KB/MB/GB."""
    n = float(n)
    for u in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or u == "TB":
            return f"{n:.0f} {u}" if u == "B" else f"{n:.2f} {u}"
        n /= 1024


def tamanho_pasta(caminho):
    """Soma o tamanho de tudo dentro de um caminho (arquivo ou pasta)."""
    total = 0
    try:
        if os.path.islink(caminho):
            return 0
        if os.path.isfile(caminho):
            return os.path.getsize(caminho)
        for raiz, _, arquivos in os.walk(caminho, onerror=lambda e: None):
            for a in arquivos:
                try:
                    p = os.path.join(raiz, a)
                    if not os.path.islink(p):
                        total += os.path.getsize(p)
                except OSError:
                    pass
    except OSError:
        pass
    return total


def apagar(caminho):
    """Apaga arquivo ou pasta. Retorna bytes liberados (0 se falhar/em uso)."""
    tam = tamanho_pasta(caminho)
    try:
        if os.path.isdir(caminho) and not os.path.islink(caminho):
            shutil.rmtree(caminho, ignore_errors=True)
            # se sobrou algo (arquivo em uso), só conta o que realmente sumiu
            return max(0, tam - tamanho_pasta(caminho)) if os.path.exists(caminho) else tam
        os.remove(caminho)
        return tam
    except OSError:
        return 0


def esvaziar_conteudo(pasta):
    """Apaga tudo DENTRO da pasta (mantém a pasta). Retorna bytes liberados."""
    liberado = 0
    try:
        for item in os.listdir(pasta):
            liberado += apagar(os.path.join(pasta, item))
    except OSError:
        pass
    return liberado


def expandir(padroes):
    """Expande padrões glob e variáveis de ambiente para caminhos existentes."""
    achados = []
    for p in padroes:
        p = os.path.expandvars(os.path.expanduser(p))
        for c in glob.glob(p):
            if os.path.exists(c):
                achados.append(c)
    return achados


def escolher_numeros(texto, maximo):
    """Converte '1,3,5-7' em lista de índices (1..maximo). 'todos' = tudo."""
    texto = texto.strip().lower()
    if texto in ("todos", "todas", "t", "a"):
        return list(range(1, maximo + 1))
    escolhidos = set()
    for parte in texto.replace(" ", "").split(","):
        if not parte:
            continue
        try:
            if "-" in parte:
                a, b = parte.split("-")
                escolhidos.update(range(int(a), int(b) + 1))
            else:
                escolhidos.add(int(parte))
        except ValueError:
            pass
    return sorted(n for n in escolhidos if 1 <= n <= maximo)


def confirmar(msg):
    return input(f"{msg} [s/N]: ").strip().lower() in ("s", "sim", "y", "yes")


def eh_admin():
    try:
        if SISTEMA == "Windows":
            import ctypes
            return bool(ctypes.windll.shell32.IsUserAnAdmin())
        return os.geteuid() == 0
    except Exception:
        return False


# ------------------------------------------------- 1) CATEGORIAS DE LIXO SEGURO

def categorias_lixo():
    """Lista de categorias: (nome, descrição, [padrões de pasta/arquivo])."""
    cats = []

    if SISTEMA == "Windows":
        cats = [
            ("Temporários do usuário", "Arquivos temporários dos programas",
             ["%TEMP%\\*", "%LOCALAPPDATA%\\Temp\\*"]),
            ("Temporários do Windows", "C:\\Windows\\Temp (precisa de admin)",
             ["%SystemRoot%\\Temp\\*"]),
            ("Prefetch", "Cache de inicialização de programas (precisa de admin)",
             ["%SystemRoot%\\Prefetch\\*"]),
            ("Cache do Windows Update", "Downloads de atualizações já instaladas (precisa de admin)",
             ["%SystemRoot%\\SoftwareDistribution\\Download\\*"]),
            ("Relatórios de erro / dumps", "Crash dumps e relatórios de erro",
             ["%LOCALAPPDATA%\\CrashDumps\\*", "%SystemRoot%\\Minidump\\*",
              "%LOCALAPPDATA%\\Microsoft\\Windows\\WER\\*",
              "%ProgramData%\\Microsoft\\Windows\\WER\\*",
              "%SystemRoot%\\MEMORY.DMP"]),
            ("Miniaturas (thumbnails)", "Cache de miniaturas do Explorer (recriado sozinho)",
             ["%LOCALAPPDATA%\\Microsoft\\Windows\\Explorer\\thumbcache_*.db"]),
            ("Cache do Chrome", "Cache do Google Chrome (não apaga senhas/histórico)",
             ["%LOCALAPPDATA%\\Google\\Chrome\\User Data\\*\\Cache\\*",
              "%LOCALAPPDATA%\\Google\\Chrome\\User Data\\*\\Code Cache\\*",
              "%LOCALAPPDATA%\\Google\\Chrome\\User Data\\*\\GPUCache\\*"]),
            ("Cache do Edge", "Cache do Microsoft Edge",
             ["%LOCALAPPDATA%\\Microsoft\\Edge\\User Data\\*\\Cache\\*",
              "%LOCALAPPDATA%\\Microsoft\\Edge\\User Data\\*\\Code Cache\\*",
              "%LOCALAPPDATA%\\Microsoft\\Edge\\User Data\\*\\GPUCache\\*"]),
            ("Cache do Firefox", "Cache do Mozilla Firefox",
             ["%LOCALAPPDATA%\\Mozilla\\Firefox\\Profiles\\*\\cache2\\*"]),
            ("Cache do pip/npm", "Cache de pacotes Python e Node",
             ["%LOCALAPPDATA%\\pip\\Cache\\*", "%LOCALAPPDATA%\\npm-cache\\*"]),
        ]
    elif SISTEMA == "Darwin":
        cats = [
            ("Caches do usuário", "~/Library/Caches", ["~/Library/Caches/*"]),
            ("Logs do usuário", "~/Library/Logs", ["~/Library/Logs/*"]),
            ("Temporários", "/tmp do usuário", ["/tmp/*"]),
            ("Cache do pip/npm", "Pacotes Python e Node", ["~/Library/Caches/pip/*", "~/.npm/_cacache/*"]),
        ]
    else:  # Linux
        cats = [
            ("Cache do usuário", "~/.cache", ["~/.cache/*"]),
            ("Temporários", "/tmp", ["/tmp/*"]),
            ("Miniaturas", "Cache de miniaturas", ["~/.cache/thumbnails/*"]),
            ("Logs do usuário", "~/.local/share/*/logs", ["~/.local/share/*/logs/*"]),
            ("Cache do pip/npm", "Pacotes Python e Node", ["~/.cache/pip/*", "~/.npm/_cacache/*"]),
        ]
    return cats


def lixeira_caminhos():
    if SISTEMA == "Linux":
        return expandir(["~/.local/share/Trash/files/*", "~/.local/share/Trash/info/*"])
    if SISTEMA == "Darwin":
        return expandir(["~/.Trash/*"])
    return []  # Windows tratado por API


def tamanho_lixeira_windows():
    """Tamanho da lixeira no Windows via API do shell."""
    try:
        import ctypes
        from ctypes import wintypes

        class SHQUERYRBINFO(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.DWORD),
                        ("i64Size", ctypes.c_longlong),
                        ("i64NumItems", ctypes.c_longlong)]

        info = SHQUERYRBINFO()
        info.cbSize = ctypes.sizeof(info)
        ctypes.windll.shell32.SHQueryRecycleBinW(None, ctypes.byref(info))
        return info.i64Size
    except Exception:
        return 0


def esvaziar_lixeira_windows():
    try:
        import ctypes
        # 0x1 sem confirmação | 0x2 sem barra de progresso | 0x4 sem som
        ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, 0x7)
        return True
    except Exception:
        return False


def fase_lixo_seguro():
    print("\n=== 1) LIXO SEGURO (temporários, caches, lixeira...) ===")
    print("Analisando, pode levar um pouco...\n")

    itens = []  # (nome, descricao, caminhos, tamanho, tipo)
    for nome, desc, padroes in categorias_lixo():
        caminhos = expandir(padroes)
        tam = sum(tamanho_pasta(c) for c in caminhos)
        if tam > 0:
            itens.append((nome, desc, caminhos, tam, "pastas"))

    # Lixeira
    if SISTEMA == "Windows":
        t = tamanho_lixeira_windows()
        if t > 0:
            itens.append(("Lixeira", "Arquivos já deletados que ainda ocupam espaço", [], t, "lixeira_win"))
    else:
        c = lixeira_caminhos()
        t = sum(tamanho_pasta(x) for x in c)
        if t > 0:
            itens.append(("Lixeira", "Arquivos já deletados que ainda ocupam espaço", c, t, "pastas"))

    if not itens:
        print("Nada encontrado nessa categoria. 🎉")
        return 0

    itens.sort(key=lambda x: x[3], reverse=True)
    total = sum(i[3] for i in itens)
    for n, (nome, desc, _, tam, _) in enumerate(itens, 1):
        print(f"  [{n:2}] {fmt(tam):>10}  {nome}  —  {desc}")
    print(f"\n  Total recuperável: {fmt(total)}")

    resp = input("\nQuais limpar? (ex: 1,3,5-7 | 'todos' | Enter para pular): ")
    escolha = escolher_numeros(resp, len(itens))
    if not escolha:
        print("Pulando.")
        return 0

    sel = [itens[i - 1] for i in escolha]
    print("\nSerá apagado:", ", ".join(s[0] for s in sel))
    if not confirmar("Confirma a exclusão?"):
        print("Cancelado.")
        return 0

    liberado = 0
    for nome, _, caminhos, tam, tipo in sel:
        print(f"  Limpando {nome}...", end=" ", flush=True)
        if tipo == "lixeira_win":
            ok = esvaziar_lixeira_windows()
            l = tam if ok else 0
        else:
            l = 0
            for c in caminhos:
                l += apagar(c)
        liberado += l
        print(f"{fmt(l)} liberados")
    print(f"\n✅ Liberado nesta fase: {fmt(liberado)}")
    return liberado


# ------------------------------------------------------- 2) ARQUIVOS GRANDES

PASTAS_IGNORADAS = {
    "windows", "program files", "program files (x86)", "programdata",
    "appdata", "$recycle.bin", "system volume information", ".git",
    "node_modules", "library", "proc", "sys", "dev", "usr", "bin", "lib",
}


def varrer_arquivos(raizes, filtro):
    """Percorre as raízes e devolve [(caminho, tamanho, mtime)] que passam no filtro."""
    resultado = []
    for raiz in raizes:
        for dirpath, dirnames, arquivos in os.walk(raiz, onerror=lambda e: None):
            dirnames[:] = [d for d in dirnames if d.lower() not in PASTAS_IGNORADAS]
            for a in arquivos:
                p = os.path.join(dirpath, a)
                try:
                    if os.path.islink(p):
                        continue
                    st = os.stat(p)
                    if filtro(p, st):
                        resultado.append((p, st.st_size, st.st_mtime))
                except OSError:
                    pass
    return resultado


def pastas_usuario():
    nomes = ["Downloads", "Documents", "Documentos", "Desktop", "Área de Trabalho",
             "Pictures", "Imagens", "Videos", "Vídeos", "Music", "Músicas"]
    pastas = [os.path.join(HOME, n) for n in nomes]
    return [p for p in pastas if os.path.isdir(p)] or [HOME]


def revisar_e_apagar(lista, titulo):
    """Mostra lista numerada e apaga os escolhidos. lista=[(caminho, tam, extra)]"""
    if not lista:
        print("Nada encontrado. 🎉")
        return 0
    lista = lista[:50]
    for n, (p, tam, extra) in enumerate(lista, 1):
        print(f"  [{n:2}] {fmt(tam):>10}  {p}  {extra}")
    print("\n⚠️  Estes são SEUS arquivos. Confira com cuidado antes de apagar.")
    resp = input("Quais APAGAR? (ex: 1,3,5-7 | Enter para pular): ")
    escolha = escolher_numeros(resp, len(lista))
    if not escolha:
        print("Pulando.")
        return 0
    sel = [lista[i - 1] for i in escolha]
    print(f"\nVão ser apagados {len(sel)} arquivo(s) ({fmt(sum(s[1] for s in sel))}) PERMANENTEMENTE.")
    if not confirmar("Confirma?"):
        print("Cancelado.")
        return 0
    liberado = sum(apagar(p) for p, _, _ in sel)
    print(f"✅ Liberado: {fmt(liberado)}")
    return liberado


def fase_arquivos_grandes(limite_mb=300):
    print(f"\n=== 2) ARQUIVOS GRANDES (acima de {limite_mb} MB) ===")
    print("Varrendo suas pastas pessoais...\n")
    lim = limite_mb * 1024 * 1024
    achados = varrer_arquivos(pastas_usuario(), lambda p, st: st.st_size >= lim)
    achados.sort(key=lambda x: x[1], reverse=True)
    lista = [(p, t, "(modificado em " + time.strftime("%d/%m/%Y", time.localtime(m)) + ")")
             for p, t, m in achados]
    return revisar_e_apagar(lista, "grandes")


# ------------------------------------------------------ 3) INSTALADORES ANTIGOS

def fase_instaladores(dias=60):
    print(f"\n=== 3) INSTALADORES / COMPACTADOS ANTIGOS em Downloads (+{dias} dias) ===")
    pasta = os.path.join(HOME, "Downloads")
    if not os.path.isdir(pasta):
        print("Pasta Downloads não encontrada.")
        return 0
    exts = (".exe", ".msi", ".iso", ".zip", ".rar", ".7z", ".dmg", ".pkg", ".deb", ".torrent")
    corte = time.time() - dias * 86400
    achados = varrer_arquivos(
        [pasta], lambda p, st: p.lower().endswith(exts) and st.st_mtime < corte and st.st_size > 1024 * 1024)
    achados.sort(key=lambda x: x[1], reverse=True)
    lista = [(p, t, "(de " + time.strftime("%d/%m/%Y", time.localtime(m)) + ")") for p, t, m in achados]
    return revisar_e_apagar(lista, "instaladores")


# ------------------------------------------------------------- 4) DUPLICADOS

def hash_arquivo(caminho, bloco=1024 * 1024):
    h = hashlib.md5()
    try:
        with open(caminho, "rb") as f:
            while True:
                b = f.read(bloco)
                if not b:
                    break
                h.update(b)
        return h.hexdigest()
    except OSError:
        return None


def fase_duplicados():
    print("\n=== 4) ARQUIVOS DUPLICADOS (acima de 5 MB) ===")
    print("Varrendo e comparando conteúdo (pode demorar)...\n")
    achados = varrer_arquivos(pastas_usuario(), lambda p, st: st.st_size >= 5 * 1024 * 1024)

    por_tamanho = defaultdict(list)
    for p, t, m in achados:
        por_tamanho[t].append((p, m))

    por_hash = defaultdict(list)
    for t, arqs in por_tamanho.items():
        if len(arqs) < 2:
            continue
        for p, m in arqs:
            h = hash_arquivo(p)
            if h:
                por_hash[(t, h)].append((p, m))

    candidatos = []  # cópias extras (mantém a mais antiga de cada grupo)
    for (t, _), arqs in por_hash.items():
        if len(arqs) < 2:
            continue
        arqs.sort(key=lambda x: x[1])
        original = arqs[0][0]
        for p, _ in arqs[1:]:
            candidatos.append((p, t, f"(cópia de: {os.path.basename(original)})"))

    candidatos.sort(key=lambda x: x[1], reverse=True)
    return revisar_e_apagar(candidatos, "duplicados")


# ------------------------------------------------------------------- PRINCIPAL

def mostrar_disco():
    try:
        raiz = os.path.splitdrive(HOME)[0] + "\\" if SISTEMA == "Windows" else "/"
        total, usado, livre = shutil.disk_usage(raiz)
        print(f"Disco {raiz}: {fmt(usado)} usados de {fmt(total)}  |  livre: {fmt(livre)}")
    except Exception:
        pass


def main():
    print("=" * 60)
    print("            LIMPADOR DE PC — espaço em disco")
    print("=" * 60)
    mostrar_disco()
    if SISTEMA == "Windows" and not eh_admin():
        print("\nℹ️  Dica: rode como Administrador para limpar também Windows\\Temp,")
        print("   Prefetch e cache do Windows Update.")

    total = 0
    fases = [
        ("Lixo seguro (temporários, caches, lixeira)", fase_lixo_seguro),
        ("Arquivos grandes", fase_arquivos_grandes),
        ("Instaladores antigos em Downloads", fase_instaladores),
        ("Arquivos duplicados", fase_duplicados),
    ]

    print("\nFases disponíveis:")
    for i, (nome, _) in enumerate(fases, 1):
        print(f"  [{i}] {nome}")
    resp = input("\nQuais executar? (ex: 1,2 | Enter = todas): ").strip()
    escolha = escolher_numeros(resp, len(fases)) if resp else list(range(1, len(fases) + 1))

    for i in escolha:
        try:
            total += fases[i - 1][1]()
        except KeyboardInterrupt:
            print("\nFase interrompida.")

    print("\n" + "=" * 60)
    print(f"  TOTAL LIBERADO: {fmt(total)}")
    mostrar_disco()
    print("=" * 60)
    if SISTEMA == "Windows":
        input("\nPressione Enter para sair...")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nEncerrado pelo usuário.")
        sys.exit(0)