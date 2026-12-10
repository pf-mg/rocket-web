#!/usr/bin/env python3
"""Computa a tag da Rocket_Web_Image (requisito 8.1).

Formato: rocket-web:<rocket-web-version>. A Base_Version (0.6.5) nao entra na
tag; ela fica no label rocket.base-version da imagem e no Version_Record.
Funcao pura, sem I/O, para ser testada (tarefa 8.5).

Uso: image_tag.py <rocket-web-version>   (imprime a tag; sai com 2 se invalida)
"""
import re
import sys

REPOSITORY = "rocket-web"
BASE_VERSION = "0.6.5"
# semver sem build metadata; pre-release aceita [0-9A-Za-z.-] (valido em tag Docker).
_VERSION = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-[0-9A-Za-z]+(?:[.-][0-9A-Za-z]+)*)?$"
)


def compute_tag(version, base_version=BASE_VERSION):
    """Retorna 'rocket-web:<version>'. ValueError se a versao ou a base forem invalidas."""
    if not isinstance(version, str) or not _VERSION.match(version):
        raise ValueError(f"versao do Rocket Web invalida: {version!r}")
    if base_version != BASE_VERSION:
        raise ValueError(f"base-version deve ser {BASE_VERSION}, recebido {base_version!r}")
    if len(version) > 128:
        raise ValueError("tag excede 128 caracteres")
    return f"{REPOSITORY}:{version}"


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print("uso: image_tag.py <rocket-web-version>", file=sys.stderr)
        return 2
    try:
        print(compute_tag(argv[0]))
    except ValueError as exc:
        print(f"image-tag: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
