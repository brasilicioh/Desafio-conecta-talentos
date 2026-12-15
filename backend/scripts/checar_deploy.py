import argparse
from urllib.parse import urlsplit

import httpx


def validar_url(valor: str) -> str:
    partes = urlsplit(valor)
    if partes.scheme not in {"http", "https"} or not partes.netloc:
        raise argparse.ArgumentTypeError("informe uma URL completa, começando com http:// ou https://")
    return valor.rstrip("/")


def main() -> int:
    parser = argparse.ArgumentParser(description="Verifica as rotas de leitura da API publicada.")
    parser.add_argument("url", type=validar_url, help="URL base, por exemplo https://api.exemplo.com")
    args = parser.parse_args()
    falhas = 0

    def verificar(cliente: httpx.Client, caminho: str, esperados: tuple[int, ...] = (200,)):
        nonlocal falhas
        try:
            resposta = cliente.get(caminho)
        except httpx.HTTPError as exc:
            print(f"FALHOU {caminho}: {exc}")
            falhas += 1
            return None

        if resposta.status_code not in esperados:
            print(f"FALHOU {caminho}: HTTP {resposta.status_code} (esperado {esperados})")
            falhas += 1
            return None
        print(f"OK      {caminho}: HTTP {resposta.status_code}")
        return resposta

    with httpx.Client(base_url=args.url, timeout=15, follow_redirects=True) as cliente:
        for caminho in (
            "/api/health",
            "/api/meta",
            "/api/resumo",
            "/api/modelo",
            "/api/times",
            "/api/mapa",
            "/api/clientes.csv",
            "/api/tratativas",
            "/api/docs",
            "/api/openapi.json",
        ):
            verificar(cliente, caminho)

        lista = verificar(cliente, "/api/clientes?limite=1")
        if lista is not None:
            try:
                itens = lista.json()["itens"]
                cliente_id = itens[0]["id"]
            except (KeyError, IndexError, TypeError, ValueError) as exc:
                print(f"FALHOU /api/clientes: resposta sem cliente utilizável ({exc})")
                falhas += 1
            else:
                for caminho in (
                    f"/api/clientes/{cliente_id}",
                    f"/api/clientes/{cliente_id}/historico",
                    f"/api/clientes/{cliente_id}/eventos",
                    f"/api/clientes/{cliente_id}/tratativas",
                ):
                    verificar(cliente, caminho)

        alertas = verificar(cliente, "/api/alertas", esperados=(200, 503))
        if alertas is not None and alertas.status_code == 503:
            print("AVISO   /api/alertas: sem previsão anterior; rota indisponível até importar esse arquivo.")

    if falhas:
        print(f"Verificação concluída com {falhas} falha(s).")
        return 1
    print("Verificação concluída sem falhas.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
