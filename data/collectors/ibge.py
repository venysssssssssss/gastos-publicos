"""Municípios da UF e população (Censo 2022 + estimativas) → bronze/ibge/."""
import httpx

from collectors.common import ANOS, BRONZE, UF_CODIGO, salvar

API = "https://servicodados.ibge.gov.br/api"
FONTES = {
    "municipios": f"{API}/v1/localidades/estados/{UF_CODIGO}/municipios",
    # Censo 2022 (agregado 4709, variável 93 = população residente)
    "populacao_censo": f"{API}/v3/agregados/4709/periodos/2022/variaveis/93?localidades=N6[N3[{UF_CODIGO}]]",
    # Estimativas anuais (agregado 6579, variável 9324). Anos sem estimativa são ignorados pela API.
    "populacao_estimativa": f"{API}/v3/agregados/6579/periodos/{'|'.join(map(str, ANOS))}"
                            f"/variaveis/9324?localidades=N6[N3[{UF_CODIGO}]]",
}


def main() -> None:
    with httpx.Client(timeout=120) as http:
        for nome, url in FONTES.items():
            r = http.get(url)
            r.raise_for_status()
            salvar(BRONZE / "ibge" / f"{nome}.json", url, r.json())
            print(f"ibge: {nome} ok")


if __name__ == "__main__":
    main()
