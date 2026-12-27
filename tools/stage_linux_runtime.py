#!/usr/bin/env python3
"""Stage the bundled Python and tcc beside the Linux runtime. No disc is read.

The pinned framework stages an x86_64 Linux Python and x86_64 musl headers.
On aarch64 this script keeps the same layout and substitutes the matching
Python build and musl architecture. The framework pin itself stays unchanged.

TinyCC 0.9.27 on aarch64 still refuses `-shared` (`DLLs unimplemented!`) and
writes absolute addresses that a shared library cannot keep under ASLR. The
game module is a `.so`, so this script patches that aarch64 tcc before it is
built. The x86_64 bundle stays on the unmodified framework path.
"""
from __future__ import annotations

import os
import platform
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build-release"

# Same python-build-standalone release and version as the framework's Linux pin.
# SHA-256 matches the publisher sidecar for the 20250115 aarch64 asset.
AARCH64_PYTHON_URL = (
    "https://github.com/astral-sh/python-build-standalone/releases/"
    "download/20250115/cpython-3.13.1%2B20250115-aarch64-unknown-"
    "linux-gnu-install_only_stripped.tar.gz"
)
AARCH64_PYTHON_SHA256 = "852b909cf77f84814d66fe9a373447c57371edbe88a531781e02a2163247572a"


def linux_musl_arch() -> str:
    machine = platform.machine().lower()
    if machine in {"x86_64", "amd64"}:
        return "x86_64"
    if machine in {"aarch64", "arm64"}:
        return "aarch64"
    raise SystemExit(f"unsupported Linux architecture for the bundled tcc: {machine}")


def _replace_once(path: str, old: str, new: str) -> None:
    text = Path(path).read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"TinyCC source no longer matches the aarch64 shared-library patch: {path}")
    Path(path).write_text(text.replace(old, new, 1), encoding="utf-8")


def patch_tcc_aarch64_shared(tcc_src: str) -> None:
    """Give TinyCC 0.9.27 aarch64 the shared-library support the game module needs."""
    link = os.path.join(tcc_src, "arm64-link.c")
    elf = os.path.join(tcc_src, "tccelf.c")
    gen = os.path.join(tcc_src, "arm64-gen.c")

    _replace_once(
        link,
        """    if (s1->output_type == TCC_OUTPUT_DLL)
        tcc_error("DLLs unimplemented!");

    if (plt->data_offset == 0) {""",
        """    if (plt->data_offset == 0) {""",
    )
    _replace_once(
        link,
        "void relocate_init(Section *sr) {}\n",
        """static ElfW_Rel *qrel; /* ptr to next reloc entry reused */

void relocate_init(Section *sr)
{
    qrel = (ElfW_Rel *) sr->data;
}
""",
    )
    _replace_once(
        link,
        """void relocate(TCCState *s1, ElfW_Rel *rel, int type, unsigned char *ptr, addr_t addr, addr_t val)
{
    int sym_index = ELFW(R_SYM)(rel->r_info);
#ifdef DEBUG_RELOC
    ElfW(Sym) *sym = &((ElfW(Sym) *)symtab_section->data)[sym_index];
#endif

    switch(type) {
        case R_AARCH64_ABS64:
            write64le(ptr, val);
            return;
        case R_AARCH64_ABS32:
            write32le(ptr, val);
            return;
	case R_AARCH64_PREL32:
	    write32le(ptr, val - addr);
	    return;""",
        """void relocate(TCCState *s1, ElfW_Rel *rel, int type, unsigned char *ptr, addr_t addr, addr_t val)
{
    int sym_index = ELFW(R_SYM)(rel->r_info), esym_index;
#ifdef DEBUG_RELOC
    ElfW(Sym) *sym = &((ElfW(Sym) *)symtab_section->data)[sym_index];
#endif

    switch(type) {
        case R_AARCH64_ABS64:
            if (s1->output_type == TCC_OUTPUT_DLL) {
                esym_index = get_sym_attr(s1, sym_index, 0)->dyn_index;
                qrel->r_offset = rel->r_offset;
                if (esym_index) {
                    qrel->r_info = ELFW(R_INFO)(esym_index, R_AARCH64_ABS64);
                    qrel->r_addend = rel->r_addend;
                    qrel++;
                    break;
                } else {
                    qrel->r_info = ELFW(R_INFO)(0, R_AARCH64_RELATIVE);
                    qrel->r_addend = read64le(ptr) + val;
                    qrel++;
                }
            }
            write64le(ptr, val);
            return;
        case R_AARCH64_ABS32:
            if (s1->output_type == TCC_OUTPUT_DLL) {
                qrel->r_offset = rel->r_offset;
                qrel->r_info = ELFW(R_INFO)(0, R_AARCH64_RELATIVE);
                qrel->r_addend = (int)read32le(ptr) + val;
                qrel++;
            }
            write32le(ptr, val);
            return;
	case R_AARCH64_PREL32:
            if (s1->output_type == TCC_OUTPUT_DLL) {
                esym_index = get_sym_attr(s1, sym_index, 0)->dyn_index;
                if (esym_index) {
                    qrel->r_offset = rel->r_offset;
                    qrel->r_info = ELFW(R_INFO)(esym_index, R_AARCH64_PREL32);
                    qrel->r_addend = (int)read32le(ptr) + rel->r_addend;
                    qrel++;
                    break;
                }
            }
	    write32le(ptr, val - addr);
	    return;""",
    )
    _replace_once(
        elf,
        """#elif defined(TCC_TARGET_X86_64)
        case R_X86_64_32:
        case R_X86_64_32S:
        case R_X86_64_64:
#endif
            count++;
            break;
#if defined(TCC_TARGET_I386)
        case R_386_PC32:
#elif defined(TCC_TARGET_X86_64)
        case R_X86_64_PC32:
#endif""",
        """#elif defined(TCC_TARGET_X86_64)
        case R_X86_64_32:
        case R_X86_64_32S:
        case R_X86_64_64:
#elif defined(TCC_TARGET_ARM64)
        case R_AARCH64_ABS32:
        case R_AARCH64_ABS64:
#endif
            count++;
            break;
#if defined(TCC_TARGET_I386)
        case R_386_PC32:
#elif defined(TCC_TARGET_X86_64)
        case R_X86_64_PC32:
#elif defined(TCC_TARGET_ARM64)
        case R_AARCH64_PREL32:
#endif""",
    )
    _replace_once(
        elf,
        """#ifdef TCC_TARGET_X86_64
    write64le(s1->got->data + offset, sym->st_value);
#else
    write32le(s1->got->data + offset, sym->st_value);
#endif""",
        """#if PTR_SIZE == 8
    write64le(s1->got->data + offset, sym->st_value);
#else
    write32le(s1->got->data + offset, sym->st_value);
#endif""",
    )
    _replace_once(
        gen,
        """static void arm64_sym(int r, Sym *sym, unsigned long addend)
{
    // Currently TCC's linker does not generate COPY relocations for
    // STT_OBJECTs when tcc is invoked with "-run". This typically
    // results in "R_AARCH64_ADR_PREL_PG_HI21 relocation failed" when
    // a program refers to stdin. A workaround is to avoid that
    // relocation and use only relocations with unlimited range.
    int avoid_adrp = 1;

    if (avoid_adrp || sym->a.weak) {
        // (GCC uses a R_AARCH64_ABS64 in this case.)
        greloca(cur_text_section, sym, ind, R_AARCH64_MOVW_UABS_G0_NC, addend);
        o(0xd2800000 | r); // mov x(rt),#0,lsl #0
        greloca(cur_text_section, sym, ind, R_AARCH64_MOVW_UABS_G1_NC, addend);
        o(0xf2a00000 | r); // movk x(rt),#0,lsl #16
        greloca(cur_text_section, sym, ind, R_AARCH64_MOVW_UABS_G2_NC, addend);
        o(0xf2c00000 | r); // movk x(rt),#0,lsl #32
        greloca(cur_text_section, sym, ind, R_AARCH64_MOVW_UABS_G3, addend);
        o(0xf2e00000 | r); // movk x(rt),#0,lsl #48
    }
    else {
        greloca(cur_text_section, sym, ind, R_AARCH64_ADR_PREL_PG_HI21, addend);
        o(0x90000000 | r);
        greloca(cur_text_section, sym, ind, R_AARCH64_ADD_ABS_LO12_NC, addend);
        o(0x91000000 | r | r << 5);
    }
}""",
        """static void arm64_sym(int r, Sym *sym, unsigned long addend)
{
    /* Shared libraries move under ASLR. Non-static addresses go through the
       GOT; static addresses stay PC-relative. Absolute MOVW immediates from
       0.9.27 keep the link-time address and break after dlopen. */
    long off = (long)addend;

    if (!(sym->type.t & VT_STATIC)) {
        greloca(cur_text_section, sym, ind, R_AARCH64_ADR_GOT_PAGE, 0);
        o(0x90000000 | r); /* adrp xr, #:got:sym */
        greloca(cur_text_section, sym, ind, R_AARCH64_LD64_GOT_LO12_NC, 0);
        o(0xf9400000 | r | (r << 5)); /* ldr xr, [xr, #:got_lo12:sym] */
        if (off > 0 && off < 0x1000)
            o(0x91000000 | r | (r << 5) | ((unsigned)off << 10)); /* add xr, xr, #off */
        else if (off < 0 && -off < 0x1000)
            o(0xd1000000 | r | (r << 5) | ((unsigned)(-off) << 10)); /* sub xr, xr, #off */
        else if (off) {
            arm64_movimm(30, addend);
            o(0x8b1e0000 | r | (r << 5)); /* add xr, xr, x30 */
        }
    } else {
        greloca(cur_text_section, sym, ind, R_AARCH64_ADR_PREL_PG_HI21, addend);
        o(0x90000000 | r);
        greloca(cur_text_section, sym, ind, R_AARCH64_ADD_ABS_LO12_NC, addend);
        o(0x91000000 | r | (r << 5));
    }
}""",
    )


def stage_linux_tcc(release_stage, toolchain, dl_cache, pins, log=print) -> None:
    """Build pinned TinyCC and stage musl headers for this machine."""
    musl_arch = linux_musl_arch()
    work = os.path.join(dl_cache, "tcc_linux_build")
    if os.path.isdir(work):
        shutil.rmtree(work)
    release_stage._mkdirs(work)
    src = release_stage.get_pinned_archive(
        pins["tcc_source_url"],
        pins["tcc_sha256"],
        os.path.join(dl_cache, release_stage._url_basename(pins["tcc_source_url"])),
        log=log,
    )
    top = "tcc-" + pins["tcc_version"]
    release_stage._extract_tar_top_level(src, work, top)
    tcc_src = os.path.join(work, top)
    if musl_arch == "aarch64":
        patch_tcc_aarch64_shared(tcc_src)
        log("Patched TinyCC 0.9.27 for aarch64 shared libraries")
    inst = os.path.join(work, "inst")
    cc = os.environ.get("CC", "cc")
    release_stage._run_build(
        ["./configure", "--prefix=" + inst, "--cc=" + cc, "--extra-cflags=-O2"],
        tcc_src,
        "tcc configure",
    )
    jobs = os.cpu_count() or 2
    release_stage._run_build(["make", f"-j{jobs}", "BCHECK_O="], tcc_src, "tcc build")
    release_stage._run_build(["make", "install", "BCHECK_O="], tcc_src, "tcc install")

    musl = release_stage.get_pinned_archive(
        pins["musl_url"],
        pins["musl_sha256"],
        os.path.join(dl_cache, release_stage._url_basename(pins["musl_url"])),
        log=log,
    )
    mtop = "musl-" + pins["musl_version"]
    release_stage._extract_tar_top_level(musl, work, mtop)
    minst = os.path.join(work, "musl-inst")
    release_stage._run_build(
        ["make", "install-headers", f"ARCH={musl_arch}", "prefix=" + minst],
        os.path.join(work, mtop),
        "musl install-headers",
    )

    dest = os.path.join(toolchain, "tcc")
    if os.path.isdir(dest):
        shutil.rmtree(dest)
    release_stage._mkdirs(dest)
    shutil.copy2(os.path.join(inst, "bin", "tcc"), os.path.join(dest, "tcc"))
    os.chmod(os.path.join(dest, "tcc"), 0o755)
    libdir = os.path.join(inst, "lib", "tcc")
    shutil.copy2(os.path.join(libdir, "libtcc1.a"), dest)
    shutil.copytree(os.path.join(libdir, "include"), os.path.join(dest, "include"))
    shutil.copytree(os.path.join(minst, "include"), os.path.join(dest, "libc-include"))
    release_stage.adapt_musl_headers_for_tcc(os.path.join(dest, "libc-include"))
    shutil.copy2(
        os.path.join(work, mtop, "COPYRIGHT"),
        os.path.join(dest, "libc-include", "COPYRIGHT"),
    )
    release_stage.stage_tcc_notice(dest, pins)
    shutil.rmtree(work)
    log(
        "TinyCC %s built from source with musl %s %s headers -> %s"
        % (pins["tcc_version"], pins["musl_version"], musl_arch, dest)
    )


def main() -> None:
    sys.path.insert(0, str(ROOT / "psxrecomp" / "tools"))
    import release_stage

    emitter_dir = ROOT / "psxrecomp" / "recompiler" / "build"
    if not (emitter_dir / "psxrecomp-game").is_file():
        raise SystemExit(f"missing translator: {emitter_dir / 'psxrecomp-game'}")

    if linux_musl_arch() == "aarch64":
        pins = dict(release_stage.TOOLCHAIN_PINS["linux"])
        pins["python_url"] = AARCH64_PYTHON_URL
        pins["python_sha256"] = AARCH64_PYTHON_SHA256
        release_stage.TOOLCHAIN_PINS["linux"] = pins
        release_stage.stage_linux_tcc = (
            lambda toolchain, dl_cache, pins, log=print: stage_linux_tcc(
                release_stage, toolchain, dl_cache, pins, log=log
            )
        )

    release_stage.stage_toolchain(
        str(BUILD),
        str(emitter_dir),
        str(ROOT / "psxrecomp" / "tools"),
        str(ROOT / "psxrecomp" / "runtime" / "include"),
        str(ROOT / ".cache" / "overlay-toolchain"),
        platform_tag="linux",
    )
    python = BUILD / "overlay_toolchain" / "python" / "bin" / "python3"
    tcc = BUILD / "overlay_toolchain" / "tcc" / "tcc"
    if not python.is_file() or not tcc.is_file():
        raise SystemExit("overlay toolchain is missing python or tcc")
    print(BUILD / "overlay_toolchain")


if __name__ == "__main__":
    main()
