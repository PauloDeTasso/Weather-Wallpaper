"""
Image Transfer — cópia de imagem para o slot + exportação/importação portátil.

Objetivo: permitir levar o "estado das imagens" de um PC para outro sem
depender de caminhos absolutos (C:\\Users\\...). O formato usado é ZIP
(PKZIP, padrão aberto e compatível com qualquer ferramenta).

Layout do ZIP exportado:

    weather-wallpaper-images-AAAAMMDD-HHMM.zip
    ├── manifest.json          ← metadados (versão, data, contagens)
    ├── wallpaper_map.json     ← mapa dos 66 slots com caminhos relativos
    └── images/
        ├── clear/morning.png
        ├── rain/night.jpg
        └── _extras/...        ← imagens extras (opcional)

Regras:
  • Só entram extensões suportadas pelo app: .jpg .jpeg .png .bmp
  • Caminhos dentro de images/ são salvos relativos → funcionam em qualquer PC
  • Imagem manual externa (ex.: Downloads/foto.png) é copiada para
    images/<condição>/<período>.<ext> DENTRO do ZIP (sem alterar o original)
  • Na importação, o ZIP é validado contra "zip slip" (../) e só grava
    dentro de images/. As imagens dos slots presentes no arquivo substituem
    as locais; slots ausentes permanecem como estão.
"""

import json
import logging
import os
import re
import shutil
import zipfile
from datetime import datetime

try:
    from utils.image_store import (
        CONDITIONS, PERIODS, EXTS,
        writable_base, images_root, ensure_skeleton,
        resolve_existing_path, find_auto_image, storable_path,
    )
except ImportError:  # fallback (execução como script)
    from image_store import (
        CONDITIONS, PERIODS, EXTS,
        writable_base, images_root, ensure_skeleton,
        resolve_existing_path, find_auto_image, storable_path,
    )

logger = logging.getLogger(__name__)

APP_ID = "weather-wallpaper-images"
FORMAT_VERSION = 1
MANIFEST_NAME = "manifest.json"
MAP_NAME = "wallpaper_map.json"

_DRIVE_RE = re.compile(r"^[A-Za-z]:")


def _is_image(name: str) -> bool:
    return name.lower().endswith(EXTS)


def _parse_slot(rel: str):
    """
    Converte 'rain/morning.jpg' → ('rain', 'morning', '.jpg').
    Retorna None quando não é um slot direto <condição>/<período>.<ext>.
    """
    parts = rel.replace("\\", "/").split("/")
    if len(parts) != 2:
        return None
    cond, filename = parts
    if cond not in CONDITIONS:
        return None
    stem, ext = os.path.splitext(filename)
    ext = ext.lower()
    if stem not in PERIODS or ext not in EXTS:
        return None
    return cond, stem, ext


def _safe_member(name: str) -> str:
    """Normaliza o nome de um membro do ZIP; rejeita caminhos absolutivos/.."""
    n = (name or "").replace("\\", "/")
    if not n or n.startswith("/") or _DRIVE_RE.match(n):
        return ""
    parts = [p for p in n.split("/") if p not in ("", ".")]
    if not parts or any(p == ".." for p in parts):
        return ""
    return "/".join(parts)


def _portable_value(value) -> str:
    """
    Converte um valor do wallpaper_map em caminho relativo 'images/...'.
    Aceita 'images/clear/morning.png' ou 'C:/.../images/clear/morning.png'.
    Retorna "" quando não é um caminho de imagem aproveitável.
    """
    if not isinstance(value, str):
        return ""
    v = value.strip().replace("\\", "/")
    if not v or not v.lower().endswith(EXTS):
        return ""
    low = v.lower()
    idx = low.rfind("images/")
    if idx >= 0:
        v = v[idx:]
    elif os.path.isabs(v) or _DRIVE_RE.match(v):
        return ""
    parts = [p for p in v.lstrip("/").split("/") if p not in ("", ".")]
    if len(parts) < 3 or parts[0].lower() != "images" or ".." in parts:
        return ""
    return "/".join(parts)


# ─────────────────────────────────────────────────────────────────────
# Cópia de uma imagem escolhida para o slot oficial
# ─────────────────────────────────────────────────────────────────────

def copy_image_for_slot(src_path: str, condition: str, period: str) -> str:
    """
    Copia a imagem escolhida pelo usuário para
    <base gravável>/images/<condition>/<period>.<ext>

    Retorna o caminho portátil 'images/<condition>/<period>.<ext>'.
    O arquivo original NÃO é movido/alterado.
    Levanta ValueError/OSError em caso de imagem inválida ou falha de cópia.
    """
    if condition not in CONDITIONS or period not in PERIODS:
        raise ValueError(f"Slot inválido: {condition}_{period}")

    src = resolve_existing_path(src_path)
    if not src:
        raise FileNotFoundError(f"Imagem de origem não encontrada: {src_path}")

    ext = os.path.splitext(src)[1].lower()
    if ext not in EXTS:
        raise ValueError(
            f"Formato não suportado: {ext or '(sem extensão)'} — use .jpg .jpeg .png .bmp"
        )

    base = writable_base()
    if not base:
        raise OSError("Nenhuma pasta gravável encontrada para salvar as imagens.")

    dest_dir = os.path.join(base, "images", condition)
    os.makedirs(dest_dir, exist_ok=True)
    dest = os.path.join(dest_dir, f"{period}{ext}")

    same = os.path.normcase(os.path.abspath(src)) == os.path.normcase(os.path.abspath(dest))
    if not same and os.path.exists(dest):
        try:
            same = os.path.samefile(src, dest)
        except OSError:
            pass
    if not same:
        shutil.copy2(src, dest)
        logger.info(f"[ImageTransfer] cópia: {src} → {dest}")

    # Remove variantes do mesmo slot com outra extensão (regra: 1 foto por slot)
    for other_ext in EXTS:
        if other_ext == ext:
            continue
        other = os.path.join(dest_dir, f"{period}{other_ext}")
        if os.path.isfile(other):
            try:
                os.remove(other)
                logger.info(f"[ImageTransfer] variante removida: {other}")
            except OSError as e:
                logger.warning(f"[ImageTransfer] não removi {other}: {e}")

    return f"images/{condition}/{period}{ext}"


# ─────────────────────────────────────────────────────────────────────
# Exportação
# ─────────────────────────────────────────────────────────────────────

def _collect_export_plan(wallpaper_map: dict | None):
    """
    Monta o plano do ZIP:
      portable_map: {key: 'images/...'}
      external:     {zip_arcname: caminho_absoluto}  (imagens fora de images/)
      overridden:   {(cond, period)}                  (slots com override externo)
    """
    wallpaper_map = wallpaper_map or {}
    root = images_root()
    portable_map: dict[str, str] = {}
    external: dict[str, str] = {}
    overridden: set[tuple[str, str]] = set()

    for cond in CONDITIONS:
        for period in PERIODS:
            key = f"{cond}_{period}"
            stored = wallpaper_map.get(key, "")
            resolved = resolve_existing_path(stored) if stored else ""
            if not resolved:
                resolved = find_auto_image(cond, period) or ""
            if not resolved:
                continue

            ext = os.path.splitext(resolved)[1].lower()
            zip_rel = ""
            if root and os.path.isdir(root):
                try:
                    rel = os.path.relpath(resolved, root)
                except ValueError:
                    rel = ""
                if rel and rel != ".." and not rel.startswith(".." + os.sep) and not rel.startswith("../"):
                    zip_rel = "images/" + rel.replace(os.sep, "/")

            if not zip_rel:
                # override manual externo → entra no ZIP no caminho canônico do slot
                zip_rel = f"images/{cond}/{period}{ext}"
                external[zip_rel] = resolved
                overridden.add((cond, period))

            portable_map[key] = zip_rel

    return portable_map, external, overridden


def export_images(zip_path: str, wallpaper_map: dict | None = None,
                  include_extras: bool = True) -> dict:
    """
    Exporta images/ + mapa portátil para um único arquivo .zip.

    Retorna relatório: {images, slots, bytes, zip_path, manifest}
    """
    zip_path = os.path.abspath(zip_path)
    ensure_skeleton()

    root = images_root()
    if not root or not os.path.isdir(root):
        raise FileNotFoundError("Pasta images/ não encontrada para exportar.")

    portable_map, external, overridden = _collect_export_plan(wallpaper_map)

    os.makedirs(os.path.dirname(zip_path), exist_ok=True)
    tmp_path = zip_path + ".part"
    added: set[str] = set()
    count = 0
    total = 0

    try:
        # ZIP_STORED: imagens já são comprimidas; copiar sem deflate é rápido.
        with zipfile.ZipFile(tmp_path, "w", zipfile.ZIP_STORED, allowZip64=True) as zf:
            # 1) overrides externos primeiro (vencem arquivos de mesmo nome)
            for arc, src in external.items():
                if arc in added:
                    continue
                zf.write(src, arc)
                added.add(arc)
                count += 1
                total += os.path.getsize(src)

            # 2) percorre images/ inteira
            for dirpath, dirs, files in os.walk(root):
                if not include_extras:
                    dirs[:] = [d for d in dirs if d != "_extras"]
                for name in files:
                    if not _is_image(name):
                        continue
                    src = os.path.join(dirpath, name)
                    rel = os.path.relpath(src, root).replace(os.sep, "/")
                    slot = _parse_slot(rel)
                    if slot and (slot[0], slot[1]) in overridden:
                        # slot já coberto pelo override externo
                        continue
                    arc = "images/" + rel
                    if arc in added:
                        continue
                    zf.write(src, arc)
                    added.add(arc)
                    count += 1
                    total += os.path.getsize(src)

            manifest = {
                "app": "Weather Wallpaper",
                "type": APP_ID,
                "version": FORMAT_VERSION,
                "created_at": datetime.now().isoformat(timespec="seconds"),
                "images": count,
                "slots": len(portable_map),
                "size_bytes": total,
                "conditions": CONDITIONS,
                "periods": PERIODS,
                "include_extras": bool(include_extras),
            }
            zf.writestr(MANIFEST_NAME,
                        json.dumps(manifest, indent=2, ensure_ascii=False))
            zf.writestr(MAP_NAME,
                        json.dumps(portable_map, indent=2, ensure_ascii=False))
        os.replace(tmp_path, zip_path)
    finally:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass

    logger.info(f"[ImageTransfer] exportado: {count} imagens → {zip_path}")
    return {
        "images": count,
        "slots": len(portable_map),
        "bytes": total,
        "zip_path": zip_path,
        "manifest": manifest,
    }


# ─────────────────────────────────────────────────────────────────────
# Importação
# ─────────────────────────────────────────────────────────────────────

def _apply_map(config_mgr, map_data, imported_slots: dict, report: dict) -> None:
    """Aplica o wallpaper_map do ZIP (ou gera a partir dos slots importados)."""
    values: dict[str, str] = {}

    if isinstance(map_data, dict):
        for cond in CONDITIONS:
            for period in PERIODS:
                key = f"{cond}_{period}"
                rel = _portable_value(map_data.get(key))
                if not rel:
                    continue
                if not resolve_existing_path(rel):
                    continue
                values[key] = rel
    else:
        for (cond, period), ext in imported_slots.items():
            rel = f"images/{cond}/{period}{ext}"
            if resolve_existing_path(rel):
                values[f"{cond}_{period}"] = rel

    if not values or config_mgr is None:
        report["map_applied"] = 0
        return

    if hasattr(config_mgr, "set_wallpaper_map"):
        config_mgr.set_wallpaper_map(values)
    else:  # compat
        for key, rel in values.items():
            config_mgr.set_wallpaper_key(key, rel)
    report["map_applied"] = len(values)


def import_images(zip_path: str, config_mgr=None) -> dict:
    """
    Importa um ZIP gerado por export_images().

    - Extrai somente arquivos de imagem sob images/
    - Protege contra path traversal (zip slip)
    - Remove variantes de extensão do mesmo slot
    - Atualiza o wallpaper_map com caminhos relativos
    - Slots ausentes no ZIP permanecem inalterados

    Retorna relatório com contagens.
    """
    zip_path = os.path.abspath(zip_path)
    if not os.path.isfile(zip_path):
        raise FileNotFoundError(f"Arquivo não encontrado: {zip_path}")

    base = writable_base()
    if not base:
        raise OSError("Nenhuma pasta gravável encontrada para importar as imagens.")

    ensure_skeleton()
    root = images_root(base)
    os.makedirs(root, exist_ok=True)

    report = {
        "files": 0,
        "overwritten": 0,
        "slots": 0,
        "variants_removed": 0,
        "map_applied": 0,
        "skipped": 0,
        "manifest": {},
        "zip_path": zip_path,
    }
    imported_slots: dict[tuple[str, str], str] = {}
    map_data = None
    manifest: dict = {}

    with zipfile.ZipFile(zip_path, "r") as zf:
        names = set(zf.namelist())
        if MANIFEST_NAME in names:
            try:
                manifest = json.loads(zf.read(MANIFEST_NAME).decode("utf-8"))
            except Exception as e:
                logger.warning(f"[ImageTransfer] manifest inválido: {e}")
        report["manifest"] = manifest
        if MAP_NAME in names:
            try:
                map_data = json.loads(zf.read(MAP_NAME).decode("utf-8"))
            except Exception as e:
                logger.warning(f"[ImageTransfer] wallpaper_map.json inválido: {e}")

        # Extensão desejada por slot, quando o mapa do ZIP aponta para o
        # caminho canônico images/<cond>/<period>.<ext>
        desired_ext: dict[tuple[str, str], str] = {}
        if isinstance(map_data, dict):
            for cond in CONDITIONS:
                for period in PERIODS:
                    rel = _portable_value(map_data.get(f"{cond}_{period}"))
                    if not rel:
                        continue
                    parts = rel.split("/")
                    if (len(parts) == 3 and parts[0].lower() == "images"
                            and parts[1] == cond):
                        stem, ext = os.path.splitext(parts[2])
                        ext = ext.lower()
                        if stem == period and ext in EXTS:
                            desired_ext[(cond, period)] = ext

        for info in zf.infolist():
            if info.is_dir():
                continue
            safe = _safe_member(info.filename)
            if not safe or not safe.startswith("images/"):
                if safe in (MANIFEST_NAME, MAP_NAME):
                    continue
                report["skipped"] += 1
                continue
            rel = safe[len("images/"):]
            if not rel or not _is_image(rel):
                report["skipped"] += 1
                continue

            dest = os.path.join(root, *rel.split("/"))
            dest_abs = os.path.abspath(dest)
            root_abs = os.path.abspath(root)
            try:
                inside = os.path.commonpath([dest_abs, root_abs]) == root_abs
            except ValueError:
                inside = False
            if not inside:
                report["skipped"] += 1
                continue

            os.makedirs(os.path.dirname(dest), exist_ok=True)
            existed = os.path.isfile(dest)
            tmp = dest + ".wwtmp"
            try:
                with zf.open(info, "r") as src, open(tmp, "wb") as out:
                    shutil.copyfileobj(src, out)
                os.replace(tmp, dest)
            finally:
                if os.path.exists(tmp):
                    try:
                        os.remove(tmp)
                    except OSError:
                        pass

            report["files"] += 1
            if existed:
                report["overwritten"] += 1

            slot = _parse_slot(rel)
            if slot:
                key_slot = (slot[0], slot[1])
                ext = slot[2]
                chosen = desired_ext.get(key_slot)
                if chosen is None:
                    prev = imported_slots.get(key_slot)
                    # prioridade do image_store: .jpg > .jpeg > .png > .bmp
                    if prev is None or EXTS.index(ext) < EXTS.index(prev):
                        chosen = ext
                    else:
                        chosen = prev
                imported_slots[key_slot] = chosen

    # Garante 1 arquivo por slot (remove .jpg/.png duplicados do mesmo período)
    for (cond, period), imported_ext in imported_slots.items():
        folder = os.path.join(root, cond)
        chosen = os.path.join(folder, f"{period}{imported_ext}")
        if not os.path.isfile(chosen):
            continue
        for ext in EXTS:
            if ext == imported_ext:
                continue
            other = os.path.join(folder, f"{period}{ext}")
            if os.path.isfile(other):
                try:
                    os.remove(other)
                    report["variants_removed"] += 1
                except OSError as e:
                    logger.warning(f"[ImageTransfer] não removi variante {other}: {e}")

    report["slots"] = len(imported_slots)

    _apply_map(config_mgr, map_data, imported_slots, report)

    if config_mgr is not None:
        try:
            config_mgr.sync_auto_images()
        except Exception as e:
            logger.warning(f"[ImageTransfer] sync_auto_images pós-import falhou: {e}")

    logger.info(
        f"[ImageTransfer] importado: {report['files']} arquivos, "
        f"{report['slots']} slots, {report['map_applied']} no mapa, "
        f"{report['skipped']} ignorados → {root}"
    )
    return report
