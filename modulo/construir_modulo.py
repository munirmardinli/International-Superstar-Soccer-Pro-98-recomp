#!/usr/bin/env python3
"""Compile the generated game C into isspro_jogo.so with the bundled tcc.

The executable is already built. The player's disc is translated to C, then
this script compiles that C in a few minutes. The executable loads the module
when the game starts.

Reads from <runtime>/modulo/:
  defines.txt  compile definitions of the runtime, one per line
  abi.txt      runtime identity, stored in the module
  profile.h    execution profile
  include/     runtime headers
"""
from __future__ import annotations

import argparse
import concurrent.futures
import os
import re
import shutil
import subprocess
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
WINDOWS = os.name == "nt"
NOME_MODULO = "isspro_jogo.dll" if WINDOWS else "isspro_jogo.so"

SHIM_TCC = """\
#ifdef __TINYC__
static inline unsigned iss_tcc_ctz(unsigned v) {
 unsigned b = 0u;
 while (((v >> b) & 1u) == 0u) ++b;
 return b;
}
#define __builtin_ctz(v) iss_tcc_ctz((unsigned)(v))
#endif
"""


def falha(*linhas: str) -> None:
    print("[X] " + linhas[0], file=sys.stderr)
    for linha in linhas[1:]:
        print(" " + linha, file=sys.stderr)
    sys.exit(1)


def ler_simbolos() -> list[str]:
    texto = open(os.path.join(AQUI, "iss_modulo.h"), encoding="utf-8").read()
    nomes: list[str] = []
    for lista in ("ISS_MODULO_DADOS", "ISS_MODULO_FUNCOES"):
        match = re.search(r"#define %s\(X\)((?:[^\n]*\\\n)*[^\n]*)" % lista, texto)
        if not match:
            falha("iss_modulo.h has no list %s" % lista)
        nomes += re.findall(r"X\((\w+)\)", match.group(1))
    return nomes


def achar_tcc(runtime: str, pedido: str | None) -> str:
    if pedido:
        return pedido
    exe = "tcc.exe" if WINDOWS else "tcc"
    for candidate in (
        os.path.join(runtime, "overlay_toolchain", "tcc", exe),
        os.path.join(runtime, "tcc", exe),
    ):
        if os.path.isfile(candidate):
            return candidate
    falha(
        "Could not find tcc in %s" % os.path.join(runtime, "overlay_toolchain", "tcc"),
        "The package is incomplete. Download and extract it again.",
    )
    raise SystemExit(1)


def args_do_pacote(tcc: str) -> tuple[list[str], list[str]]:
    directory = os.path.dirname(os.path.abspath(tcc))
    libc_inc = os.path.join(directory, "libc-include")
    libtcc1 = os.path.join(directory, "libtcc1.a")
    if not (os.path.isdir(libc_inc) and os.path.isfile(libtcc1)):
        return [], []
    compile_args = [
        "-B" + directory,
        "-nostdinc",
        "-isystem",
        os.path.join(directory, "include"),
        "-isystem",
        libc_inc,
    ]
    link_args = ["-B" + directory, "-nostdlib", libtcc1]
    return compile_args, link_args


def sem_bom(origem: str, destino: str) -> str:
    os.makedirs(destino, exist_ok=True)
    for nome in os.listdir(origem):
        if not nome.endswith((".h", ".inc")):
            continue
        dados = open(os.path.join(origem, nome), "rb").read()
        if dados[:3] == b"\xef\xbb\xbf":
            dados = dados[3:]
        with open(os.path.join(destino, nome), "wb") as handle:
            handle.write(dados)
    return destino


def _u(dados: bytearray, off: int, size: int) -> int:
    return int.from_bytes(dados[off:off + size], "little")


def _por_u(dados: bytearray, off: int, size: int, valor: int) -> None:
    dados[off:off + size] = valor.to_bytes(size, "little")


def sem_pilha_executavel(caminho: str) -> None:
    """Record a non-executable stack on a Linux module built by tcc.

    TinyCC 0.9.27 writes no PT_GNU_STACK header. Current glibc then treats the
    shared object as requiring an executable stack and refuses to load it.
    The game module does not need an executable stack.
    """
    if WINDOWS:
        return
    with open(caminho, "rb") as handle:
        dados = bytearray(handle.read())
    if dados[:4] != b"\x7fELF" or dados[5] != 1 or len(dados) < 64:
        return
    if dados[4] == 2:
        largo, phoff_at = 8, 32
        phentsize_at, phnum_at = 54, 56
        flags_at, offset_at, filesz_at, memsz_at, align_at = 4, 8, 32, 40, 48
    elif dados[4] == 1:
        largo, phoff_at = 4, 28
        phentsize_at, phnum_at = 42, 44
        flags_at, offset_at, filesz_at, memsz_at, align_at = 24, 4, 16, 20, 28
    else:
        return
    phoff = _u(dados, phoff_at, largo)
    phentsize = _u(dados, phentsize_at, 2)
    phnum = _u(dados, phnum_at, 2)
    if phentsize < align_at + largo or phnum == 0 or phnum == 0xFFFF:
        return
    if phoff + phnum * phentsize > len(dados):
        return
    pt_gnu_stack = 0x6474E551
    pf_r, pf_w, pf_x = 4, 2, 1
    pilha = None
    for index in range(phnum):
        off = phoff + index * phentsize
        if _u(dados, off, 4) == pt_gnu_stack:
            pilha = off
            break
    if pilha is not None:
        flags = _u(dados, pilha + flags_at, 4)
        if flags & pf_x:
            _por_u(dados, pilha + flags_at, 4, flags & ~pf_x)
            with open(caminho, "wb") as handle:
                handle.write(dados)
        return

    # Keep every PT_LOAD where tcc placed it. tcc aligns those segments to
    # 2 MB, so inserting bytes beside the old headers makes the loader reject
    # the file. The program headers are read from e_phoff, which may point at
    # the copy appended below.
    cabeca = bytearray(phentsize)
    _por_u(cabeca, 0, 4, pt_gnu_stack)
    _por_u(cabeca, flags_at, 4, pf_r | pf_w)
    _por_u(cabeca, align_at, largo, 16)
    passo = 8 if largo == 8 else 4
    while len(dados) % passo:
        dados.append(0)
    novo_phoff = len(dados)
    tabela = bytearray(dados[phoff:phoff + phnum * phentsize])
    pt_phdr = 6
    for index in range(phnum):
        off = index * phentsize
        if _u(tabela, off, 4) != pt_phdr:
            continue
        _por_u(tabela, off + offset_at, largo, novo_phoff)
        tamanho = (phnum + 1) * phentsize
        _por_u(tabela, off + filesz_at, largo, tamanho)
        _por_u(tabela, off + memsz_at, largo, tamanho)
    dados.extend(tabela)
    dados.extend(cabeca)
    _por_u(dados, phoff_at, largo, novo_phoff)
    _por_u(dados, phnum_at, 2, phnum + 1)
    with open(caminho, "wb") as handle:
        handle.write(dados)


def simbolos_indefinidos(caminho: str) -> list[str]:
    """Undefined dynamic symbols of a Linux ELF shared object."""
    dados = open(caminho, "rb").read()
    if dados[:4] != b"\x7fELF" or dados[5] != 1:
        return []
    largo = 8 if dados[4] == 2 else 4 if dados[4] == 1 else 0
    if not largo:
        return []
    if largo == 8:
        shoff = _u(dados, 40, 8)
        shentsize, shnum, shstrndx = _u(dados, 58, 2), _u(dados, 60, 2), _u(dados, 62, 2)
        sym_size, nome_at, shndx_at = 24, 0, 6
    else:
        shoff = _u(dados, 32, 4)
        shentsize, shnum, shstrndx = _u(dados, 46, 2), _u(dados, 48, 2), _u(dados, 50, 2)
        sym_size, nome_at, shndx_at = 16, 0, 14
    if shentsize < (64 if largo == 8 else 40) or shnum == 0 or shoff + shnum * shentsize > len(dados):
        return []

    def secao(index: int) -> tuple[int, int, int, int]:
        off = shoff + index * shentsize
        if largo == 8:
            return _u(dados, off + 4, 4), _u(dados, off + 24, 8), _u(dados, off + 32, 8), _u(dados, off + 56, 8)
        return _u(dados, off + 4, 4), _u(dados, off + 16, 4), _u(dados, off + 20, 4), _u(dados, off + 36, 4)

    nomes: list[str] = []
    for index in range(shnum):
        tipo, _offset, _size, _entsize = secao(index)
        if tipo != 11:  # SHT_DYNSYM
            continue
        _tipo, sym_off, sym_size_sec, sym_ent = secao(index)
        link = _u(dados, shoff + index * shentsize + (40 if largo == 8 else 24), 4)
        if sym_ent < sym_size or link >= shnum:
            continue
        _stipo, str_off, str_size, _sent = secao(link)
        if sym_off + sym_size_sec > len(dados) or str_off + str_size > len(dados):
            continue
        tabela = dados[str_off:str_off + str_size]
        for pos in range(sym_off, sym_off + sym_size_sec, sym_ent):
            if _u(dados, pos + shndx_at, 2) != 0:
                continue
            nome_off = _u(dados, pos + nome_at, 4)
            if nome_off >= len(tabela):
                continue
            fim = tabela.find(b"\0", nome_off)
            nome = tabela[nome_off:fim if fim >= 0 else len(tabela)].decode("ascii", "replace")
            if nome:
                nomes.append(nome)
    return nomes


def checar_simbolos(caminho: str) -> None:
    """tcc -shared leaves runtime symbols unresolved. The loader then refuses the module."""
    if WINDOWS:
        return
    faltando = [
        nome for nome in simbolos_indefinidos(caminho)
        if not nome.startswith("iss_p_")
        and (
            nome.startswith(("psx_", "g_", "gte_", "debug_", "dirty_", "fntrace_"))
            or nome in ("i_mask", "s_frame_count", "debug_cpu_ptr")
        )
    ]
    if faltando:
        falha(
            "The game module still needs runtime symbols the loader cannot find:",
            *faltando[:12],
        )


def verificar(runtime: str, modulo: str, cue: str) -> None:
    exe = os.path.join(runtime, "ISSPro98Recomp" + (".exe" if WINDOWS else ""))
    if not os.path.isfile(exe):
        falha("Could not find the game executable: %s" % exe)
    marca = "modulo_verifica.txt"
    env = dict(
        os.environ,
        ISS_MODULO_VERIFICA="300000",
        ISS_MODULO_VERIFICA_ARQ=marca,
        PSX_DEV_INPUT="0",
    )
    env.pop("APPIMAGE", None)
    env.pop("APPDIR", None)
    env.pop("APPIMAGE_EXTRACT_AND_RUN", None)
    if os.path.normcase(modulo) != os.path.normcase(os.path.join(runtime, NOME_MODULO)):
        env["ISS_MODULO"] = modulo
    else:
        env.pop("ISS_MODULO", None)
    marca_path = os.path.join(runtime, marca)
    try:
        os.remove(marca_path)
    except OSError:
        pass
    print("Checking the module: opening the game with no window for a few seconds...", flush=True)
    try:
        result = subprocess.run(
            [exe, "--headless", "--no-launcher", "--disc", cue],
            cwd=runtime,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=240,
        )
        saida, codigo = (result.stdout or "") + (result.stderr or ""), result.returncode
    except subprocess.TimeoutExpired as exc:
        saida = "the game did not answer in 4 minutes"
        codigo = -1
        for parte in (exc.stdout, exc.stderr):
            if parte:
                saida += "\n" + (parte if isinstance(parte, str) else parte.decode("utf-8", "replace"))
    except OSError as exc:
        saida, codigo = "could not start the executable: %s" % exc, -1
    try:
        saida += "\n" + open(marca_path, encoding="utf-8", errors="replace").read()
        os.remove(marca_path)
    except OSError:
        pass
    ok = [line for line in saida.splitlines() if "ISS_MODULO_VERIFICA OK" in line]
    if codigo == 0 and ok:
        print(" " + ok[0].strip(), flush=True)
        return
    print("[X] The game did not run with the module built by tcc (code %s)." % codigo, file=sys.stderr)
    for line in saida.splitlines()[-12:]:
        print(" " + line, file=sys.stderr)
    sys.exit(5)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", required=True)
    parser.add_argument("--gerado", required=True)
    parser.add_argument("--saida")
    parser.add_argument("--trabalho")
    parser.add_argument("--include", action="append", default=[])
    parser.add_argument("--tcc")
    parser.add_argument("--jobs", type=int, default=0)
    parser.add_argument("--manter-objetos", action="store_true")
    parser.add_argument("--verificar", metavar="CUE")
    parser.add_argument("--carimbo")
    parser.add_argument("--so-verificar", action="store_true")
    args = parser.parse_args()

    runtime = os.path.abspath(args.runtime)
    gerado = os.path.abspath(args.gerado)
    info = os.path.join(runtime, "modulo")
    saida = os.path.abspath(args.saida or os.path.join(runtime, NOME_MODULO))
    if args.so_verificar:
        if not args.verificar:
            falha("--so-verificar needs --verificar <disc.cue>")
        verificar(runtime, saida, os.path.abspath(args.verificar))
        return
    trabalho = os.path.abspath(args.trabalho or os.path.join(info, "obj"))
    for nome in ("defines.txt", "abi.txt", "profile.h"):
        if not os.path.isfile(os.path.join(info, nome)):
            falha(
                "Missing %s" % os.path.join(info, nome),
                "This executable was not built for the game module (ISS_GAME_MODULE=ON).",
            )
    tcc = achar_tcc(runtime, args.tcc)
    comp_pacote, liga_pacote = args_do_pacote(tcc)

    if not os.path.isdir(gerado):
        falha("Could not find the generated C in %s" % gerado, "Translate the game first.")
    fontes = sorted(
        os.path.join(gerado, nome) for nome in os.listdir(gerado) if nome.endswith(".c")
    )
    if not fontes:
        falha("Could not find the generated C in %s" % gerado, "Translate the game first.")

    shutil.rmtree(trabalho, ignore_errors=True)
    os.makedirs(trabalho)
    abi = open(os.path.join(info, "abi.txt"), encoding="utf-8").read().strip()
    defines = [
        line
        for line in open(os.path.join(info, "defines.txt"), encoding="utf-8").read().splitlines()
        if line.strip() and not line.startswith(("PSX_EXECUTION_PROFILE_CONFIG=", "ISS_MODULO_"))
    ]
    perfil = os.path.join(info, "profile.h").replace("\\", "/")
    defines.append('PSX_EXECUTION_PROFILE_CONFIG="%s"' % perfil)
    if "NDEBUG" not in defines:
        defines.append("NDEBUG")

    incs = [os.path.join(info, "include")] if os.path.isdir(os.path.join(info, "include")) else []
    incs += args.include
    if not incs:
        falha("No runtime headers: missing %s" % os.path.join(info, "include"))
    incs = [sem_bom(directory, os.path.join(trabalho, "inc%d" % index)) for index, directory in enumerate(incs)]
    incs.append(sem_bom(gerado, os.path.join(trabalho, "inc_gerado")))

    redir = os.path.join(trabalho, "iss_modulo_redir.h")
    with open(redir, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("/* Generated by construir_modulo.py. */\n" + SHIM_TCC)
        for nome in ler_simbolos():
            handle.write("#define %s (*iss_p_%s)\n" % (nome, nome))

    base = [tcc] + comp_pacote + ["-c"] + ["-D" + item for item in defines] + ["-I" + item for item in incs] + ["-I" + AQUI]
    tarefas = [(fonte, os.path.join(trabalho, os.path.basename(fonte) + ".o"), ["-include", redir]) for fonte in fontes]
    tarefas.append(
        (
            os.path.join(AQUI, "iss_modulo_cola.c"),
            os.path.join(trabalho, "iss_modulo_cola.o"),
            ['-DISS_MODULO_ABI="%s"' % abi],
        )
    )

    def compilar(tarefa):
        fonte, obj, extra = tarefa
        try:
            result = subprocess.run(
                base + extra + [fonte, "-o", obj],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
        except OSError as exc:
            return fonte, -1, "could not run tcc (%s): %s" % (tcc, exc)
        return fonte, result.returncode, (result.stderr or result.stdout or "").strip()

    jobs = args.jobs or min(os.cpu_count() or 2, 8)
    total = len(tarefas) + 1
    started = time.time()
    print("Compiling the game with tcc: %d parts, %d at a time" % (len(tarefas), jobs), flush=True)
    with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        for index, (fonte, rc, msg) in enumerate(pool.map(compilar, tarefas), 1):
            print("[%d/%d] %s" % (index, total, os.path.basename(fonte)), flush=True)
            if rc != 0:
                falha("tcc could not compile %s:" % os.path.basename(fonte), *msg.splitlines()[-15:])

    raiz, ext = os.path.splitext(saida)
    tmp = raiz + ".novo" + ext
    cmd = [tcc, "-shared", "-o", tmp] + [item[1] for item in tarefas] + liga_pacote
    resp = os.path.join(trabalho, "objetos.rsp")
    with open(resp, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join('"%s"' % item.replace("\\", "/") for item in cmd[1:]))
    try:
        result = subprocess.run([tcc, "@" + resp], capture_output=True, text=True, encoding="utf-8", errors="replace")
    except OSError as exc:
        falha("Could not run tcc (%s): %s" % (tcc, exc))
    if result.returncode != 0 or not os.path.isfile(tmp):
        detalhe = (result.stderr or result.stdout or "").strip()
        linhas = detalhe.splitlines()[-15:] if detalhe else [
            "tcc exited with code %s and wrote no diagnostic." % result.returncode,
            "expected output: %s" % tmp,
        ]
        falha("tcc could not link the game module:", *linhas)
    sem_pilha_executavel(tmp)
    checar_simbolos(tmp)
    try:
        os.remove(saida + ".abi")
    except OSError:
        pass
    os.replace(tmp, saida)
    print("[%d/%d] %s" % (total, total, os.path.basename(saida)), flush=True)
    if not args.manter_objetos:
        shutil.rmtree(trabalho, ignore_errors=True)
    if args.verificar:
        verificar(runtime, saida, os.path.abspath(args.verificar))
    with open(saida + ".abi", "w", encoding="utf-8", newline="\n") as handle:
        handle.write((args.carimbo or abi) + "\n")
    print(
        "Game module ready in %.0f s: %s (%.0f MB)"
        % (time.time() - started, saida, os.path.getsize(saida) / 1048576.0),
        flush=True,
    )


if __name__ == "__main__":
    main()
